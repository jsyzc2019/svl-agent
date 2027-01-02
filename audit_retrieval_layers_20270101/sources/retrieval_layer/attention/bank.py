"""Shared retrieval bank construction, mapping, masking, and placement helpers.

CPU-only helpers accept and return NumPy arrays so their indexing and padding behavior can
be characterized without loading a model. JAX and model-specific imports are local to the
placement/runtime helpers.
"""

from __future__ import annotations

import gc
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import numpy as np


def model_mesh(model):
    """The device mesh of the model's (sharded) weights, or None for a model without one."""
    return next(
        (v.sharding.mesh for v in model.weights.values() if hasattr(getattr(v, "sharding", None), "mesh")),
        None,
    )


@dataclass
class PrefixCorpus:
    ids: np.ndarray
    masks: np.ndarray
    doc_ids: np.ndarray


def collect_corpus(doc_dataset, max_chunks=None):
    """Retain source order and truncate only after reading the final batch."""
    ids_batches, mask_batches, doc_id_batches = [], [], []
    n_scanned = 0
    for ids_batch, masks_batch, doc_id_batch in doc_dataset.generator():
        ids_batches.append(ids_batch)
        mask_batches.append(masks_batch)
        doc_id_batches.append(doc_id_batch)
        n_scanned += ids_batch.shape[0]
        if max_chunks is not None and n_scanned >= max_chunks:
            break
    ids = np.concatenate(ids_batches)
    masks = np.concatenate(mask_batches)
    doc_ids = np.concatenate(doc_id_batches)
    if max_chunks is not None:
        ids = ids[:max_chunks]
        masks = masks[:max_chunks]
        doc_ids = doc_ids[:max_chunks]
    return PrefixCorpus(ids, masks, doc_ids)


def put_global(arr, mesh, spec):
    """Place a host-replicated numpy array as a GLOBAL array on a (possibly multi-process) mesh.

    `jax.device_put(jnp.array(x), P(...))` breaks on a multi-host mesh: under the ambient
    jax.set_mesh, jnp.array materializes a mesh-wide (non-addressable) array first, which
    device_put then refuses to reshard ("must be a fully addressable array").
    make_array_from_callback only ever asks for the local shards. Every process must pass
    an identical `arr`.
    """
    import jax

    arr = np.asarray(arr)
    # Match jnp.array's default canonicalization (x64 disabled) — 64-bit host arrays would
    # otherwise land on TPU as x64 and fail.
    if arr.dtype == np.int64:
        arr = arr.astype(np.int32)
    elif arr.dtype == np.float64:
        arr = arr.astype(np.float32)
    sharding = jax.sharding.NamedSharding(mesh, spec)
    return jax.make_array_from_callback(arr.shape, sharding, lambda idx: arr[idx])


def embed_documents_tokenized(embed_fn, doc_ids, doc_masks, doc_batch_size, mesh=None):
    """Embed pre-tokenized documents in batches. doc_ids/doc_masks are numpy arrays
    of shape (N, seq_len). Returns concatenated (retrieval_k, retrieval_v, retrieval_mask).

    Pass `mesh` on a multi-host mesh — the default bare-P device_put path is single-host
    only (see put_global)."""
    import jax
    import jax.numpy as jnp
    from jax.sharding import PartitionSpec as P
    from jax.experimental import multihost_utils
    from tqdm import tqdm

    all_k, all_v, all_mask = [], [], []
    n = doc_ids.shape[0]
    fsdp = jax.device_count()

    for start in tqdm(range(0, n, doc_batch_size), desc="Embedding docs"):
        end = min(start + doc_batch_size, n)
        ids = doc_ids[start:end]
        mask = doc_masks[start:end]

        actual_b = ids.shape[0]
        if actual_b % fsdp != 0:
            pad_b = fsdp - (actual_b % fsdp)
            ids = np.concatenate([ids, np.zeros((pad_b, ids.shape[1]), dtype=ids.dtype)])
            mask = np.concatenate([mask, np.zeros((pad_b, mask.shape[1]), dtype=mask.dtype)])

        if mesh is not None:
            ids_jax = put_global(ids, mesh, P("data", None))
            mask_jax = put_global(mask.astype(np.bool_), mesh, P("data", None))
        else:
            ids_jax = jax.device_put(jnp.array(ids), P("data", None))
            mask_jax = jax.device_put(jnp.array(mask.astype(np.bool_)), P("data", None))

        retrieval_k, retrieval_v, retrieval_mask_flat, _ = embed_fn(ids_jax, mask_jax)

        retrieval_k_np = np.array(multihost_utils.process_allgather(retrieval_k, tiled=True))
        retrieval_v_np = np.array(multihost_utils.process_allgather(retrieval_v, tiled=True))
        retrieval_mask_np = np.array(multihost_utils.process_allgather(retrieval_mask_flat, tiled=True))

        vecs_per_chunk = retrieval_k_np.shape[0] // ids.shape[0]
        real_vecs = actual_b * vecs_per_chunk
        all_k.append(retrieval_k_np[:real_vecs])
        all_v.append(retrieval_v_np[:real_vecs])
        all_mask.append(retrieval_mask_np[:real_vecs])

    return np.concatenate(all_k), np.concatenate(all_v), np.concatenate(all_mask)


@dataclass
class PaddedBank:
    retrieval_k: np.ndarray
    retrieval_v: np.ndarray
    retrieval_mask: np.ndarray
    flat_to_doc_id: np.ndarray | None
    padding: int


