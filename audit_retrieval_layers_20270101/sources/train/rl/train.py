"""Joint DAPO training over shared multi-hop QA corpora.

Each on-policy update replays the slot indices selected during decoding. The
update recomputes the selected scores to differentiate the query and encoder
without repeating a full-bank search. The CPU TRL process supplies the DAPO
loss gradients. See python -m train.rl for the paper settings.
"""

from __future__ import annotations

import json
import hashlib
import os
import re
import sys
import tempfile
import time
from functools import partial
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np
import optax
import orbax.checkpoint as ocp
from dotenv import load_dotenv
from jax.sharding import PartitionSpec as P
from omegaconf import OmegaConf

import retrieval_layer.attention.layer as layer_module
from data.corpus.documents import DocumentsDataset
from retrieval_layer.attention.bank import (
    collect_corpus,
    model_mesh,
    place_bank,
    put_global,
)
from utils.artifacts.hub import dataset_namespace, load_rl_split
from utils.runtime.text import split_thinking
from retrieval_layer import get_model
from retrieval_layer.network.qwen3 import rms_norm
from train.rl.rollout import decode_rec, filtered_logits, prefill_many
from train.rl.rewards import (
    OpenRouterLLMJudge,
    soft_overlong_penalty,
    length_only_groups,
    judge_rewards,
)
from utils.artifacts.checkpoint import (
    load_inference_checkpoint,
    resolve_train_cfg,
    setup_gcs_credentials,
)
from train.rl.joint_encoder import TrainingInvariantError, finite_tree, require_finite
from data.corpus.prepare import (
    load_qa,
    cohort_questions,
    draw_questions,
    normalized_question,
    question_cursor,
    question_digest,
    question_order,
)

# --------------------------------------------------------------------------- top-k replay lookup
REPLAY_KEY = None  # "main_model.layers.<retrieval layer>.retrieval_replay_idx": replayed top-K indices
_orig_lookup_chunked = layer_module.retrieval_lookup_chunked


def _replay_lookup_chunked(q, w, cfg, collect_aux=False, return_all_scores=None):
    """Reuse the rollout top-k slots when differentiating the policy."""
    idx = w.get("retrieval_replay_idx")
    K = int(cfg["retrieval_top_k"])
    temp = layer_module._retrieval_temperature(cfg)
    D = q.shape[-1]
    s5 = P("data", "model", None, None, None)

    if idx is not None:
        retrieval_k, retrieval_v = w["retrieval_k"], w["retrieval_v"]
        k_sel = retrieval_k.at[idx].get(out_sharding=s5)  # [B,N,T,C,D]
        if not cfg.get("retrieval_k_prenormed", False):
            k_sel = rms_norm(k_sel, w["retrieval_k_norm"], cfg["rms_norm_eps"])
        q_t = jnp.transpose(q, (0, 2, 1, 3))  # [B,N,T,D]
        logits_all = jnp.einsum(
            "bntd,bntkd->bntk",
            q_t,
            k_sel.astype(q.dtype),
            preferred_element_type=q.dtype,
            out_sharding=P("data", "model", None, None),
        )
        logits_all = logits_all / jnp.sqrt(jnp.array(D, dtype=jnp.float32))
        logits_k = logits_all[..., :K]
        idx_k = idx[..., :K]
        ts = layer_module.retrieval_weight_from_logits(logits_k, temp).astype(q.dtype)
        tv = retrieval_v.at[idx_k].get(out_sharding=s5)  # [B,N,T,K,Dv]
        return (
            ts,
            tv,
            ({"retrieval_top_k_indices": idx, "retrieval_top_k_logits": logits_all} if collect_aux else None),
        )

    return _orig_lookup_chunked(q, w, cfg, collect_aux, return_all_scores)


layer_module.retrieval_lookup_chunked = _replay_lookup_chunked


def normalized_rollout_keys(keys, norm, *, eps):
    """Normalize the raw bank once per rollout using the reader precision."""
    return rms_norm(keys.astype(jnp.bfloat16), norm.astype(jnp.bfloat16), eps)


def _tok_logp_entropy(
    forward,
    temperature,
    params,
    tokens,
    pad_mask,
    top_k=20,
    top_p=0.95,
    support=None,
):
    """Per-token log-prob of the next token, entropy [B,S-1]."""
    out = forward(tokens, params, pad_mask=pad_mask, collect_aux=False)
    logits = out.logits  # [B,S,V]
    lg = jax.sharding.reshard(logits[:, :-1, :], P("data", None, None))
    if support is None:
        scaled, ids = filtered_logits(lg, temperature, top_k, top_p)
    else:
        # The cached decode and the dense replay can round logits differently.
        # Keep the sampled policy's discrete support fixed while differentiating
        # the replay logits, including the same temperature and normalization.
        ids = support
        safe_ids = jnp.maximum(ids, 0)
        values = jnp.take_along_axis(lg, safe_ids, axis=-1)
        scaled = jnp.where(ids >= 0, values / temperature, -jnp.inf)
    scaled = scaled.astype(jnp.float32)
    logp = jax.nn.log_softmax(scaled, axis=-1)
    match = ids == tokens[:, 1:, None]
    chosen = jnp.max(jnp.where(match, logp, -jnp.inf), axis=-1)
    ent = -jnp.sum(jnp.exp(logp) * jnp.where(jnp.isfinite(logp), logp, 0), axis=-1)
    return chosen, ent


