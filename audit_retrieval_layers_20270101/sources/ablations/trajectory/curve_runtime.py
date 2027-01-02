"""Local checkpoint and corpus adapter for the native formal evaluator."""

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

SFT = "sft_100k"
ALL_LINEAR = "all_linear_lora_joint"
CORPORA = {
    "musique": (
        12105,
        "b1dacbe7c2afafef8c7c86959be8f46b21f87e6974cff6acb074bb40d456982e",
        "a8596a4ab2b00ec8857253ed731b92fb64b9d48c7a8af714b7db25291b657d96",
    ),
    "hotpotqa": (
        12715,
        "eff88ea792fec473cdbbbb67157e31882eeaf0bd7869b2b3b36cf6bed12d281d",
        "a12ad121cd49391c195df4985a7eadc517c7db9b84250685b8e3101fe1b1ba80",
    ),
    "2wikimultihopqa": (
        7222,
        "bd1d784c817438d6253f50b6fe96add0d1a64e1b3ac5b071e7caa7ecfb211461",
        "948cb3aede87eb0889634e7e6ca2db7968691172a80d446db3ed4831c1572a56",
    ),
}
# The Hub copy replaces machine-specific paths in the cohort metadata.
# Its questions, supporting IDs and ordered bank are unchanged.
HUB_COHORT_SHA256 = {
    "musique": "d6795b8a5537aa0308ac744de4d81d86293c9c27df9ea68cdbce39f95625b155",
    "hotpotqa": "3a1fb6a277a808d8ccb8fd536e8d87f51a49e75588aefa0b7addd5ef93558b58",
    "2wikimultihopqa": "e5840339cddc7fa15c9bfb186cc89f8dda37e3f66bb8227f7a41f38858277e62",
}
BANK_KEYS = ("main_model.retrieval_k", "main_model.retrieval_v", "main_model.retrieval_mask")
SAMPLING = dict(temperature=0.6, top_k=20, top_p=0.95)
DECODE_PROTOCOL = "legacy-counter-fixed-v2"
MAX_NEW = 4096


def read_inputs(root, dataset, *, prepared=False):
    count, corpus_sha, cohort_sha = CORPORA[dataset]
    if prepared:
        record = json.loads((root / "manifest.json").read_text())["datasets"][dataset]
        count, corpus_sha = record["bank"]["docs"], record["bank"]["sha256"]
        cohort_sha = record["cohort_sha256"]
    name = f"{dataset}_heldout256"
    cohort_bytes = (root / "cohorts" / f"{name}.json").read_bytes()
    doc_bytes = (root / "corpora" / f"{name}_docs.jsonl").read_bytes()
    actual_sha = hashlib.sha256(cohort_bytes).hexdigest()
    if not prepared and actual_sha == HUB_COHORT_SHA256[dataset]:
        cohort_sha = actual_sha
    if actual_sha != cohort_sha or hashlib.sha256(doc_bytes).hexdigest() != corpus_sha:
        raise ValueError(f"{name}: cohort or corpus hash mismatch")
    cohort = json.loads(cohort_bytes)
    docs = [json.loads(line) for line in doc_bytes.splitlines()]
    if (
        len(cohort["queries"]) != 256
        or len(docs) != count
        or any(doc["id"] != i for i, doc in enumerate(docs))
        or any(not q["gold_ids"] or any(not 0 <= i < count for i in q["gold_ids"]) for q in cohort["queries"])
    ):
        raise ValueError(f"{name}: invalid question or document indices")
    if prepared:
        signature = hashlib.sha256(
            json.dumps([[r["question"], r["answer"]] for r in cohort["queries"]]).encode()
        ).hexdigest()
        if (
            cohort["dataset"] != dataset
            or cohort["bank"] != record["bank"]
            or cohort["queries_sha256"] != signature
            or record["queries_sha256"] != signature
        ):
            raise ValueError("Manifest does not describe the selected dataset")
    cohort["_identity"] = dict(
        cohort_file_sha256=cohort_sha,
        corpus_sha256=corpus_sha,
        input_source="prepared" if prepared else "pinned",
    )
    return cohort, [doc["text"] for doc in docs]


def completion_tokens(generated, reported_length, terminated, eos_ids):
    immediate_eos = terminated and int(generated[0]) in eos_ids
    count = reported_length + int(not immediate_eos)
    if not 1 <= count <= len(generated) or (int(generated[count - 1]) in eos_ids) != terminated:
        raise ValueError("Generation disagrees with the v2 legacy counter")
    return generated[: count - int(terminated)], count


def seed_for(index):
    return 1000003 + index * 101


def prompt_text(tokenizer, question):
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": question}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=True,
    )