def pad_bank_to_multiple(retrieval_k_np, retrieval_v_np, retrieval_mask_np, multiple, flat_to_doc_id=None):
    """Pad the bank's leading dimension to a multiple, keeping optional doc maps aligned.

    Padding values match the shared retrieval evaluator: K, V, and masks are zero; padded
    ``flat_to_doc_id`` entries are -1. All bank tensors may have extra trailing dimensions.
    """
    multiple = int(multiple)
    if multiple <= 0:
        raise ValueError(f"multiple must be positive; got {multiple}")
    retrieval_k_np = np.asarray(retrieval_k_np)
    retrieval_v_np = np.asarray(retrieval_v_np)
    retrieval_mask_np = np.asarray(retrieval_mask_np)
    padding = (-retrieval_k_np.shape[0]) % multiple
    if padding:
        retrieval_k_np = np.concatenate(
            (
                retrieval_k_np,
                np.zeros((padding,) + retrieval_k_np.shape[1:], dtype=retrieval_k_np.dtype),
            )
        )
        retrieval_v_np = np.concatenate(
            (
                retrieval_v_np,
                np.zeros((padding,) + retrieval_v_np.shape[1:], dtype=retrieval_v_np.dtype),
            )
        )
        retrieval_mask_np = np.concatenate(
            (
                retrieval_mask_np,
                np.zeros(padding, dtype=retrieval_mask_np.dtype),
            )
        )
        if flat_to_doc_id is not None:
            flat_to_doc_id = np.concatenate(
                (
                    np.asarray(flat_to_doc_id),
                    np.full(padding, -1, dtype=np.asarray(flat_to_doc_id).dtype),
                )
            )
    return PaddedBank(retrieval_k_np, retrieval_v_np, retrieval_mask_np, flat_to_doc_id, padding)


def build_bank(model, corpus, mesh, batch_size=64):
    """Encode once with the training encoder. Leave key normalization to the reader."""
    import jax
    import jax.numpy as jnp
    from retrieval_layer.network.model import embed_forward

    weights = {
        key.removeprefix("embed_model."): jnp.asarray(value) if isinstance(value, np.ndarray) else value
        for key, value in model.weights.items()
        if key.startswith("embed_model.")
    }

    def encode(ids, mask):
        return embed_forward(model.cfg["embed_model"], ids, weights, mask)

    k, v, mask = embed_documents_tokenized(encode, corpus.ids, corpus.masks, batch_size, mesh)
    slots = np.repeat(corpus.doc_ids.astype(np.int64), len(k) // len(corpus.ids))
    return pad_bank_to_multiple(k, v, mask, jax.device_count(), slots)


@dataclass
class PlacedBank:
    retrieval_k: Any
    retrieval_v: Any
    retrieval_mask: Any
    effective_shard_axis: str | None


def place_bank(
    retrieval_k_np,
    retrieval_v_np,
    retrieval_mask_np,
    mesh,
    *,
    shard_axis="data",
    replicate=False,
    dtype=None,
):
    """Place the bank across the mesh, optionally replicating it on each device."""
    import jax
    import jax.numpy as jnp
    from jax.sharding import NamedSharding, PartitionSpec as P

    retrieval_k_np = np.asarray(retrieval_k_np)
    retrieval_v_np = np.asarray(retrieval_v_np)
    retrieval_mask_np = np.asarray(retrieval_mask_np)
    axis_size = int(mesh.shape.get(shard_axis, 1))
    effective_axis = shard_axis if axis_size > 1 and not replicate else None

    def make_global(array, sharding, out_dtype=None):
        return jax.make_array_from_callback(
            array.shape,
            sharding,
            lambda idx: array[idx].astype(out_dtype) if out_dtype is not None else array[idx],
        )

    def place(array, out_dtype=None):
        spec = P(effective_axis, *([None] * (array.ndim - 1)))
        return make_global(array, NamedSharding(mesh, spec), out_dtype)

    return PlacedBank(
        place(retrieval_k_np, dtype or jnp.bfloat16),
        place(retrieval_v_np, dtype or jnp.bfloat16),
        place(retrieval_mask_np),
        effective_axis,
    )


def reader_params(model):
    """Return the main-model parameter mapping used by bank-backed generation."""
    return {key: value for key, value in model.weights.items() if key.startswith("main_model.")}


def free_embed_weights(model):
    """Retain just the reader weights once the corpus is encoded."""
    import jax

    model.weights = reader_params(model)
    gc.collect()
    if hasattr(jax, "effects_barrier"):
        jax.effects_barrier()


@contextmanager
def bank_reader(model, mesh, *, lookup_chunk_size=None):
    """Temporarily configure the reader and restore process state even if decoding fails."""
    from retrieval_layer.attention import search

    weights = model.weights
    main = model.cfg["main_model"]
    overrides = {"retrieval_shard_axis": "model"}
    if lookup_chunk_size is not None:
        overrides["retrieval_lookup_chunk_size"] = lookup_chunk_size
    previous = {key: main[key] for key in overrides if key in main}
    old_mesh = search._global_mesh
    try:
        main.update(overrides)
        search.set_global_mesh(mesh)
        free_embed_weights(model)
        yield
    finally:
        model.weights = weights
        for key in overrides.keys() - previous.keys():
            main.pop(key, None)
        main.update(previous)
        search.set_global_mesh(old_mesh)