def make_grad_fn(
    forward,
    temperature,
    joint_encoder=False,
    top_k=20,
    top_p=0.95,
):
    @jax.jit
    def grad_step(trainable, frozen, tokens, pad_mask, idx, g_logp, g_ent, support=None):
        def losses(tr, *banks):
            # Keep the reader gather on the original replicated BF16 view.
            bank = (
                {k: jax.sharding.reshard(v.astype(jnp.bfloat16), P()) for k, v in banks[0].items()}
                if banks
                else {}
            )
            lp, ent = _tok_logp_entropy(
                forward,
                temperature,
                {**frozen, **tr, **bank, REPLAY_KEY: idx},
                tokens,
                pad_mask,
                top_k=top_k,
                top_p=top_p,
                support=support,
            )
            lp = jnp.where(g_logp[:, 1:] != 0, lp, 0)
            loss = (g_logp[:, 1:] * lp + g_ent[:, 1:] * ent).sum()
            return loss

        primals = (trainable,)
        if joint_encoder:
            primals += (
                {
                    k: jax.sharding.reshard(frozen[k], P("data", None)).astype(jnp.float32)
                    for k in ("main_model.retrieval_k", "main_model.retrieval_v")
                },
            )
        values, pullback = jax.vjp(losses, *primals)

        def component(cotangent):
            result = pullback(cotangent)
            if not joint_encoder:
                return result[0]
            g, bg = result
            bg = jax.tree.map(lambda x: jax.sharding.reshard(x, P("data", None)), bg)
            return g, bg

        return values, component(jnp.ones_like(values))

    @jax.jit
    def logp_step(trainable, frozen, tokens, pad_mask, idx, support=None):
        """Forward only: per-token log-probs and entropies, both [B,S-1]."""
        lp, ent = _tok_logp_entropy(
            forward,
            temperature,
            {**frozen, **trainable, REPLAY_KEY: idx},
            tokens,
            pad_mask,
            top_k=top_k,
            top_p=top_p,
            support=support,
        )
        return lp, ent

    return grad_step, logp_step


# --------------------------------------------------------------------------- helpers
def build_model(args):
    train_cfg, _, _ = resolve_train_cfg(OmegaConf.create({"checkpoint_dir": args.sft_ckpt}))
    model_cfg = OmegaConf.create(OmegaConf.to_container(train_cfg.model, resolve=True))
    model_cfg.retrieval.approx_topk = False
    projections = [rf"\.{name}_proj$" for name in ("gate", "up", "down", "q", "k", "v", "o")]
    model_cfg.main_model.lora = {
        "enabled": True,
        "rank": args.lora_rank,
        "alpha": args.lora_alpha,
        "params": projections,
    }
    model_cfg.embed_model.lora = {
        "enabled": True,
        "rank": args.encoder_lora_rank,
        "alpha": args.encoder_lora_alpha,
        "params": projections,
    }
    model = get_model(model_cfg, tp_devices=1)
    root, step = args.sft_ckpt.rstrip("/").rsplit("/", 1)
    manager = ocp.CheckpointManager(
        root if root.startswith("gs://") else str(Path(root).resolve()),
        ocp.PyTreeCheckpointer(),
        options=ocp.CheckpointManagerOptions(read_only=True, create=False),
    )
    load_inference_checkpoint(manager, model, step=int(step))  # partial restore: LoRA keys stay at init
    return model


def lora_keys(params):
    """Select decoder LoRA and trainable retrieval parameters."""
    return [
        k
        for k in params
        if (re.search(r"_(a|b)_proj$", k) and "retrieval_" not in k)
        or (
            re.search(r"^main_model\.layers\.\d+\.retrieval_", k)
            and jnp.issubdtype(params[k].dtype, jnp.floating)
        )
    ]


def joint_trainable_keys(params, selected, freeze):
    from train.rl.joint_encoder import encoder_keys

    keys = sorted(set(selected) | set(encoder_keys(params)))
    return [k for k in keys if not k.startswith("embed_model.")] if freeze else keys


def host(x):
    return np.asarray(jax.device_get(x))


def validate_rollout_support(tokens, lengths, support):
    """Reject invalid samples before grading, including rows that hit the cap."""
    # The sampler records -1 for every nonfinite or filtered logit. Padding
    # after EOS has no sampling constraint, but EOS itself is a sampled token.
    live = np.arange(tokens.shape[1])[None, :] < lengths[:, None]
    valid = (tokens >= 0) & np.any(support == tokens[..., None], axis=-1)
    invalid = live & ~valid
    if invalid.any():
        row, position = np.unravel_index(invalid.argmax(), invalid.shape)
        raise TrainingInvariantError(
            f"Sample outside finite rollout support at row {row}, token {position}. "
            "Check the JAX GPU runtime and XLA command-buffer settings."
        )


