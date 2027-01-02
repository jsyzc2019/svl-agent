"""Gold attention mass of a full-context model (Qwen3-4B with YaRN) vs number of distractor docs: the long-context
baseline for comparing attention under distractors. Use separate output directories per protocol.

Same questions, same distractor order (dataset's own non-gold docs, shuffled with the same seed, then --filler), same D
grid as the ReLay-LM runs. Context per (question, D): [instruction | D distractors with this question's gold docs
inserted | question], chat template, thinking on. Each gold doc sits at a relative depth u ~ U(0, 1) drawn once per
question (seeded by its id) and kept at every D, so growing D does not move the golds' relative position.

The model generates its own answer (Qwen3 thinking sampling, a fixed key per (question, D, rope)). Then one causal
replay over [last prompt token, response[:-1]] -- the positions that predict the response tokens, as in the ReLay-LM
metric -- records every layer and head's softmax mass on: each gold doc (up to 5), the distractor docs, the rest of the
prompt, the response. Per (layer, head), pooled over positions:
  gold_mass  = mass on gold docs / mass on all doc tokens        (1 by construction at D=0)
  doc_share  = mass on all doc tokens / total mass                (how much of the head reads documents at all)

RoPE: native (no YaRN) while context + response fits the 32,768 native window, YaRN factor 4 (model card) beyond; the
largest native D is measured both ways. YaRN caps the context at 131,072 positions, so the grid ends at the largest D
that fits (`--add_end`).

Selection split: --select_questions extra questions (after the reported ones) are run at --select_D only, to choose the
best head / best layer without using the reported questions.

Outputs (out_dir): <ds>/rec_<qi>_<D>_<rope>.npz per point (arrays [L, H]) and <ds>.json (index: per point scalars,
the response text, gen tokens). Existing npz = done (resume).

    uv run python -m baselines.attention.gold_mass --dataset musique --out_dir outputs/gold_mass_qwen
Runs on a TPU box, TP over all chips.
"""

import argparse
import hashlib
import json
import os
import time
from functools import partial

import numpy as np

from baselines.attention.gold_mass_inputs import (
    DATASETS,
    distractor_order,
    doc_title,
    load_corpus_docs,  # noqa: E402
    load_questions,
    load_wiki,
)

N_GOLD = 5
TEMP, TOP_K, TOP_P = 0.6, 20, 0.95  # Qwen3 thinking sampling (same as the ReLay-LM runs)
NATIVE, YARN_FACTOR = 32768, 4.0
PROBE_VERSION = 3  # vLLM probe records of another version (other sampling settings) are regenerated


# ---------------------------------------------------------------------------------------------------------------
# Plan (pure python, tested in tests/integration/check_gold_mass_qwen_attn.py)
# ---------------------------------------------------------------------------------------------------------------


def gold_depths(qid, n_gold):
    """Relative depth in [0, 1) of each gold doc, fixed per question."""
    rng = np.random.default_rng(int(hashlib.sha1(qid.encode()).hexdigest()[:8], 16))
    return rng.random(n_gold)


def interleave(distractors, golds, depths):
    """distractors: [x] (in order); golds: [g]; depths: [u]. Returns [(kind, idx)]: the D distractors in order with
    gold j inserted before distractor round(u_j * D) (ties keep gold order)."""
    D = len(distractors)
    at = [int(round(u * D)) for u in depths]
    out = []
    for i in range(D + 1):
        out += [("gold", j) for j in sorted(range(len(golds)), key=lambda j: (at[j], j)) if at[j] == i]
        if i < D:
            out.append(("dist", i))
    return out


def rope_plan(ctx_tokens, max_resp, grid, native=NATIVE):
    """ctx_tokens[d] = longest context (tokens) at grid point d. Returns [(D, rope)]: native while context + response
    fits the native window, yarn beyond; the largest native D is also measured with yarn (the crossover)."""
    plan, last_native = [], None
    for d in grid:
        if ctx_tokens[d] + max_resp <= native:
            plan.append((d, "native"))
            last_native = d
        else:
            plan.append((d, "yarn"))
    if last_native is not None and any(r == "yarn" for _, r in plan):
        plan.append((last_native, "yarn"))
    return plan


def pool_regions(regs, n_gold):
    """regs [L, H, T, R] softmax mass per region (R = N_GOLD golds, distractor docs, other prompt, response). Returns
    per (layer, head) pooled over T: gold_mass, doc_share, per-gold mass share, and the raw sums."""
    s = regs.astype(np.float64).sum(2)  # [L, H, R]
    gold = s[..., :n_gold].sum(-1)
    docs = gold + s[..., N_GOLD]
    total = s.sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        gm = np.where(docs > 0, gold / docs, np.nan)
        each = np.where(docs[..., None] > 0, s[..., :n_gold] / docs[..., None], np.nan)
    return {
        "gold_mass": gm,
        "doc_share": docs / total,
        "gold_each": np.moveaxis(each, -1, 0),
        "gold_sum": gold,
        "doc_sum": docs,
        "total_sum": total,
    }


# ---------------------------------------------------------------------------------------------------------------
# TPU side
# ---------------------------------------------------------------------------------------------------------------


