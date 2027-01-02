"""Streaming encoder VJPs for the native replay-based ReLay DAPO loop.

Decoder replay accumulates dL/dK and dL/dV before any optimizer step. Encoder
microbatches then consume those cotangents using the SAME encoder version that
built the rollout bank. This is the chain rule, not a proxy encoder objective.
Raw keys are used; normalization must stay in the decoder graph.
"""

from functools import partial
import time
import jax
import jax.numpy as jnp
import numpy as np
from jax.sharding import PartitionSpec as P
from retrieval_layer.network.model import embed_forward


class TrainingInvariantError(RuntimeError):
    """The current attempt must exit before committing this step."""


def require_finite(**values):
    for name, value in values.items():
        if not np.isfinite(np.asarray(value)).all():
            raise TrainingInvariantError(f"Non-finite {name}")


@jax.jit
def finite_tree(tree):
    return jnp.all(jnp.stack([jnp.all(jnp.isfinite(leaf)) for leaf in jax.tree.leaves(tree)]))


@jax.jit
def finite_encoder_output(keys, values):
    return jnp.all(jnp.isfinite(keys)) & jnp.all(jnp.isfinite(values))


def require_encoded(name, offset, keys, values):
    if not bool(finite_encoder_output(keys, values)):
        raise TrainingInvariantError(f"Non-finite encoder output: {name} chunk {offset}")


PREFIX = "embed_model."


def encoder_keys(params):
    return [
        k
        for k in params
        if k.startswith(PREFIX)
        and (
            k.endswith(("_a_proj", "_b_proj"))
            or k in (PREFIX + "retrieval_k_proj", PREFIX + "retrieval_v_proj")
        )
    ]


def make_functions(cfg):
    @jax.jit
    def encode(params, docs, mask):
        weights = {
            k.removeprefix(PREFIX): v.astype(jnp.bfloat16) for k, v in params.items() if k.startswith(PREFIX)
        }
        k, v, m, _ = embed_forward(cfg, docs, weights, mask)
        return k, v, m

    @jax.jit
    def vjp(trainable, frozen, docs, mask, gk, gv):
        def loss(tr):
            k, v, _ = encode({**frozen, **tr}, docs, mask)
            return (k.astype(jnp.float32) * gk).sum() + (v.astype(jnp.float32) * gv).sum()

        return jax.value_and_grad(loss)(trainable)

    return encode, vjp


@jax.jit
def _prepare_bank_batch(keys, values, batch_keys, batch_values, start, source_rows):
    # Only the encoder microbatch is gathered across devices. Retain slots
    # outside the compact interval if the fixed-size write overlaps them.
    width = source_rows.shape[0]
    valid = source_rows >= 0
    safe_rows = jnp.maximum(source_rows, 0)

    def prepare(bank, batch):
        batch = jax.sharding.reshard(batch.astype(jnp.bfloat16), P())
        previous = jax.lax.dynamic_slice_in_dim(bank, start, width, axis=0)
        return jnp.where(valid.reshape((width,) + (1,) * (bank.ndim - 1)), batch[safe_rows], previous)

    return prepare(keys, batch_keys), prepare(values, batch_values)


@partial(jax.jit, donate_argnums=(0, 1))
def _write_bank_batch(keys, values, key_window, value_window, start):
    # Keep preparation outside this executable so it can update the donated
    # bank without a concurrent read and a bank-sized copy.
    return (
        jax.lax.dynamic_update_slice_in_dim(keys, key_window, start, axis=0),
        jax.lax.dynamic_update_slice_in_dim(values, value_window, start, axis=0),
    )