def padded_width(length):
    return ((length + 31) // 32) * 32


def left_pad(np, ids, width, pad_id):
    if not 0 < len(ids) <= width:
        raise ValueError("Invalid prompt length")
    tokens = np.full((1, width), pad_id, np.int32)
    mask = np.zeros((1, width), bool)
    tokens[0, -len(ids) :] = ids
    mask[0, -len(ids) :] = True
    return tokens, mask


def slot_document_ids(np, mask, chunk_docs):
    if mask.ndim != 2 or chunk_docs.shape != (mask.shape[0],):
        raise ValueError("Expected one document ID per chunk")
    return np.repeat(chunk_docs, mask.sum(axis=1))


def with_bank(decoder, bank):
    if set(bank) != set(BANK_KEYS):
        raise ValueError("Bank may replace only the decoder's K/V/mask")
    k, v, mask = (bank[key] for key in BANK_KEYS)
    if k.ndim != 2 or v.ndim != 2 or k.shape[0] != v.shape[0] or mask.shape != (k.shape[0],):
        raise ValueError("Expected K[M,Dk], V[M,Dv], mask[M]")
    return {**decoder, **bank}


def load_runtime(sft):
    if str(sft).startswith("gs://"):
        checkpoint = str(sft)
    else:
        sft = Path(sft).resolve()
        if not sft.is_dir() or sft.name != "100000":
            raise ValueError("Provide a local SFT 100000 step directory")
        checkpoint = str(sft)
    os.environ.update(
        JAX_PLATFORMS="cuda",
        JAX_FORCE_SINGLE_HOST="1",
        SINGLE_DEVICE="1",
        HF_HUB_OFFLINE=os.environ.get("HF_HUB_OFFLINE", "1"),
        RELAY_SOFTMAX_TEMP="1.0",
        RELAY_SKIP_SCORES_AUX="1",
        RELAY_APPROX_TOPK="0",
        RELAY_TOP_K="64",
        RELAY_ATTENTION_MODE="sparse",
    )
    os.environ.setdefault("XLA_PYTHON_CLIENT_MEM_FRACTION", "0.95")
    for key in ("RELAY_ABLATE_LAYER", "RELAY_WRITE_SCALE"):
        os.environ.pop(key, None)

    import jax
    import jax.numpy as jnp
    import numpy as np
    from jax.sharding import PartitionSpec as P

    from ablations.trajectory.decode import decode_until_eos, prefill_and_start
    from data.corpus.chunks import chunk_docs
    from retrieval_layer.attention.bank import model_mesh, place_bank, put_global
    from retrieval_layer.network.qwen3 import rms_norm
    from train.rl import train as dapo
    from train.rl.rollout import install_decode_lookup
    from train.rl.joint_encoder import JointEncoder, encoder_keys

    if jax.default_backend() != "gpu":
        raise RuntimeError("A CUDA JAX backend is required")
    install_decode_lookup(1024)
    model = dapo.build_model(
        SimpleNamespace(
            sft_ckpt=checkpoint,
            lora_rank=64,
            lora_alpha=32,
            encoder_lora_rank=64,
            encoder_lora_alpha=32,
        )
    )
    cfg = model.cfg["main_model"]
    cfg.update(
        retrieval_top_k=64,
        retrieval_lookup_chunk_size=8192,
        retrieval_shard_axis="model",
        retrieval_k_prenormed=True,
        retrieval_approx_topk=False,
    )
    (layer,) = cfg["retrieval_layers"]
    if (
        cfg.get("mask_type") != "causal"
        or cfg.get("span_window")
        or cfg.get("two_pass_topk")
        or cfg.get("retrieval_use_product_keys")
        or cfg.get("retrieval_batched_isolation")
        or "value_model" in model.cfg
    ):
        raise ValueError("Expected the formal evaluator's single sparse retrieval layer")
    tok = model.tokenizer
    eos = tuple(
        sorted(
            {
                tok.eos_token_id,
                tok.convert_tokens_to_ids("<|im_end|>"),
                tok.convert_tokens_to_ids("<|endoftext|>"),
            }
            - {None}
        )
    )
    return SimpleNamespace(
        jax=jax,
        jnp=jnp,
        np=np,
        P=P,
        dapo=dapo,
        model=model,
        mesh=model_mesh(model),
        tok=tok,
        eos=eos,
        pad_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
        layer=layer,
        key_norm=f"main_model.layers.{layer}.retrieval_k_norm",
        rms_norm=rms_norm,
        JointEncoder=JointEncoder,
        encoder_keys=encoder_keys,
        chunk_docs=chunk_docs,
        place_bank=place_bank,
        put_global=put_global,
        prefill=prefill_and_start,
        decode=decode_until_eos,
    )


def load_arm(rt, arm, checkpoint, *, step=90, frozen=False):
    params = dict(rt.model.weights)
    if arm == SFT:
        return params, None
    with checkpoint.open("rb") as handle:
        sha = hashlib.file_digest(handle, "sha256").hexdigest()
        handle.seek(0)
        with rt.np.load(handle, allow_pickle=False) as archive:
            from train.rl.checkpoints import overlay_sources

            sources = overlay_sources(archive.files)
            keys = set(sources)
            encoder = set(rt.encoder_keys(params))
            attention_adapters = {
                name
                for name in params
                if name.rsplit(".", 1)[-1] in {f"{proj}_{side}_proj" for proj in "qkvo" for side in "ab"}
            }
            if arm != ALL_LINEAR:
                raise ValueError(arm)
            if arm == ALL_LINEAR:
                required = set(rt.dapo.lora_keys(params))
                if frozen:
                    required = {name for name in required if not name.startswith("embed_model.")}
                if not attention_adapters or not required <= keys:
                    raise ValueError(f"{arm}: missing all-linear adapters")
            if (
                int(archive["step"]) != step
                or (arm.endswith("_joint") and not frozen and not encoder <= keys)
                or (frozen and any(name.startswith("embed_model.") for name in keys))
            ):
                raise ValueError(f"{arm}: checkpoint step or encoder leaves do not match the requested arm")
            for name in sorted(keys):
                value = archive[sources[name]]
                if name in BANK_KEYS or name.endswith((".retrieval_replay_idx", ".retrieval_ret_rng")):
                    raise ValueError(f"{arm}: unexpected runtime leaf {name}")
                old = params[name]
                if old.shape != value.shape:
                    raise ValueError(f"{arm}: invalid shape for {name}")
                dtype = rt.jnp.float32 if name.endswith(("_a_proj", "_b_proj")) else old.dtype
                sharding = old.sharding
                params[name] = rt.jax.device_put(rt.jnp.asarray(value, dtype), sharding)
    return params, sha


def tokenize_docs(rt, docs):
    ids, masks, chunk_docs, _ = rt.chunk_docs(rt.tok, docs, 256, max_chunks=4)
    mapping = slot_document_ids(rt.np, masks, chunk_docs)
    if len(rt.np.unique(mapping)) != len(docs) or len(mapping) < 64:
        raise ValueError("Incomplete document-to-slot coverage")
    return ids, masks, mapping


def encode_bank(rt, params, dataset, ids, masks):
    encoder = rt.JointEncoder(rt.model.cfg["embed_model"], params, rt.mesh, 64)
    encoder.register(dataset, ids, masks)
    bank = encoder.refresh(dataset)
    if len(bank["k"]) != int(masks.sum()) or not bank["mask"].all():
        raise ValueError("Encoder bank does not match flattened valid-token layout")
    return bank


def place_for_decoder(rt, decoder, raw_bank):
    # Keep normalization with the receiver. The official reader folds this same
    # norm into K before placement. Normalize into a fresh array for each cell.
    raw = raw_bank["k"]
    keys = rt.np.empty_like(raw)
    cfg = rt.model.cfg["main_model"]
    gain = decoder[rt.key_norm]
    multiplier = cfg.get("retrieval_qk_gain_mult")
    if multiplier:
        gain = gain * float(multiplier)
    for start in range(0, len(raw), 32768):
        part = raw[start : start + 32768]
        keys[start : start + len(part)] = rt.np.asarray(
            rt.rms_norm(rt.jnp.asarray(part), gain, cfg["rms_norm_eps"])
        )
    placed = rt.place_bank(
        keys,
        raw_bank["v"],
        raw_bank["mask"],
        rt.mesh,
        shard_axis="model",
        replicate=True,
    )
    return with_bank(
        decoder,
        dict(zip(BANK_KEYS, (placed.retrieval_k, placed.retrieval_v, placed.retrieval_mask), strict=True)),
    )


def generate(rt, params, ids, width, seed):
    prompt, mask = left_pad(rt.np, ids, width, rt.pad_id)
    k1, k2 = rt.jax.random.split(rt.jax.random.PRNGKey(seed))
    spec = rt.P("data", None)
    kv, token, logp, mask = rt.prefill(
        rt.model.forward,
        rt.model.init_kv,
        params,
        rt.put_global(prompt, rt.mesh, spec),
        rt.put_global(mask, rt.mesh, spec),
        k1,
        max_seq_len=width + MAX_NEW,
        G=1,
        **SAMPLING,
    )
    generated, _, length, _, done = rt.decode(
        rt.model.forward,
        params,
        rt.jnp.int32(width),
        kv,
        token,
        logp,
        mask,
        k2,
        rt.jnp.int32(MAX_NEW - 1),
        max_new=MAX_NEW,
        eos_ids=rt.eos,
        **SAMPLING,
    )
    terminated = bool(done[0])
    ids, count = completion_tokens(rt.np.asarray(generated)[0], int(length[0]), terminated, rt.eos)
    text = rt.tok.decode(ids, skip_special_tokens=False)
    if not text.lstrip().startswith("<think>"):
        text = "<think>\n" + text
    return dict(
        completion=text,
        completion_token_ids=ids.tolist(),
        tokens=count,
        terminated=terminated,
    )


def provenance(dataset, cohort, slot_docs):
    return dict(
        dataset=cohort["dataset"],
        cohort_sha256=cohort["queries_sha256"],
        **cohort["_identity"],
        retrieval_softmax_temp=1.0,
        slot_document_ids_sha256=hashlib.sha256(slot_docs.astype("<i4", copy=False).tobytes()).hexdigest(),
        retrieval_top_k=64,
    )