def make_replay_chunks(ro, rows, lengths, *, prompt_pad, max_new, group, chunk_size, pad_id, top_k):
    """Build host replay microbatches and release the full device rollout trace."""
    decode_indices = host(ro.pop("idxb"))
    prompt_indices = host(ro.pop("pre_idx"))
    nq, k = prompt_indices.shape[1], prompt_indices.shape[-1]
    chunks = []
    for start in range(0, len(rows), chunk_size):
        batch_rows = list(rows[start : start + chunk_size])
        real = len(batch_rows)
        batch_rows += [batch_rows[0]] * (chunk_size - real)
        nb = int(min(max_new, -(-int(lengths[batch_rows].max()) // 512) * 512))
        seq_len = prompt_pad + nb
        tokens = np.full((chunk_size, seq_len), pad_id, np.int32)
        mask = np.zeros((chunk_size, seq_len), np.bool_)
        indices = np.zeros((chunk_size, nq, seq_len, k), np.int32)
        support = None
        if ro["support"] is not None:
            support = np.full((chunk_size, seq_len - 1, top_k), -1, np.int32)
            support[:, :, 0] = 0  # Keep a finite softmax at inactive positions.
        for batch_row, row in enumerate(batch_rows):
            length = int(min(lengths[row], nb))
            tokens[batch_row, :prompt_pad] = ro["prompt"][row // group]
            tokens[batch_row, prompt_pad : prompt_pad + length] = ro["gen"][row, :length]
            mask[batch_row, :prompt_pad] = ro["pmask"][row // group]
            mask[batch_row, prompt_pad : prompt_pad + length] = True
            indices[batch_row, :, :prompt_pad] = prompt_indices[row // group]
            indices[batch_row, :, prompt_pad:] = decode_indices[row, :nb].transpose(1, 0, 2)
            if support is not None:
                support[batch_row, prompt_pad - 1 : prompt_pad - 1 + length] = ro["support"][row, :length]
        chunks.append((batch_rows, real, nb, seq_len, tokens, mask, indices, support))
    return chunks


def place_replay_chunk(mesh, tokens, mask, indices, support):
    return (
        put_global(tokens, mesh, P("data", None)),
        put_global(mask, mesh, P("data", None)),
        put_global(indices, mesh, P("data", None, None, None)),
        put_global(support, mesh, P("data", None, None)) if support is not None else None,
    )


class TRLObjective:
    """Run the TRL objective on CPU while the parent JAX process owns the GPUs."""

    def __init__(self, python=sys.executable):
        import subprocess

        self.p = subprocess.Popen(
            [python, str(Path(__file__).resolve().with_name("trl_objective.py"))],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "CUDA_VISIBLE_DEVICES": ""},
            bufsize=1,
        )
        self.tmp = tempfile.mkdtemp(prefix="trl_obj_")

    def call(self, cmd, **arrays):
        fin, fout = f"{self.tmp}/in.npz", f"{self.tmp}/out.npz"
        if arrays:
            np.savez(fin, **arrays)
        self.p.stdin.write(json.dumps({"cmd": cmd, "in": fin if arrays else None, "out": fout}) + "\n")
        self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if line.startswith("ok"):
                return np.load(fout)
            if line.startswith("err") or not line:
                raise RuntimeError(f"TRL sidecar failed on {cmd}: {line}")

    def init(self, config, G, total_steps):
        return json.loads(
            str(self.call("init", config=json.dumps(config), G=G, total_steps=total_steps)["resolved"])
        )

    def lr(self, step):
        return float(self.call("lr", step=step)["lr"])


def train(args):
    """Run one joint or frozen-encoder training trajectory."""
    from train.rl.checkpoints import (
        overlay_sources,
        save_lora,
        save_training_state,
        restore_training_state,
    )

    load_dotenv(".env")
    setup_gcs_credentials()
    if args.fast_lookup:
        from train.rl.rollout import install_decode_lookup

        install_decode_lookup(args.fast_lookup)
        print(
            f"decode lookup: two-stage exact top-k, segment {args.fast_lookup}",
            flush=True,
        )
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    Q, G, N, T = args.questions, args.group, args.max_new, args.prompt_pad
    S = T + N

    model = build_model(args)
    mesh = model_mesh(model)
    ndev = mesh.shape["data"]
    print(f"mesh {dict(mesh.shape)}, devices={ndev}", flush=True)
    tok = model.tokenizer
    from train.rl.joint_encoder import JointEncoder

    joint_initial = {k: v for k, v in model.weights.items() if k.startswith("embed_model.")}
    joint = JointEncoder(model.cfg["embed_model"], joint_initial, mesh, args.encoder_batch)

    hf = dataset_namespace()
    names = args.datasets.split(",")

    def corpus_for(name):
        docs = DocumentsDataset(
            tok,
            records=load_rl_split(name, "docs", namespace=hf, streaming=True),
            column="text",
            batch_size=64,
            chunk_size=256,
            max_chunks_per_doc=4,
        )
        return collect_corpus(docs)

    from retrieval_layer.attention.search import set_global_mesh

    host_banks = {}
    # The joint encoder refreshes compact K/V after updates.
    for n in names:
        corpus = corpus_for(n)
        joint.register(n, corpus.ids, corpus.masks)
        print(
            f"corpus[{n}]: {len(corpus.ids)} chunks, {int(corpus.masks.sum())} valid tokens",
            flush=True,
        )
    model.cfg["main_model"].update(retrieval_shard_axis="model", retrieval_lookup_chunk_size=8192)
    set_global_mesh(mesh)
    Mmax = max(int(joint.docs[n][1].sum()) for n in names)
    Mmax = ((Mmax + ndev - 1) // ndev) * ndev
    cur = {"name": None, "arrays": None}
    # Static controls keep their host caches so cycling corpora needs no re-encode.
    device_refresh = not args.freeze_encoder_control
    if not bool(finite_tree(joint.params)):
        raise TrainingInvariantError("Non-finite SFT encoder parameters")

    def bank_params(n):
        """Place dataset n's bank on the devices (freeing the previous one) and return the three bank params."""
        joint.last_refresh_s = 0.0
        stale = joint.bank_versions.get(n) != joint.version
        if not device_refresh and stale:
            refreshed = joint.refresh(n)
            padding = Mmax - len(refreshed["mask"])
            if padding:
                for field in ("k", "v", "mask"):
                    arr = refreshed[field]
                    refreshed[field] = np.concatenate([arr, np.zeros((padding, *arr.shape[1:]), arr.dtype)])
            host_banks[n] = refreshed
            cur["name"] = None
        if cur["name"] == n and not stale:
            return cur["arrays"]
        if cur["arrays"] is not None:
            for arr in cur["arrays"].values():
                try:
                    arr.delete()
                except Exception:
                    pass
            cur["arrays"] = None
        cur["name"] = None
        if device_refresh:
            b = joint.refresh_device(n, Mmax)
            cur["name"], cur["arrays"] = (
                n,
                {f"main_model.retrieval_{k}": b[k] for k in ("k", "v", "mask")},
            )
            return cur["arrays"]
        b = host_banks[n]
        placed = place_bank(
            b["k"],
            b["v"],
            b["mask"],
            mesh,
            shard_axis="model",
            replicate=True,
        )
        cur["name"], cur["arrays"] = (
            n,
            {
                "main_model.retrieval_k": placed.retrieval_k,
                "main_model.retrieval_v": placed.retrieval_v,
                "main_model.retrieval_mask": placed.retrieval_mask,
            },
        )
        return cur["arrays"]

    model.cfg["main_model"]["retrieval_k_prenormed"] = False
    assert model.cfg["main_model"].get("retrieval_lookup_chunk_size"), "Replay requires chunked lookup"
    params = dict(model.weights)
    global REPLAY_KEY
    retrieval_layer_index = next(
        int(m.group(1)) for k in params if (m := re.match(r"main_model\.layers\.(\d+)\.retrieval_q_proj$", k))
    )
    REPLAY_KEY = f"main_model.layers.{retrieval_layer_index}.retrieval_replay_idx"
    print(f"retrieval layer {retrieval_layer_index}; replay key {REPLAY_KEY}", flush=True)
    lk = lora_keys(params)
    lk = joint_trainable_keys(params, lk, args.freeze_encoder_control)
    start_step = 0
    if args.resume:
        with np.load(args.resume, allow_pickle=False) as z:
            sources = overlay_sources(z.files)
            if set(sources) != set(lk):
                raise TrainingInvariantError("Resume checkpoint trainable leaves do not match the arm")
            trainable = {}
            for k in lk:
                value = z[sources[k]]
                if value.shape != params[k].shape:
                    raise TrainingInvariantError(f"Resume checkpoint shape mismatch for {k}")
                trainable[k] = jax.device_put(jnp.asarray(value, jnp.float32), params[k].sharding)
            start_step = int(z["step"])
    else:
        trainable = {k: params[k].astype(jnp.float32) for k in lk}
    if not bool(finite_tree(trainable)):
        raise TrainingInvariantError("Non-finite initial or restored trainable parameters")
    n_tr = sum(int(np.prod(v.shape)) for v in trainable.values())
    print(f"final_norm_trainable={'main_model.norm' in trainable}", flush=True)
    print(
        f"trainable tensors={len(lk)} (non-LoRA: {[k for k in lk if '_proj' in k and '_a_' not in k and '_b_' not in k][:6]}) params={n_tr / 1e6:.1f}M",
        flush=True,
    )

    trl = TRLObjective(args.trl_python)
    trl_cfg = {
        "learning_rate": args.lr,
        "warmup_steps": args.warmup,
        "max_grad_norm": args.grad_clip,
    }
    rc = trl.init(trl_cfg, G, args.steps)  # TRL's resolved GRPOConfig values
    print("TRL GRPOConfig:", json.dumps(rc), flush=True)
    opt = optax.chain(
        optax.clip_by_global_norm(rc["max_grad_norm"]),
        optax.inject_hyperparams(optax.adamw)(
            learning_rate=rc["learning_rate"],
            b1=rc["adam_beta1"],
            b2=rc["adam_beta2"],
            eps=rc["adam_epsilon"],
            weight_decay=rc["weight_decay"],
        ),
    )
    opt_state = opt.init(trainable)
    opt_steps = start_step

    def set_lr(opt_state, lr):
        hp = {**opt_state[1].hyperparams, "learning_rate": jnp.asarray(lr, jnp.float32)}
        return (opt_state[0], opt_state[1]._replace(hyperparams=hp))

    @jax.jit
    def apply_update(trainable, opt_state, grads):
        updates, opt_state = opt.update(grads, opt_state, trainable)
        updates = {
            k: v * (args.encoder_lr / rc["learning_rate"] if k.startswith("embed_model.") else 1.0)
            for k, v in updates.items()
        }
        new_params = optax.apply_updates(trainable, updates)
        finite = finite_tree((new_params, opt_state))
        return new_params, opt_state, optax.global_norm(grads), finite

    @jax.jit
    def tree_add(a, b):
        return jax.tree_util.tree_map(jnp.add, a, b)

    eos_ids = tuple(
        sorted(
            {
                int(tok.eos_token_id),
                int(tok.convert_tokens_to_ids("<|im_end|>")),
                int(tok.convert_tokens_to_ids("<|endoftext|>")),
            }
        )
    )
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    forward, init_kv = model.forward, model.init_kv
    kw = dict(temperature=args.temperature, top_k=20, top_p=0.95)
    grad_fn, logp_fn = make_grad_fn(
        forward,
        args.temperature,
        joint_encoder=not args.freeze_encoder_control,
    )
    judge = OpenRouterLLMJudge(
        model=args.judge_model,
        pooled_fallback=args.judge_fallback,
        temperature=0.6,
        top_p=0.95,
        max_workers=32,
        timeout=10.0,
        max_retries=4,
    )

    excluded_questions = cohort_questions(args.heldout_cohort_dir) if args.heldout_cohort_dir else set()
    train_qa, held_qa = {}, {}
    for n in names:
        train_qa[n], held_qa[n] = load_qa(hf, n, tok)
        if excluded_questions:
            train_qa[n] = [
                r for r in train_qa[n] if normalized_question(r["question"]) not in excluded_questions
            ]
        print(
            f"[{n}] train questions={len(train_qa[n])} held-out={len(held_qa[n])}",
            flush=True,
        )
    order = question_order(train_qa, args.seed)
    cursor = question_cursor(names, start_step, Q)
    manifest = dict(arguments=vars(args), trl=rc, datasets={})
    for n in names:
        ids, masks = joint.docs[n]
        manifest["datasets"][n] = dict(
            chunks=len(ids),
            valid_tokens=int(masks.sum()),
            ids_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),
            masks_sha256=hashlib.sha256(masks.tobytes()).hexdigest(),
            train_qa_sha256=hashlib.sha256(json.dumps(train_qa[n], sort_keys=True).encode()).hexdigest(),
            held_qa_sha256=hashlib.sha256(json.dumps(held_qa[n], sort_keys=True).encode()).hexdigest(),
        )
    (out / "run_config.json").write_text(json.dumps(manifest, indent=2) + "\n")
    frozen = {k: v for k, v in params.items() if k not in trainable}

    def encode(prompts):
        pr = np.full((len(prompts), T), pad_id, np.int32)
        pm = np.zeros((len(prompts), T), np.bool_)
        for i, p in enumerate(prompts):
            ids = tok(p, add_special_tokens=False)["input_ids"]
            if len(ids) > T:
                raise ValueError(f"prompt {len(ids)} > prompt_pad {T}")
            pr[i, T - len(ids) :] = ids
            pm[i, T - len(ids) :] = True
        return pr, pm

    NQ, KK = None, None

    import copy
    from retrieval_layer.network.model import forward as native_forward

    rollout_cfg = copy.deepcopy(model.cfg)
    rollout_cfg["main_model"]["retrieval_k_prenormed"] = True
    rollout_forward = partial(native_forward, rollout_cfg)
    norm_key = f"main_model.layers.{retrieval_layer_index}.retrieval_k_norm"


    normalize_keys = jax.jit(
        partial(
            normalized_rollout_keys,

            eps=model.cfg["main_model"]["rms_norm_eps"],
        )
    )

    def rollout(items, params, key, step_limit=N):
        params = {
            **params,
            "main_model.retrieval_k": normalize_keys(params["main_model.retrieval_k"], params[norm_key]),
        }
        pr, pm = encode([it["prompt"] for it in items])
        k1, k2 = jax.random.split(key)
        prefill = prefill_many(
            rollout_forward,
            init_kv,
            params,
            put_global(pr, mesh, P("data", None)),
            put_global(pm, mesh, P("data", None)),
            k1,
            max_seq_len=S,
            G=G,
            record_support=True,
            **kw,
        )
        kv, token, lp0, pm_g, pre_idx, *support = prefill
        decoded = decode_rec(
            rollout_forward,
            params,
            jnp.int32(T),
            kv,
            token,
            pm_g,
            k2,
            jnp.int32(step_limit),
            max_new=N,
            eos_ids=eos_ids,
            nq=pre_idx.shape[1],
            retrieval_top_k=pre_idx.shape[-1],
            first_support=support[0] if support else None,
            **kw,
        )
        gen, lengths, done, idxb, steps, *support = decoded
        jax.block_until_ready((gen, lengths))
        sampled, counts, choices = host(gen), host(lengths), host(support[0])
        validate_rollout_support(sampled, counts, choices)
        return dict(
            prompt=pr,
            pmask=pm,
            gen=sampled,
            lengths=counts,
            done=host(done),
            idxb=idxb,
            pre_idx=pre_idx,
            steps=int(steps),
            support=choices,
        )

    def score(items, ro):
        n = len(items) * G
        texts = [tok.decode(ro["gen"][r, : ro["lengths"][r]], skip_special_tokens=True) for r in range(n)]
        empty = np.array([not split_thinking(text)[1].strip() for text in texts])
        rew, valid, stats = judge_rewards(
            judge,
            [items[r // G]["question"] for r in range(n)],
            [items[r // G]["answer"] for r in range(n)],
            texts,
            32,
            skip=empty,
        )
        return texts, rew, valid, stats

    # warm-up compile of the rollout (4 decode steps) so step-1 timing is clean
    key = jax.random.PRNGKey(args.seed)
    if args.resume:
        saved = restore_training_state(args.resume, opt_state)
        if saved["step"] != start_step or not 0 <= start_step < args.steps:
            raise TrainingInvariantError("Invalid resume step")
        opt_state, key, opt_steps = saved["opt_state"], saved["key"], saved["opt_steps"]
        if saved["cursor"] != cursor or not 0 <= opt_steps <= start_step or not bool(finite_tree(opt_state)):
            raise TrainingInvariantError("Invalid restored cursor or optimizer")
        cursor.update(saved["cursor"])
        if not args.freeze_encoder_control:
            joint.changed({**frozen, **trainable})
            joint.version = opt_steps
    frozen.update(bank_params(names[0]))
    tw = time.perf_counter()
    ro0 = rollout(train_qa[names[0]][:Q], dict(frozen, **trainable), key, step_limit=4)
    NQ, KK = ro0["pre_idx"].shape[1], ro0["pre_idx"].shape[-1]
    del ro0
    print(f"retrieval heads Nq={NQ} top-k={KK}", flush=True)
    print(f"rollout compile+warmup {time.perf_counter() - tw:.0f}s", flush=True)

    log = open(out / "metrics.jsonl", "a")
    samples_log = open(out / "rollouts.jsonl", "a")

    def evaluate(step, eval_key):
        nonlocal frozen
        em = dict(step=step)
        rs, ls, ts = [], [], []
        for n in names:
            frozen = {
                **{
                    k: v
                    for k, v in frozen.items()
                    if not k.startswith("main_model.retrieval_") or "layers" in k
                },
                **bank_params(n),
            }
            ev_items = held_qa[n][:Q]
            eval_key, sub = jax.random.split(eval_key)
            ro_e = rollout(ev_items, dict(frozen, **trainable), sub)
            _, rew_e, valid_e, _ = score(ev_items, ro_e)
            r_ = float(rew_e[valid_e].mean()) if valid_e.any() else None
            em[f"heldout_reward_{n}"] = r_
            rs.append(r_)
            ls.append(float(ro_e["lengths"].mean()))
            ts.append(float((~ro_e["done"]).mean()))
            del ro_e
        ok = [r for r in rs if r is not None]
        em.update(
            heldout_reward=float(np.mean(ok)) if ok else None,
            heldout_mean_len=float(np.mean(ls)),
            heldout_trunc=float(np.mean(ts)),
        )
        (out / f"eval_step{step}.json").write_text(json.dumps(em, indent=2) + "\n")
        print("EVAL", json.dumps(em), flush=True)
        return eval_key

    end_step = args.steps
    if args.eval_every and start_step == 0:
        evaluate(0, jax.random.fold_in(key, 0))
    for step in range(start_step + 1, end_step + 1):
        t_step = time.perf_counter()
        ds, items = draw_questions(step, train_qa, order, cursor, Q)
        draw_digest = question_digest(ds, items)
        frozen = {
            **{k: v for k, v in frozen.items() if not k.startswith("main_model.retrieval_") or "layers" in k},
            **bank_params(ds),
        }
        key, sub = jax.random.split(key)
        cur_params = dict(frozen, **trainable)

        t_r = time.perf_counter()
        ro = rollout(items, cur_params, sub)
        t_roll = time.perf_counter() - t_r
        t_j = time.perf_counter()
        texts, rew, valid, judge_stats = score(items, ro)
        if len(texts) != Q * G:
            raise TrainingInvariantError(f"Step {step}: expected {Q * G} rollout rows")
        t_judge = time.perf_counter() - t_j

        lens, done = ro["lengths"], ro["done"]
        # Preserve EOS as a sampled action. It is not part of visible answer length.
        text_lens = lens - done.astype(lens.dtype)
        rew_raw = rew.copy()
        ol_pen = soft_overlong_penalty(text_lens, N, args.overlong_cache, weight=args.overlong_weight)
        rew = rew_raw + ol_pen
        truncated = ~done
        # TRL advantages (scale_rewards from GRPOConfig): NaN reward (failed judge) = unscorable -> 0. With
        # mask_truncated_completions (DAPO overlong filtering) truncated rows keep their reward in the group statistics
        # but leave the loss and the normaliser.
        rew_t = np.where(valid, rew, np.nan).astype(np.float32)
        adv_out = trl.call("adv", rewards=rew_t, G=G)
        adv, adv_stats = adv_out["adv"], json.loads(str(adv_out["stats"]))
        in_loss = (~truncated) if rc["mask_truncated_completions"] else np.ones_like(truncated)
        in_loss &= valid
        include_entropy = bool(
            rc.get("entropy_coef")
            or rc.get("use_adaptive_entropy")
            or rc.get("top_entropy_quantile", 1.0) < 1.0
        )
        train_rows = np.flatnonzero(in_loss if include_entropy else in_loss & (adv != 0))
        replay_rows = train_rows
        num_items = int(lens[in_loss].sum())
        n_tok = int(lens[train_rows].sum())
        rew_g = rew.reshape(Q, G)
        term_lens = lens[~truncated]
        metrics = dict(
            step=step,
            dataset=ds,
            reward=float(rew[valid].mean()) if valid.any() else float("nan"),
            reward_raw=float(rew_raw[valid].mean()) if valid.any() else float("nan"),
            overlong_pen_mean=float(ol_pen.mean()),
            overlong_pen_frac=float((ol_pen < 0).mean()),
            overlong_weight=args.overlong_weight,
            reward_mode="overlong",
            **length_only_groups(rew_raw, rew_raw + ol_pen, valid, G),
            zero_var_groups=float(np.mean(rew_raw.reshape(Q, G).std(1) < 1e-6)),
            reward_std=float(rew[valid].std(ddof=1)) if valid.sum() > 1 else float("nan"),
            reward_min=float(rew[valid].min()) if valid.any() else float("nan"),
            reward_max=float(rew[valid].max()) if valid.any() else float("nan"),
            reward_by_q=[float(x) for x in rew_g.mean(1)],
            valid_frac=float(valid.mean()),
            frac_reward_zero_std=adv_stats["frac_reward_zero_std"],
            **{
                "rewards/judge_reward/mean": float(rew[valid].mean()) if valid.any() else float("nan"),
                "rewards/judge_reward/std": float(rew[valid].std(ddof=1))
                if valid.sum() > 1
                else float("nan"),
                "completions/mean_length": float(lens.mean()),
                "completions/min_length": int(lens.min()),
                "completions/max_length": int(lens.max()),
                "completions/clipped_ratio": float(truncated.mean()),
                "completions/mean_terminated_length": float(term_lens.mean()) if len(term_lens) else 0.0,
            },
            len_median=float(np.median(lens)),
            len_p90=float(np.percentile(lens, 90)),
            decode_steps=ro["steps"],
            groups_with_signal=int((np.abs(adv.reshape(Q, G)).sum(1) > 0).sum()),
            adv_abs_mean=float(np.abs(adv).mean()),
            adv_max=float(adv.max()),
            adv_min=float(adv.min()),
            train_rows=int(len(train_rows)),
            train_tokens=n_tok,
            num_items=num_items,
            t_rollout=t_roll,
            t_judge=t_judge,
        )
        # backwards-compatible names used by earlier runs / the wandb mirror
        metrics.update(
            reward_mean=metrics["reward"],
            trunc_frac=float(truncated.mean()),
            mean_len=float(lens.mean()),
            max_len=int(lens.max()),
        )
        lr_now = trl.lr(opt_steps)
        opt_state = set_lr(opt_state, lr_now)
        metrics["learning_rate"] = lr_now
        metrics.update(
            judge_stats,
            rollout_rows=len(texts),
            question_sha256=draw_digest,
            think_closure_rate=float(np.mean(["</think>" in text.lower() for text in texts])),
            mean_visible_tokens=float(text_lens.mean()),
        )
        require_finite(lr=lr_now, advantages=adv)
        t_u = time.perf_counter()
        if len(replay_rows):
            order_rows = replay_rows[np.argsort(-lens[replay_rows])]
            chunks = make_replay_chunks(
                ro,
                order_rows,
                lens,
                prompt_pad=T,
                max_new=N,
                group=G,
                chunk_size=ndev,
                pad_id=pad_id,
                top_k=kw["top_k"],
            )
            # Preserve TRL's length-ordered inputs, independent of PG replay padding.
            train_rows = train_rows[np.argsort(-lens[train_rows])]
            trl_rows = set(train_rows.tolist())
            pos = {int(r): i for i, r in enumerate(train_rows)}
            Tm = int(lens[train_rows].max()) if len(train_rows) else 0
            lp_all = np.zeros((len(train_rows), Tm), np.float32)
            ent_all = np.zeros_like(lp_all)
            for rows, real, nb, Sb, tk, pm_, ix, support in chunks:
                if not trl_rows.intersection(rows[:real]):
                    continue
                lp, ent = map(
                    host,
                    logp_fn(
                        trainable,
                        frozen,
                        *place_replay_chunk(mesh, tk, pm_, ix, support),
                    ),
                )
                for b_, r in enumerate(rows[:real]):
                    if r in trl_rows:
                        L = int(lens[r])
                        lp_all[pos[r], :L] = lp[b_, T - 1 : T - 1 + L]
                        ent_all[pos[r], :L] = ent[b_, T - 1 : T - 1 + L]
            trl_loss = 0.0
            if len(train_rows):
                mask_all = (np.arange(Tm)[None, :] < lens[train_rows][:, None]).astype(np.float32)
                active = mask_all.astype(bool)
                if not np.isfinite(lp_all[active]).all():
                    raise RuntimeError(
                        "Sampled tokens fall outside replay policy support; check rollout/replay parity"
                    )
                out_t = trl.call(
                    "grad",
                    logps=lp_all,
                    mask=mask_all,
                    adv=adv[train_rows].astype(np.float32),
                    entropies=ent_all,
                    num_items=float(num_items),
                )
                g_all, ge_all = out_t["grad"], out_t["grad_ent"]
                trl_loss = float(out_t["loss"])
                require_finite(
                    loss=trl_loss,
                    policy_cotangent=g_all,
                    entropy_cotangent=ge_all,
                    entropy=ent_all[active],
                )
                metrics.update({k: v for k, v in json.loads(str(out_t["metrics"])).items() if k != "entropy"})
                metrics.update(
                    trl_loss=trl_loss,
                    entropy_coef=float(out_t["entropy_coef"]),
                    entropy=float((ent_all * mask_all).sum() / max(mask_all.sum(), 1)),
                )

            # Accumulate the two cotangents before measuring either gradient.
            grads = bank_grads = None
            joint_update = not args.freeze_encoder_control
            if joint_update:
                from train.rl.joint_encoder import add_grads
            for rows, real, nb, Sb, tk, pm_, ix, support in chunks:
                gl = np.zeros((ndev, Sb), np.float32)
                ge = np.zeros_like(gl)
                for b_, r in enumerate(rows[:real]):
                    if r in trl_rows:
                        L = int(lens[r])
                        gl[b_, T : T + L] = g_all[pos[r], :L]
                        ge[b_, T : T + L] = ge_all[pos[r], :L]
                tk_d, pm_d, ix_d, support_d = place_replay_chunk(mesh, tk, pm_, ix, support)
                replay_loss, g = grad_fn(
                    trainable,
                    frozen,
                    tk_d,
                    pm_d,
                    ix_d,
                    put_global(gl, mesh, P("data", None)),
                    put_global(ge, mesh, P("data", None)),
                    support_d,
                )
                require_finite(replay_loss=replay_loss)
                if joint_update:
                    g, bg = g
                    bank_grads = bg if bank_grads is None else add_grads(bank_grads, bg)
                    del bg
                grads = g if grads is None else tree_add(grads, g)
                # Bound device staging to one backward microbatch even with async dispatch.
                jax.block_until_ready((grads, bank_grads))
                del tk_d, pm_d, ix_d, support_d, g
            if joint_update:
                eg = joint.gradients(ds, bank_grads)
                t_encoder_vjp = joint.last_vjp_s
                grads = {k: grads[k] + eg.get(k, 0) for k in grads}
                del bank_grads
                metrics["encoder_grad_norm"] = float(optax.global_norm(eg))
                metrics["encoder_lora_grad_norm"] = float(
                    optax.global_norm({k: v for k, v in eg.items() if k.endswith(("_a_proj", "_b_proj"))})
                )
                metrics["t_encoder_vjp"] = t_encoder_vjp
            metrics.update(
                vjp_grad_norm=float(optax.global_norm(grads)),
            )
            require_finite(**{k: v for k, v in metrics.items() if k.endswith("grad_norm")})
            trainable, opt_state, gnorm, finite_update = apply_update(trainable, opt_state, grads)
            require_finite(global_grad_norm=gnorm)
            if not bool(finite_update):
                raise TrainingInvariantError(f"Step {step}: non-finite updated parameters or optimizer")
            if not args.freeze_encoder_control:
                joint.changed({**frozen, **trainable})
            opt_steps += 1
            metrics.update(loss=trl_loss, grad_norm=float(gnorm))
        metrics["optimizer_steps"] = opt_steps
        metrics["encoder_bank_versions"] = dict(joint.bank_versions)
        metrics["t_update"] = time.perf_counter() - t_u
        metrics["t_step"] = time.perf_counter() - t_step
        metrics["t_bank_refresh"] = joint.last_refresh_s
        metrics["encoder_version"] = joint.version
        try:
            metrics["peak_gib"] = (
                max((d.memory_stats() or {}).get("peak_bytes_in_use", 0) for d in jax.local_devices()) / 2**30
            )
        except Exception:
            pass
        del ro
        print(
            json.dumps(
                {
                    k: (round(v, 3) if isinstance(v, float) else v)
                    for k, v in metrics.items()
                    if k != "reward_by_q"
                }
            ),
            flush=True,
        )
        for r in range(0, Q * G, G):  # one logged sample per question
            samples_log.write(
                json.dumps(
                    {
                        "step": step,
                        "question": items[r // G]["question"],
                        "answer": items[r // G]["answer"],
                        "reward": float(rew[r]),
                        "len": int(lens[r]),
                        "text": texts[r][-1500:],
                    }
                )
                + "\n"
            )
        samples_log.flush()

        log.write(json.dumps(metrics) + "\n")
        log.flush()
        if args.eval_every and (step % args.eval_every == 0 or (step == end_step)):
            key = evaluate(step, key)

        if step % args.save_every == 0 or (step == end_step):
            p = out / "ckpt" / f"lora_step{step}.npz"
            save_lora(p, trainable, step)
            save_training_state(p, opt_state, key, opt_steps, cursor, step)