class JointEncoder:
    def __init__(self, cfg, initial_params, mesh, batch_size=64):
        assert not cfg.get("embed_conv", False), "Token-to-chunk mapping requires an uncompressed bank"
        assert not cfg.get("retrieval_pos_dim", 0) and not cfg.get("retrieval_key_rope", False), (
            "Add document-position metadata before enabling positional banks"
        )
        self.encode, self.vjp = make_functions(cfg)
        self.mesh = mesh
        self.batch_size = batch_size
        assert batch_size % mesh.shape["data"] == 0
        self.params = {k: v for k, v in initial_params.items() if k.startswith(PREFIX)}
        self.version = 0
        self.bank_versions = {}
        self.docs = {}
        self.offsets = {}
        self.last_refresh_s = 0.0
        self.last_vjp_s = 0.0

    def register(self, name, ids, masks):
        assert ids.shape == masks.shape and ids.shape[1] == 256
        self.docs[name] = (np.asarray(ids, np.int32), np.asarray(masks, bool))
        self.offsets[name] = np.concatenate([[0], np.cumsum(np.asarray(masks, bool).sum(axis=1))])

    def changed(self, params):
        self.params = {k: v for k, v in params.items() if k.startswith(PREFIX)}
        self.version += 1

    def batches(self, name):
        ids, masks = self.docs[name]
        bs = self.batch_size
        for start in range(0, len(ids), bs):
            n = min(bs, len(ids) - start)
            x = np.zeros((bs, 256), np.int32)
            m = np.zeros((bs, 256), bool)
            x[:n] = ids[start : start + n]
            m[:n] = masks[start : start + n]
            yield start, n, x, m

    def refresh(self, name):
        start = time.perf_counter()
        offsets = self.offsets[name]
        slots = int(offsets[-1])
        out = None
        for offset, n, ids, mask in self.batches(name):
            encoded = self.encode(
                self.params,
                jax.device_put(ids, P("data", None)),
                jax.device_put(mask, P("data", None)),
            )
            require_encoded(name, offset, *encoded[:2])
            k, v, m = jax.device_get(encoded)
            valid = m.reshape(-1)[: n * 256].astype(bool, copy=False)
            if not np.array_equal(valid, mask[:n].reshape(-1)):
                raise ValueError(f"Encoder output mask changed the compact slot mapping for {name}")
            if out is None:
                out = dict(
                    k=np.empty((slots, *k.shape[1:]), k.dtype),
                    v=np.empty((slots, *v.shape[1:]), v.dtype),
                    mask=np.ones(slots, bool),
                )
            lo, hi = offsets[offset], offsets[offset + n]
            out["k"][lo:hi] = k[: n * 256][valid]
            out["v"][lo:hi] = v[: n * 256][valid]
        if out is None:
            raise ValueError(f"Cannot refresh empty corpus {name}")
        self.bank_versions[name] = self.version
        self.last_refresh_s = time.perf_counter() - start
        return out

    def refresh_device(self, name, capacity):
        """Build the replicated BF16 bank in place without returning K/V to the host."""
        start = time.perf_counter()
        offsets = self.offsets[name]
        slots = int(offsets[-1])
        if not 0 < capacity <= np.iinfo(np.int32).max or capacity < slots:
            raise ValueError(f"Invalid device bank capacity {capacity} for {slots} slots")

        keys = values = None
        width = min(capacity, self.batch_size * 256)
        for offset, n, ids, mask in self.batches(name):
            batch_keys, batch_values, _ = self.encode(
                self.params,
                jax.device_put(ids, P("data", None)),
                jax.device_put(mask, P("data", None)),
            )
            require_encoded(name, offset, batch_keys, batch_values)
            if keys is None:
                keys = jnp.zeros((capacity, *batch_keys.shape[1:]), jnp.bfloat16, out_sharding=P())
                values = jnp.zeros((capacity, *batch_values.shape[1:]), jnp.bfloat16, out_sharding=P())
            # With no encoder convolution the output mask is the input mask
            # flattened in row-major order, including the padded tail.
            lo, hi = offsets[offset], offsets[offset + n]
            start_row = min(lo, capacity - width)
            source_rows = np.full(width, -1, dtype=np.int32)
            source_rows[lo - start_row : hi - start_row] = np.flatnonzero(mask.reshape(-1))
            start_on_device = jax.device_put(np.int32(start_row), P())
            key_window, value_window = _prepare_bank_batch(
                keys,
                values,
                batch_keys,
                batch_values,
                start_on_device,
                jax.device_put(source_rows, P()),
            )
            # Finish reading the old window before handing its backing storage to the writer.
            jax.block_until_ready((key_window, value_window))
            keys, values = _write_bank_batch(keys, values, key_window, value_window, start_on_device)
            # Keep a single batch of scratch live even with asynchronous dispatch.
            jax.block_until_ready((keys, values))
            del batch_keys, batch_values, key_window, value_window, _

        if keys is None:
            raise ValueError(f"Cannot refresh empty corpus {name}")
        valid = jnp.arange(capacity, out_sharding=P()) < slots
        jax.block_until_ready(valid)
        self.bank_versions[name] = self.version
        self.last_refresh_s = time.perf_counter() - start
        return dict(k=keys, v=values, mask=valid)

    def gradients(self, name, bank_grads):
        start = time.perf_counter()
        keys = encoder_keys(self.params)
        tr = {k: self.params[k].astype(jnp.float32) for k in keys}
        fr = {k: v for k, v in self.params.items() if k not in tr}
        grads = None
        bs = self.batch_size
        host_grads = jax.device_get(bank_grads)
        gk = np.asarray(host_grads["main_model.retrieval_k"])
        gv = np.asarray(host_grads["main_model.retrieval_v"])
        for offset, n, ids, mask in self.batches(name):
            lo = int(self.offsets[name][offset])
            hi = int(self.offsets[name][offset + n])
            compact_k, compact_v = gk[lo:hi], gv[lo:hi]
            require_finite(bank_key_cotangent=compact_k, bank_value_cotangent=compact_v)
            # Skip only whole original batches with no cotangent on either bank.
            # This preserves the reduction order of all nonzero batches.
            if not (np.any(compact_k) or np.any(compact_v)):
                # Production banks were checked over every encoder batch at refresh.
                # For standalone calls without a verified bank, validate the skipped output here.
                if self.bank_versions.get(name) != self.version:
                    k, v, _ = self.encode(
                        self.params,
                        jax.device_put(ids, P("data", None)),
                        jax.device_put(mask, P("data", None)),
                    )
                    require_encoded(name, offset, k, v)
                continue
            valid = mask.reshape(-1)
            kg = np.zeros((bs * 256, gk.shape[1]), np.float32)
            vg = np.zeros((bs * 256, gv.shape[1]), np.float32)
            kg[valid] = compact_k
            vg[valid] = compact_v
            kg = jax.device_put(kg, P("data", None))
            vg = jax.device_put(vg, P("data", None))
            vjp_loss, g = self.vjp(
                tr,
                fr,
                jax.device_put(ids, P("data", None)),
                jax.device_put(mask, P("data", None)),
                kg,
                vg,
            )
            require_finite(encoder_vjp_loss=vjp_loss)
            grads = g if grads is None else add_grads(grads, g)
        if grads is None:
            grads = jax.tree.map(jnp.zeros_like, tr)
        jax.block_until_ready(grads)
        self.last_vjp_s = time.perf_counter() - start
        return grads


@partial(jax.jit, donate_argnums=(0,))
def add_grads(a, b):
    return jax.tree.map(jnp.add, a, b)