def forward_attn_trace(cfg, x, weights, kv, pos, region_masks):
    """A normal forward of x (updates kv at pos) that also returns each layer's softmax mass per region:
    [L, B, Kh, G, T, R]. Collect attention mass at every layer."""
    import jax
    import jax.numpy as jnp
    from jax.sharding import PartitionSpec as P

    from retrieval_layer.network.qwen3 import (
        apply_rope,
        attention_output_projection,
        create_mask,
        mlp,
        rms_norm,
    )

    attn_mask = create_mask(cfg, x, kv, None, pos)
    x = jax.device_put(x, P("data", None))
    x = weights["embed_tokens"].at[x, :].get(out_sharding=P("data", None, None)).astype(jnp.bfloat16)
    regions = []
    for i in range(cfg["num_hidden_layers"]):
        w = {k.replace(prefix, ""): v for k, v in weights.items() if (prefix := f"layers.{i}.") in k}
        x_norm = rms_norm(x, w["input_layernorm"], cfg["rms_norm_eps"])
        q = jnp.einsum(
            "btd,nhd->btnh",
            x_norm,
            w["q_proj"],
            preferred_element_type=x.dtype,
            out_sharding=P("data", None, "model", None),
        )
        k = jnp.einsum(
            "bsd,khd->bskh",
            x_norm,
            w["k_proj"],
            preferred_element_type=x.dtype,
            out_sharding=P("data", None, "model", None),
        )
        v = jnp.einsum(
            "bsd,khd->bskh",
            x_norm,
            w["v_proj"],
            preferred_element_type=x.dtype,
            out_sharding=P("data", None, "model", None),
        )
        q = rms_norm(q, w["q_norm"], cfg["rms_norm_eps"])
        k = rms_norm(k, w["k_norm"], cfg["rms_norm_eps"])
        q = apply_rope(
            q, cfg["rope_theta"], pos, cfg.get("yarn_inv_freq"), cfg.get("yarn_attention_scaling", 1.0)
        )
        k = apply_rope(
            k, cfg["rope_theta"], pos, cfg.get("yarn_inv_freq"), cfg.get("yarn_attention_scaling", 1.0)
        )
        kv[i] = jax.lax.dynamic_update_slice(kv[i], jnp.stack([k, v]), (0, 0, pos, 0, 0))
        k_full, v_full = kv[i]
        Bq, Tq, N, Hd = q.shape
        Kh = k_full.shape[2]
        qg = q.reshape(Bq, Tq, Kh, N // Kh, Hd).astype(jnp.float32)
        logit = jnp.einsum("btkgh,bskh->bkgts", qg, k_full.astype(jnp.float32)) / jnp.sqrt(float(Hd))
        logit = jnp.where(attn_mask[:, :, None, :, :], logit, jnp.float32(-1e30))
        p = jax.nn.softmax(logit, axis=-1)
        regions.append(jnp.einsum("bkgts,rs->bkgtr", p, region_masks))
        attn_out = jax.nn.dot_product_attention(q, k_full, v_full, mask=attn_mask)
        o = attention_output_projection(cfg, attn_out, w)
        x = x + o
        x = mlp(cfg, x, w)
    out_embed = weights["embed_tokens"] if cfg["tie_word_embeddings"] else weights["lm_head"]
    x = rms_norm(x, weights["norm"], cfg["rms_norm_eps"])
    logits = jnp.einsum(
        "btd,vd->btv", x, out_embed, preferred_element_type=x.dtype, out_sharding=P("data", None, "model")
    )
    return logits, kv, jnp.stack(regions)


ARCH = {
    "qwen3": {"model": "Qwen/Qwen3-4B", "native": 32768},
    "qwen3_5": {"model": "Qwen/Qwen3.5-4B", "native": 262144},
}


def fit_grid(grid, ctx_len, max_resp, window, d_end, end):
    """Grid points whose context + response fit the YaRN window. end='add': also the largest fitting D (d_end) when it
    is beyond the last point; end='replace': d_end only in place of dropped points; end='none': neither."""
    keep = [d for d in grid if ctx_len(d) + max_resp <= window]
    if end == "add" or (end == "replace" and len(keep) < len(grid)):
        if d_end > (keep[-1] if keep else -1):
            keep.append(d_end)
    return keep


def penalized_sample(logits, key, temp, seen, pp):
    """Sample the next token from logits [1+, V] (last row) with vLLM's presence penalty: logit -= pp for every token
    already in the OUTPUT (`seen`, prompt excluded), applied before temperature / top-k / top-p as vLLM does. Returns
    (token [1], seen with the token added)."""
    import jax.numpy as jnp

    from retrieval_layer.network.generation import sample_token

    lg = logits[-1:].astype(jnp.float32) - pp * seen[None].astype(jnp.float32)
    tok = sample_token(lg, key, temp, TOP_K, TOP_P)[..., 0]
    return tok, mark_seen(seen, tok)


def mark_seen(seen, tok):
    """seen [V] bool | one-hot(tok[0]); a comparison, not a scatter (tok may be sharded on the data axis)."""
    import jax.numpy as jnp

    return seen | (jnp.arange(seen.shape[0]) == tok.reshape(-1)[0])


def logit_agreement(ref, got):
    """(mean KL(softmax(ref) || softmax(got)) over rows, max relative |diff|, argmax agreement) for logits [T, V]."""

    def lsm(x):
        m = x.max(-1, keepdims=True)
        return x - m - np.log(np.exp(x - m).sum(-1, keepdims=True))

    lr, lg = lsm(ref), lsm(got)
    kl = float((np.exp(lr) * (lr - lg)).sum(-1).mean())
    return (
        kl,
        float(np.abs(got - ref).max() / np.abs(ref).max()),
        float((got.argmax(-1) == ref.argmax(-1)).mean()),
    )


def logit_agreement_detail(ref, got, segments):
    """Per-row KL by segment {name: (start, end)}, the worst row, and where the largest |logit diff| sits (row, token,
    both values, and the reference probability of that token) -- so a large max diff can be told apart from a real
    error: a huge diff on a token with ~0 probability is harmless, one on a likely token is not."""

    def lsm(x):
        m = x.max(-1, keepdims=True)
        return x - m - np.log(np.exp(x - m).sum(-1, keepdims=True))

    lr, lg = lsm(ref), lsm(got)
    kl_rows = (np.exp(lr) * (lr - lg)).sum(-1)
    seg = {k: (float(kl_rows[a:b].mean()), float(kl_rows[a:b].max())) for k, (a, b) in segments.items()}
    r, t = np.unravel_index(np.abs(got - ref).argmax(), ref.shape)
    return {
        "kl_by_segment(mean,max)": seg,
        "worst_row": int(kl_rows.argmax()),
        "worst_row_kl": float(kl_rows.max()),
        "max_diff_at": {
            "row": int(r),
            "token": int(t),
            "ref": float(ref[r, t]),
            "got": float(got[r, t]),
            "ref_prob": float(np.exp(lr[r, t])),
        },
    }


class Qwen3Backend:
    """Qwen3 dense model, TP over all chips (one data row); the tracer above."""

    def __init__(self, model_id, native, accept_numerical_mismatch=False):
        self.accept_numerical_mismatch = accept_numerical_mismatch
        import jax
        import jax.numpy as jnp
        from jax.sharding import PartitionSpec as P

        from retrieval_layer.attention.bank import put_global
        from retrieval_layer.network.generation import sample_token
        from retrieval_layer.network.qwen3 import forward as q3_forward
        from retrieval_layer.network.qwen3 import load

        self.jax, self.jnp = jax, jnp
        model = load(
            model_id,
            tp_devices=len(jax.devices()),
            load_weights=True,
            rope_scaling={
                "rope_type": "yarn",
                "factor": YARN_FACTOR,
                "original_max_position_embeddings": native,
            },
        )
        self.model, self.weights = model, model.weights
        cfg_yarn = model.cfg
        cfgs = {
            "native": {
                k: v for k, v in cfg_yarn.items() if k not in ("yarn_inv_freq", "yarn_attention_scaling")
            },
            "yarn": cfg_yarn,
        }
        self.mesh = next(
            v.sharding.mesh for v in self.weights.values() if hasattr(getattr(v, "sharding", None), "mesh")
        )
        assert int(self.mesh.shape["data"]) == 1, "expected TP over all chips, one data row"
        self.layers = list(range(cfg_yarn["num_hidden_layers"]))
        self.H = cfg_yarn["num_attention_heads"]
        self.put = lambda ids: put_global(
            np.asarray(ids, np.int32)[None, :], self.mesh, P("data", None)
        )
        self.put_masks = lambda m: put_global(m, self.mesh, P(None, None))

        @partial(jax.jit, static_argnames=("rope",), donate_argnums=(2,))
        def _step(w, ids, kv, pos, rope):
            out = q3_forward(cfgs[rope], ids, w, kv=kv, pos=pos)
            return out.kv, out.logits[:, -1, :]

        @partial(jax.jit, static_argnames=("rope", "temp"), donate_argnums=(2,))
        def _decode(w, ids, kv, pos, key, rope, temp):
            out = q3_forward(cfgs[rope], ids, w, kv=kv, pos=pos)
            return out.kv, sample_token(out.logits[:, -1, :].astype(jnp.float32), key, temp, TOP_K, TOP_P)[..., 0]

        @partial(jax.jit, static_argnames=("rope",), donate_argnums=(2,))
        def _trace(w, ids, kv, pos, masks, rope):
            logits, kv, regions = forward_attn_trace(cfgs[rope], ids, w, kv, pos, masks)
            return kv, logits, regions

        @partial(jax.jit, static_argnames=("rope",), donate_argnums=(2,))
        def _plain(w, ids, kv, pos, rope):
            out = q3_forward(cfgs[rope], ids, w, kv=kv, pos=pos)
            return out.kv, out.logits

        self._step, self._decode, self._trace, self._plain = _step, _decode, _trace, _plain

    def cache_size(self, S):
        return S

    def new_cache(self, S):
        return self.model.init_kv(1, S)

    def prefill(self, cache, stream, rope):
        c, last = 0, None
        while c < len(stream):
            n = 1024 if len(stream) - c >= 1024 else 64
            cache, last = self._step(
                self.weights, self.put(stream[c : c + n]), cache, self.jnp.int32(c), rope=rope
            )
            c += n
        return cache, last

    def decode(self, cache, tok, pos, key, rope, temp, seen=None, pp=0.0):
        if pp:
            raise NotImplementedError("presence penalty is implemented for --arch qwen3_5 only")
        return self._decode(
            self.weights,
            tok[:, None].astype(self.jnp.int32),
            cache,
            self.jnp.int32(pos),
            key,
            rope=rope,
            temp=temp,
        ), seen

    def logits(self, cache, chunk, pos, rope):
        """Full logits [T, V] of a chunk (updates the cache)."""
        cache, lg = self._plain(self.weights, self.put(chunk), cache, self.jnp.int32(pos), rope=rope)
        return cache, lg[0]

    def regions_input(self, pd, pos0):
        S = len(pd)
        masks = np.zeros((N_GOLD + 3, S), np.float32)
        for j in range(N_GOLD):
            masks[j] = pd == j
        masks[N_GOLD] = pd == N_GOLD
        masks[N_GOLD + 1, :pos0] = pd[:pos0] < 0
        masks[N_GOLD + 2, pos0:] = 1.0
        return self.put_masks(masks)

    def trace(self, cache, chunk, n, pos, reg_in, rope, selftest=False):
        """Returns (cache, regions [L, H, n, R])."""
        pos = self.jnp.int32(pos)
        if selftest:
            cache2, lg_plain = self._plain(self.weights, self.put(chunk), cache, pos, rope=rope)
            cache, lg_tr, rg = self._trace(self.weights, self.put(chunk), cache2, pos, reg_in, rope=rope)
            check_tracer(
                np.asarray(lg_tr, np.float32)[0, :n],
                np.asarray(lg_plain, np.float32)[0, :n],
                np.asarray(rg, np.float32)[:, 0, :, :, :n, :].sum(-1),
                accept_numerical_mismatch=self.accept_numerical_mismatch,
            )
        else:
            cache, _, rg = self._trace(self.weights, self.put(chunk), cache, pos, reg_in, rope=rope)
        rg = np.asarray(rg, np.float32)[:, 0, :, :, :n, :]  # [L, Kh, G, n, R]
        return cache, rg.reshape(rg.shape[0], -1, n, rg.shape[-1])


class Qwen35Backend:
    """Qwen3.5 hybrid model through baselines/attention/qwen35_long.py (KV heads over the chips, chunked GatedDeltaNet,
    blockwise attention); regions on the 8 full-attention layers."""

    def __init__(self, model_id, native, selftest):
        import jax
        import jax.numpy as jnp

        os.environ["SINGLE_DEVICE"] = "1"  # q35.load: weights on one chip; Long replicates them
        from baselines.attention import qwen3_5 as q35
        from baselines.attention import qwen35_long as ql

        self.jax, self.jnp = jax, jnp
        m = q35.load(model_id)
        ref = None
        if selftest:
            ids = np.asarray(
                m.tokenizer("The Eiffel Tower is in Paris. The Colosseum is in Rome. " * 40)["input_ids"][
                    :192
                ],
                np.int32,
            )
            assert len(ids) == 192, len(ids)
            # Model.forward = partial(forward, cfg): (x, weights, ...); a cache is required by its linear layers
            ref = np.asarray(
                m.forward(jnp.asarray(ids)[None], m.weights, cache=m.init_cache(1, 256)).logits[0], np.float32
            )
        self.long = ql.Long(weights=m.weights, cfg=m.cfg, tokenizer=m.tokenizer, block=2048)
        jax.set_mesh(self.long.mesh)
        del m
        cfg = self.long.cfg
        self.layers = [i for i, lt in enumerate(cfg["layer_types"]) if lt != "linear_attention"]
        self.H = cfg["num_attention_heads"]
        assert self.long.n_model == cfg["num_key_value_heads"], (
            f"KV heads not split over chips ({self.long.n_model})"
        )

        self._first = jax.jit(penalized_sample, static_argnames=("temp", "pp"))
        if selftest:
            c = self.long.init_cache(2048)
            c, lg1 = self.long.run(c, ids[:128], 0, False)
            c, lg2 = self.long.run(c, ids[128:160], 128, False)
            outs = [np.asarray(lg1), np.asarray(lg2)]
            for t in range(160, 192):
                c, lg = self.long.run(c, ids[t : t + 1], t, False)
                outs.append(np.asarray(lg))
            got = np.concatenate(outs).astype(np.float64)
            kl, rel, agree = logit_agreement(ref.astype(np.float64), got)
            print(
                f"[gm_qwen] SELFTEST qwen35_long vs baselines/attention/qwen3_5.forward: mean KL(ref||long) {kl:.2e}, max rel "
                f"diff {rel:.2e}, argmax agree {agree:.3f} (info)",
                flush=True,
            )
            det = logit_agreement_detail(
                ref.astype(np.float64),
                got,
                {"prefill_chunked": (0, 128), "scan_T32": (128, 160), "decode": (160, 192)},
            )
            print(f"[gm_qwen] SELFTEST detail {det}", flush=True)
            assert det["worst_row_kl"] < 0.2, (
                "one position disagrees badly: qwen35_long vs baselines/attention/qwen3_5.forward"
            )
            # KL, not argmax agreement: bf16 rounding flips near-tied argmaxes (0.90 agreement on a tiny random model
            # over the 248k vocab) but leaves the distributions together; float32 agrees to ~1e-6
            # A real bug (RoPE, layer order, cache) gives a KL of order 1.
            assert kl < 5e-2, "qwen35_long does not match baselines/attention/qwen3_5.forward"

    def cache_size(self, S):
        return -(-S // self.long.block) * self.long.block

    def new_cache(self, S):
        return self.long.init_cache(self.cache_size(S))

    def prefill(self, cache, stream, rope):
        c, lg = 0, None
        while c < len(stream):
            n = 2048 if len(stream) - c >= 2048 else 64
            cache, lg = self.long.run(cache, stream[c : c + n], c, rope == "yarn")
            c += n
        return cache, lg[-1:]

    def decode(self, cache, tok, pos, key, rope, temp, seen=None, pp=0.0):
        cache, lg = self.long.run(cache, tok.astype(self.jnp.int32), pos, rope == "yarn")
        if seen is None:
            seen = self.jnp.zeros(lg.shape[-1], bool)
        nxt, seen = self._first(lg, key, temp=temp, seen=mark_seen(seen, tok), pp=float(pp))
        return (cache, nxt), seen

    def logits(self, cache, chunk, pos, rope):
        return self.long.run(cache, chunk, pos, rope == "yarn")

    def regions_input(self, pd, pos0):
        rid = np.full(len(pd), N_GOLD + 1, np.int32)
        rid[pd >= 0] = pd[pd >= 0]
        rid[pos0:] = N_GOLD + 2
        return self.jnp.asarray(rid)

    def trace(self, cache, chunk, n, pos, reg_in, rope, selftest=False):
        cache, lg, rg = self.long.run(cache, chunk, pos, rope == "yarn", reg_in, N_GOLD + 3)
        rg = np.asarray(rg, np.float32)[:, :, :n, :]  # [L_full, H, n, R]
        if selftest:
            rs = rg.sum(-1)
            print(f"[gm_qwen] SELFTEST region sums [{rs.min():.4f}, {rs.max():.4f}]", flush=True)
            assert abs(rs - 1).max() < 1e-2, "regions do not partition the cache"
        return cache, rg


VALIDATION_WARNINGS = []


def check_tracer(a, b, rs, accept_numerical_mismatch=False):
    rel = float(np.abs(a - b).max() / np.abs(b).max())
    print(
        f"[gm_qwen] SELFTEST logits rel diff {rel:.2e}, same argmax {(a.argmax(-1) == b.argmax(-1)).mean():.3f}"
        f", region sums [{rs.min():.4f}, {rs.max():.4f}]",
        flush=True,
    )
    assert np.isfinite(a).all() and np.isfinite(b).all() and np.isfinite(rs).all(), "nonfinite tracer output"
    assert abs(rs - 1).max() < 1e-2, "regions do not partition the cache"
    if rel >= 1e-2:
        if not accept_numerical_mismatch:
            raise AssertionError("tracer does not match forward()")
        warning = {
            "check": "tracer_vs_forward",
            "relative_logit_difference": rel,
            "original_tolerance": 1e-2,
            "accepted_by_user": True,
        }
        VALIDATION_WARNINGS.append(warning)
        print(f"[gm_qwen] USER_ACCEPTED_NUMERICAL_WARNING {warning}", flush=True)


def parse_args(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=sorted(DATASETS), required=True)
    ap.add_argument("--arch", choices=sorted(ARCH), default="qwen3")
    ap.add_argument("--model", default=None, help="default: the arch's 4B model")
    ap.add_argument("--filler", default="none", choices=["none", "wiki"] + sorted(DATASETS))
    ap.add_argument("--wiki_tsv", default=None)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--num_questions", type=int, default=128)
    ap.add_argument(
        "--select_questions", type=int, default=32, help="extra questions for head/layer selection"
    )
    ap.add_argument("--select_D", type=int, default=512)
    ap.add_argument("--grid", default="0,8,32,128,512")
    ap.add_argument(
        "--end",
        choices=["none", "add", "replace"],
        default="add",
        help="largest D that fits the YaRN window: add it after the grid / only in place of dropped points",
    )
    ap.add_argument("--add_end", action="store_true", help="(kept for old commands; same as --end add)")
    ap.add_argument(
        "--shard", default="0/1", help="i/n: this process runs the questions with index %% n == i"
    )
    ap.add_argument("--max_resp", type=int, default=1536)
    ap.add_argument(
        "--temperature", type=float, default=TEMP, help="sampling temperature (top_p 0.95, top_k 20)"
    )
    ap.add_argument(
        "--presence_penalty",
        type=float,
        default=0.0,
        help="vLLM-style presence penalty on output tokens (Qwen3.5 card: 1.5); JAX generation (--stage all) only",
    )
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--trace_chunk", type=int, default=32)
    ap.add_argument(
        "--stage",
        choices=["gen", "trace", "all"],
        default="all",
        help="gen: vLLM generates the responses (one --rope at a time, its own process); trace: JAX "
        "teacher-forces those exact token ids and records the attention mass; all: JAX does both",
    )
    ap.add_argument("--rope", choices=["native", "yarn", "both"], default="both", help="gen: which points")
    ap.add_argument(
        "--gen_batch", type=int, default=64, help="gen: prompts per vLLM generate call (saved after each)"
    )
    ap.add_argument("--tp", type=int, default=4, help="gen: vLLM tensor parallel size")
    ap.add_argument(
        "--selftest", action="store_true", help="check the tracer against forward() on the first point"
    )
    ap.add_argument(
        "--only_trace_D",
        default="",
        help="Trace only these comma-separated D contexts; preserve original prompt plan",
    )
    ap.add_argument("--exclude_trace_D", default="", help="Exclude delegated comma-separated D contexts")
    ap.add_argument(
        "--accept_numerical_mismatch",
        action="store_true",
        help="User-approved diagnostic tracing: retain failed finite logit/correlation checks as explicit warnings",
    )
    ap.add_argument("--dry_run", action="store_true")
    return ap.parse_args(argv)


def setup(args):
    """Everything both stages must agree on: tokenizer, questions, distractor order, D/rope plan, jobs, and the exact
    token ids of each point's prompt."""
    from utils.artifacts.hub import dataset_namespace

    hf_user = dataset_namespace()
    P = argparse.Namespace()
    P.model_id = args.model or ARCH[args.arch]["model"]
    P.native = ARCH[args.arch]["native"]
    P.S_yarn = int(P.native * YARN_FACTOR)
    P.shard_i, P.shard_n = (int(x) for x in args.shard.split("/"))
    grid = [int(x) for x in args.grid.split(",")]
    nq = args.num_questions + args.select_questions
    qs, corpus, by_id = load_questions(args.dataset, nq, hf_user)
    filler = (
        load_wiki(args.wiki_tsv)
        if args.filler == "wiki"
        else []
        if args.filler == "none"
        else load_corpus_docs(args.filler, hf_user)
    )
    # same order as the ReLay-LM runs: their gold set is the first num_questions questions' golds
    rep_gold = {g for q in qs[: args.num_questions] for g in q["gold_ids"]}
    rep_titles = {doc_title(by_id[g]) for g in rep_gold} - {""}
    order = distractor_order(corpus, rep_gold, rep_titles, filler, args.seed)
    sel_gold = {g for q in qs[args.num_questions :] for g in q["gold_ids"]}
    sel_titles = {doc_title(by_id[g]) for g in sel_gold} - {""}

    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(P.model_id)
    NL = tok("\n", add_special_tokens=False)["input_ids"][-1]
    SEP = tok("\n\n", add_special_tokens=False)["input_ids"]
    MARK = "\x00DOCS\x00"
    shell = tok.apply_chat_template(
        [
            {
                "role": "user",
                "content": f"Read the documents and answer the question.\n\n{MARK}\n\nQuestion: \x00Q\x00",
            }
        ],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=True,
    )
    head_txt, rest = shell.split(MARK)
    head_ids = tok(head_txt, add_special_tokens=False)["input_ids"]

    def tail_ids(q):
        return tok(rest.replace("\x00Q\x00", q["question"]), add_special_tokens=False)["input_ids"]

    doc_ids_cache = {}

    def doc_ids(text):
        if text not in doc_ids_cache:
            doc_ids_cache[text] = tok(text, add_special_tokens=False)["input_ids"]
        return doc_ids_cache[text]

    need = max(grid + [args.select_D])
    cum = [0]
    for _, t in order:
        if len(cum) > need and cum[-1] > P.S_yarn:
            break
        cum.append(cum[-1] + len(doc_ids(t)) + len(SEP))
    cum = np.array(cum)
    gold_tok = {g: len(doc_ids(by_id[g])) + len(SEP) for g in {g for q in qs for g in q["gold_ids"]}}
    over = len(head_ids) + max(len(tail_ids(q)) for q in qs) + 64 + 1
    max_gold = max(sum(gold_tok[g] for g in q["gold_ids"]) for q in qs)

    def ctx_len(d):
        return int(cum[d]) + max_gold + over if d < len(cum) else 10**12

    d_end = int(np.searchsorted(cum, P.S_yarn - args.max_resp - max_gold - over, side="right")) - 1
    P.grid = fit_grid(grid, ctx_len, args.max_resp, P.S_yarn, d_end, "add" if args.add_end else args.end)
    P.plan = rope_plan({d: ctx_len(d) for d in P.grid}, args.max_resp, P.grid, native=P.native)
    P.sel_rope = "native" if ctx_len(args.select_D) + args.max_resp <= P.native else "yarn"
    jobs = [(qi, D, rope) for D, rope in P.plan for qi in range(args.num_questions)]
    jobs += [(qi, args.select_D, P.sel_rope) for qi in range(args.num_questions, nq)]
    P.jobs = [j for j in jobs if j[0] % P.shard_n == P.shard_i]
    P.S_of = {
        (D, rope): min(
            P.S_yarn if rope == "yarn" else P.native, -(-(ctx_len(D) + args.max_resp + 64) // 4096) * 4096
        )
        for _, D, rope in P.jobs
    }
    P.ctx_len, P.qs, P.tok, P.NL = ctx_len, qs, tok, NL
    # end-of-sequence ids from this model's own tokenizer (Qwen3 and Qwen3.5 vocabularies differ)
    P.eos = {int(tok.eos_token_id)} | {
        int(i)
        for i in tok.convert_tokens_to_ids(["<|im_end|>", "<|endoftext|>"])
        if i is not None and i != tok.unk_token_id
    }

    def point(qi, D, rope):
        """(stream token ids, pdoc per position: gold slot j / N_GOLD distractor / -1 other, golds, S)."""
        q = qs[qi]
        golds = q["gold_ids"][:N_GOLD]
        # selection questions: drop their own gold titles from the shared order (it only guards the reported golds)
        dist = (
            [t for _, t in order[:D]]
            if qi < args.num_questions
            else [t for _, t in order[: D + 256] if doc_title(t) not in sel_titles][:D]
        )
        assert len(dist) == D, (q["qid"], D, len(dist))
        stream, pdoc = list(head_ids), [-1] * len(head_ids)
        for kind, i in interleave(dist, golds, gold_depths(q["qid"], len(golds))):
            ids = doc_ids(by_id[golds[i]] if kind == "gold" else dist[i])
            stream += ids + SEP
            pdoc += [i if kind == "gold" else N_GOLD] * len(ids) + [-1] * len(SEP)
        tl = tail_ids(q)
        n_pad = -(len(stream) + len(tl)) % 64
        stream += [NL] * n_pad + tl
        pdoc += [-1] * (n_pad + len(tl))
        return (
            stream,
            pdoc,
            golds,
            P.S_of.get((D, rope))
            or min(
                P.S_yarn if rope == "yarn" else P.native,
                -(-(len(stream) + args.max_resp + 64) // 4096) * 4096,
            ),
        )

    P.point = point
    # probes for the vLLM-vs-JAX check: question 0 at a short point (D=32, ~5k tokens: prompt log-probs of a long
    # prompt can OOM the vLLM engine) under each RoPE the plan uses. YaRN changes every position (attention factor,
    # low frequencies), so a short prompt still separates the two settings; the trace stage checks that it does.
    P.probes = [(0, min(32, max(P.grid)), r) for r in ("native", "yarn") if any(rr == r for _, rr in P.plan)]
    return P


def key_of(qi, D, rope):
    return f"{qi}|{D}|{rope}"


def sample_seed(qid, D, rope):
    return int(hashlib.sha1(f"{qid}|{D}|{rope}".encode()).hexdigest()[:7], 16)


def run_gen(args, P, resp_path):
    """vLLM (TPU, MODEL_IMPL_TYPE=vllm: vLLM's own torch model and RoPE incl. YaRN, run through torchax) generates the
    response token ids of every job of one rope setting, plus prompt log-probs of the probes."""
    os.environ.setdefault("MODEL_IMPL_TYPE", "vllm")
    os.environ.setdefault("VLLM_CONFIGURE_LOGGING", "1")
    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt

    if args.presence_penalty:
        raise SystemExit(
            "vllm-tpu's sampler has no penalties (it would silently ignore presence_penalty): generate "
            "with --stage all (JAX) instead"
        )
    responses = json.load(open(resp_path)) if os.path.exists(resp_path) else {}

    def save():
        json.dump(responses, open(resp_path + ".tmp", "w"))
        os.replace(resp_path + ".tmp", resp_path)

    ropes = ["native", "yarn"] if args.rope == "both" else [args.rope]
    for rope in ropes:
        jobs = [j for j in P.jobs if j[2] == rope and key_of(*j) not in responses]
        probes = [
            p
            for p in P.probes
            if p[2] == rope and responses.get(f"probe|{key_of(*p)}", {}).get("v") != PROBE_VERSION
        ]
        if not jobs and not probes:
            continue
        max_len = P.S_yarn if rope == "yarn" else P.native
        over = {}
        if rope == "yarn":
            # vLLM 0.12 applies DICT-valued hf_overrides after get_config has already turned rope_scaling into
            # rope_parameters (config/model.py: dict_overrides -> _apply_dict_overrides, a plain setattr), so a
            # rope_scaling override never reaches the model (box run 2026-11-11 06:23). Override rope_parameters
            # itself -- what get_rope reads -- in full, rope_theta included (get_rope takes base from it).
            from transformers import AutoConfig

            theta = float(AutoConfig.from_pretrained(P.model_id).rope_theta)
            over = {
                "rope_parameters": {
                    "rope_type": "yarn",
                    "factor": YARN_FACTOR,
                    "rope_theta": theta,
                    "original_max_position_embeddings": P.native,
                },
                "max_position_embeddings": max_len,
            }
        print(
            f"[gm_vllm] {rope}: {len(jobs)} jobs, {len(probes)} probes; LLM max_model_len {max_len}, hf_overrides "
            f"{over}, MODEL_IMPL_TYPE={os.environ['MODEL_IMPL_TYPE']}",
            flush=True,
        )
        llm = LLM(
            model=P.model_id,
            tensor_parallel_size=args.tp,
            dtype="bfloat16",
            max_model_len=max_len,
            hf_overrides=over,
            seed=0,
            enable_prefix_caching=False,
        )
        cfg = llm.llm_engine.model_config.hf_config
        print(
            f"[gm_vllm] engine rope_parameters {getattr(cfg, 'rope_parameters', None)}, max_position_embeddings "
            f"{getattr(cfg, 'max_position_embeddings', None)}",
            flush=True,
        )
        rp = getattr(llm.llm_engine.model_config.hf_text_config, "rope_parameters", None) or {}
        if rope == "yarn":
            assert (
                rp.get("rope_type") == "yarn"
                and float(rp.get("factor", 0)) == YARN_FACTOR
                and int(rp.get("original_max_position_embeddings", 0)) == P.native
                and float(rp.get("rope_theta", 0)) == theta
            ), f"YaRN not applied: {rp}"
        else:
            assert rp.get("rope_type", "default") == "default", f"native engine has rope scaling: {rp}"
        for p in probes:
            # tpu-inference returns no prompt log-probs (tpu_runner sets them to None), so the probe is generated
            # tokens: 128 tokens sampled at T=1 (top-k 1000, no top-p: low-probability tokens make the log-probs sensitive to
            # any model/RoPE difference) with each sampled token's log-prob; the trace stage teacher-forces them in JAX.
            stream = P.point(*p)[0]
            out = llm.generate(
                [TokensPrompt(prompt_token_ids=stream)],
                # logprobs=1, not 0: tpu-inference only computes log-probs when logprobs > 0
                # (layers/jax/sample/sampling_metadata.py); the dict then holds top-1 + the sampled token
                # top_k=1000, not 0: tpu-inference turns top_k <= 0 (and >= vocab) into top_k=1, i.e.
                # greedy (runner/input_batch.py); 1000 at T=1 is effectively unrestricted sampling.
                # The reported log-probs are of the raw logits either way (tpu_runner logprobs path).
                SamplingParams(
                    max_tokens=128, temperature=1.0, top_k=1000, top_p=1.0, logprobs=1, ignore_eos=True
                ),
                use_tqdm=False,
            )[0]
            c = out.outputs[0]
            toks = list(map(int, c.token_ids))
            assert c.logprobs is not None and len(c.logprobs) == len(toks), (
                "vLLM returned no sample log-probs"
            )
            lps = [float(d[t].logprob) for d, t in zip(c.logprobs, toks)]
            responses[f"probe|{key_of(*p)}"] = {
                "v": PROBE_VERSION,
                "n_prompt": len(stream),
                "tokens": toks,
                "logprobs": lps,
            }
            save()
            print(
                f"[gm_vllm] probe {key_of(*p)}: {len(stream)} prompt tokens, {len(toks)} sampled, mean log-prob "
                f"{np.mean(lps):.3f}",
                flush=True,
            )
        for b in range(0, len(jobs), args.gen_batch):
            part = jobs[b : b + args.gen_batch]
            prompts, params = [], []
            for qi, D, r in part:
                stream, _, _, S = P.point(qi, D, r)
                cap = min(args.max_resp, S - len(stream) - 1)
                prompts.append(TokensPrompt(prompt_token_ids=stream))
                # no per-request seed: tpu-inference rejects it ("JAX does not support per-request seed"); the engine
                # seed (LLM(seed=0)) applies, so a resumed run does not redraw the same samples
                params.append(
                    SamplingParams(
                        temperature=args.temperature,
                        top_p=TOP_P,
                        top_k=TOP_K,
                        max_tokens=cap,
                        skip_special_tokens=False,
                    )
                )
            t1 = time.perf_counter()
            outs = llm.generate(prompts, params, use_tqdm=False)
            for (qi, D, r), o in zip(part, outs):
                c = o.outputs[0]
                responses[key_of(qi, D, r)] = {
                    "tokens": list(map(int, c.token_ids)),
                    "finish": c.finish_reason,
                    "n_prompt": len(o.prompt_token_ids),
                }
            save()
            print(
                f"[gm_vllm] {rope} {b + len(part)}/{len(jobs)} ({time.perf_counter() - t1:.0f}s); e.g. "
                f"{P.tok.decode(outs[0].outputs[0].token_ids)[-120:]!r}",
                flush=True,
            )
        del llm
    print("[gm_vllm] gen done", flush=True)


def check_probe(be, P, probe, rec, rope_used):
    """JAX log-probs of the tokens vLLM sampled after the probe prompt vs vLLM's own: same model and RoPE -> close.
    Returns (mean |diff|, correlation, n tokens)."""
    stream, _, _, S = P.point(*probe)
    toks, ref = rec["tokens"], np.asarray(rec["logprobs"], np.float64)
    cache = be.new_cache(S)
    cache, _ = be.prefill(cache, stream[:-64], rope_used)  # stream length is a multiple of 64
    # inputs: the last 64 prompt tokens, then the sampled tokens; logits row i predicts the next token
    ids = stream[-64:] + toks[:-1]
    T = -(-len(ids) // 64) * 64
    cache, lg = be.logits(cache, ids + [P.NL] * (T - len(ids)), len(stream) - 64, rope_used)
    lg = np.asarray(lg, np.float64)[63 : 63 + len(toks)]  # row 63 = last prompt token -> predicts toks[0]
    m = lg.max(-1, keepdims=True)
    lsm = lg - m - np.log(np.exp(lg - m).sum(-1, keepdims=True))
    mine = lsm[np.arange(len(toks)), toks]
    del cache
    return float(np.abs(mine - ref).mean()), float(np.corrcoef(mine, ref)[0, 1]), len(toks)


def main():
    args = parse_args()
    t0 = time.perf_counter()
    P = setup(args)
    print(
        f"[gm_qwen] {args.dataset} {args.arch} stage {args.stage} shard {args.shard}: plan {P.plan}, context "
        f"tokens {[P.ctx_len(d) for d in P.grid]}, select D={args.select_D} ({P.sel_rope}), probes {P.probes}, "
        f"{len(P.jobs)} jobs ({time.perf_counter() - t0:.0f}s)",
        flush=True,
    )
    if args.dry_run:
        return
    sfx = "" if P.shard_n == 1 else f".shard{P.shard_i}of{P.shard_n}"
    os.makedirs(args.out_dir, exist_ok=True)
    resp_path = os.path.join(args.out_dir, f"{args.dataset}.responses{sfx}.json")
    if args.stage == "gen":
        run_gen(args, P, resp_path)
        return

    import jax

    from retrieval_layer.network.generation import sample_token

    be = (
        Qwen35Backend(P.model_id, P.native, args.selftest)
        if args.arch == "qwen3_5"
        else Qwen3Backend(P.model_id, P.native, args.accept_numerical_mismatch)
    )
    jnp = jax.numpy
    responses = None
    if args.stage == "trace":
        responses = json.load(open(resp_path))
        for p in P.probes:  # vLLM and JAX must be the same model, RoPE included
            rec = responses.get(f"probe|{key_of(*p)}")
            if rec is None or rec.get("v") != PROBE_VERSION:
                raise SystemExit(f"no vLLM probe {key_of(*p)} in {resp_path}")
            mad, corr, n = check_probe(be, P, p, rec, p[2])
            other = "native" if p[2] == "yarn" else "yarn"
            mad_x, corr_x, _ = check_probe(be, P, p, rec, other)
            print(
                f"[gm_qwen] PROBE {key_of(*p)}: JAX ({p[2]}) vs vLLM log-prob mean |diff| {mad:.4f}, corr {corr:.4f} "
                f"({n} tokens); JAX with the other RoPE ({other}) vs vLLM: {mad_x:.4f}, corr {corr_x:.4f} "
                f"(what a RoPE mismatch looks like)",
                flush=True,
            )
            assert np.isfinite(mad) and np.isfinite(corr) and mad < 0.15, "large/nonfinite probe mismatch"
            if corr <= 0.98:
                if not args.accept_numerical_mismatch:
                    raise AssertionError("vLLM and JAX disagree on the probe: not the same model/RoPE")
                warning = {
                    "check": "vllm_vs_jax",
                    "probe": key_of(*p),
                    "mad": mad,
                    "correlation": corr,
                    "original_min_correlation": 0.98,
                    "accepted_by_user": True,
                }
                VALIDATION_WARNINGS.append(warning)
                print(f"[gm_qwen] USER_ACCEPTED_NUMERICAL_WARNING {warning}", flush=True)
            assert mad < 0.5 * mad_x, (
                "the probe does not separate the two RoPE settings: the check proves nothing"
            )

    out_dir = os.path.join(args.out_dir, args.dataset)
    os.makedirs(out_dir, exist_ok=True)
    index_path = os.path.join(args.out_dir, f"{args.dataset}{sfx}.json")
    index = json.load(open(index_path)) if os.path.exists(index_path) else {}
    if index:
        previous = index["config"]
        if index["model"] != P.model_id or any(
            previous.get(k) != v for k, v in vars(args).items() if k not in ("dry_run", "selftest")
        ):
            raise ValueError("Output already contains a different model or protocol")
    index.update(
        {
            "config": vars(args),
            "model": P.model_id,
            "plan": P.plan,
            "select": [args.select_D, P.sel_rope],
            "layers": be.layers,
            "heads": be.H,
            "context_tokens": {str(d): P.ctx_len(d) for d in P.grid},
            "generator": "vllm" if args.stage == "trace" else "jax",
        }
    )
    index.setdefault("records", {})

    def save_index():
        index["validation_warnings"] = list(VALIDATION_WARNINGS)
        json.dump(index, open(index_path + ".tmp", "w"), indent=1)
        os.replace(index_path + ".tmp", index_path)

    # done = rec file AND index entry: after a restart the index pulled from GCS can lag the rec files by one sync
    # interval, and a point without its index entry (response text, cap flag) would be lost -- redo it instead
    todo = [
        j
        for j in P.jobs
        if not (
            os.path.exists(os.path.join(out_dir, f"rec_{j[0]}_{j[1]}_{j[2]}.npz"))
            and key_of(*j) in index["records"]
        )
    ]
    only_D = {int(x) for x in args.only_trace_D.split(",") if x}
    exclude_D = {int(x) for x in args.exclude_trace_D.split(",") if x}
    if only_D or exclude_D:
        assert args.stage == "trace", "context partitioning requires saved-response tracing"
        todo = [j for j in todo if (not only_D or j[1] in only_D) and j[1] not in exclude_D]
        print(
            f"[gm_qwen] CONTEXT_PARTITION only_D={sorted(only_D)} exclude_D={sorted(exclude_D)}; {len(todo)} pending",
            flush=True,
        )
    if responses is not None:
        missing = [j for j in todo if key_of(*j) not in responses]
        if missing:
            print(
                f"[gm_qwen] WARNING {len(missing)} jobs have no vLLM response yet; skipped: {missing[:5]}",
                flush=True,
            )
        todo = [j for j in todo if key_of(*j) in responses]
    print(f"[gm_qwen] {len(todo)}/{len(P.jobs)} points to do", flush=True)
    selftested = not args.selftest
    for qi, D, rope in todo:
        rec_path = os.path.join(out_dir, f"rec_{qi}_{D}_{rope}.npz")
        t1 = time.perf_counter()
        q = P.qs[qi]
        stream, pdoc, golds, S = P.point(qi, D, rope)
        pos0 = len(stream)
        cap = min(args.max_resp, S - pos0 - 1)
        if cap < 64:
            raise SystemExit(f"{q['qid']} D={D}: context {pos0} leaves no room in {S}")
        cache = be.new_cache(S)
        cache, last = be.prefill(cache, stream, rope)
        t_pre = time.perf_counter() - t1
        if responses is not None:
            gen = responses[key_of(qi, D, rope)]["tokens"][:cap]
            done = responses[key_of(qi, D, rope)]["finish"] == "stop"
        else:
            key = jax.random.fold_in(jax.random.PRNGKey(42), sample_seed(q["qid"], D, rope))
            key, sk = jax.random.split(key)
            nxt = sample_token(last.astype(jnp.float32), sk, args.temperature, TOP_K, TOP_P)[
                ..., 0
            ]  # no output yet
            gen, done, seen = [], False, None
            while not done and len(gen) < cap:
                block = []
                for i in range(min(64, cap - len(gen))):
                    block.append(nxt)
                    key, sk = jax.random.split(key)
                    (cache, nxt), seen = be.decode(
                        cache,
                        nxt,
                        pos0 + len(gen) + i,
                        sk,
                        rope,
                        args.temperature,
                        seen,
                        args.presence_penalty,
                    )
                for t in np.asarray(jnp.stack(block, axis=1))[0].tolist():
                    gen.append(int(t))
                    if int(t) in P.eos:
                        done = True
                        break
        t_gen = time.perf_counter() - t1 - t_pre
        resp = [t for t in gen if t not in P.eos]
        if not resp:
            print(f"[gm_qwen] {q['qid']} D={D} {rope}: empty response", flush=True)
            resp = gen[:1] or [P.NL]
        # replay: inputs [last prompt token, resp[:-1]] at positions pos0-1 ... (the reads that predict resp)
        ids_tr = [stream[-1]] + resp[:-1]
        pd = np.array(pdoc + [-1] * (S - len(pdoc)))
        pd = np.pad(pd, (0, be.cache_size(S) - S), constant_values=-1)
        reg_in = be.regions_input(pd, pos0)
        regs = []
        for c0 in range(0, len(ids_tr), args.trace_chunk):
            chunk = ids_tr[c0 : c0 + args.trace_chunk]
            n = len(chunk)
            chunk = chunk + [P.NL] * (args.trace_chunk - n)
            cache, rg = be.trace(cache, chunk, n, pos0 - 1 + c0, reg_in, rope, selftest=not selftested)
            selftested = True
            regs.append(rg)
        regs = np.concatenate(regs, axis=2)  # [L, H, T, R]
        m = pool_regions(regs, len(golds))
        text = P.tok.decode(gen, skip_special_tokens=True)
        # final answer = text after the last </think> (Qwen3.5's template puts the opening <think> in the prompt)
        answer = text.rsplit("</think>", 1)[-1].strip() if "</think>" in text else ""
        np.savez_compressed(
            rec_path + ".tmp.npz",
            gold_mass=m["gold_mass"].astype(np.float32),
            doc_share=m["doc_share"].astype(np.float32),
            gold_each=m["gold_each"].astype(np.float32),
            gold_sum=m["gold_sum"],
            doc_sum=m["doc_sum"],
            total_sum=m["total_sum"],
        )
        os.replace(rec_path + ".tmp.npz", rec_path)
        index["records"][key_of(qi, D, rope)] = {
            "qid": q["qid"],
            "split": "report" if qi < args.num_questions else "select",
            "D": D,
            "rope": rope,
            "context_tokens": pos0,
            "gold_docs": len(golds),
            "n_resp": len(resp),
            "hit_cap": not done,
            "gold_mass_mean_lh": float(np.nanmean(m["gold_mass"])),
            "gold_mass_max_lh": float(np.nanmax(m["gold_mass"])),
            "answer": q["answer"],
            "response": text,
            "pred": answer,
            "t_prefill": t_pre,
            "t_gen": t_gen,
            "t_total": time.perf_counter() - t1,
        }
        save_index()
        print(
            f"[gm_qwen] {q['qid']} D={D} {rope}: ctx {pos0}, resp {len(resp)} (cap {not done}), gold mass mean "
            f"{np.nanmean(m['gold_mass']):.3f} max {np.nanmax(m['gold_mass']):.3f}, doc share "
            f"{np.nanmean(m['doc_share']):.3f}, prefill {t_pre:.0f}s gen {t_gen:.0f}s total "
            f"{time.perf_counter() - t1:.0f}s",
            flush=True,
        )
        del cache
    print(f"[gm_qwen] done ({time.perf_counter() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
