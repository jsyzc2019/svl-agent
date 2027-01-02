"""Export a trained ReLay-LM checkpoint for the ReLay vLLM plugin and PyTorch bank encoder.

Writes under --out:
  model/            HF dir for vLLM's ReLayForCausalLM: main weights with the RL LoRA merged
                    (W + alpha/rank * B @ A), layer-N retrieval tensors, config.json. A 2-slot dummy bank is
                    written (retrieval_k/retrieval_v are ignored by the vLLM loader; banks are handed over at runtime).
  encoder.safetensors  trained embed tower in HF Qwen3Model names (embed_tokens.weight, layers.N...., norm.weight)
                    + retrieval_k_proj / retrieval_v_proj [d_embed, dim] + retrieval_k_norm.
  meta.json         checkpoint, encoder architecture and adapter merge metadata.
With --reference-docs N additionally writes parity artifacts under --out/reference/: a small bank built by the
JAX embed tower (raw keys/values + pre-normalised keys), and greedy JAX generations over that bank for prompt
token ids given via --reference-prompts (json list of token-id lists; default: built-in smoke prompts).

"""

import argparse, hashlib, json, os, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
os.environ.setdefault("JAX_FORCE_SINGLE_HOST", "1")

from utils.artifacts.hub import SFT100K, load_rl_split, resolve_sft

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", default=SFT100K, help=f"Orbax step directory (default {SFT100K})")
ap.add_argument("--out", required=True)
ap.add_argument(
    "--reference-docs",
    type=int,
    default=0,
    help="N docs from relay-lm-rl (hotpotqa-docs) for parity artifacts",
)
ap.add_argument(
    "--reference-prompts",
    help="json file: list of prompt token-id lists (default: HotpotQA questions)",
)
ap.add_argument("--reference-new-tokens", type=int, default=48)
ap.add_argument("--chunk", type=int, default=256)
ap.add_argument("--probe", action="store_true")
ap.add_argument("--lora-npz", help="RL ckpt/lora_step<N>.npz from train/rl/train.py")
ap.add_argument("--expected-rl-step", type=int, help="Require this RL step in the overlay metadata")
ap.add_argument("--lora-rank", type=int, default=64)
ap.add_argument("--lora-alpha", type=float, default=32.0)
ap.add_argument("--lora-all-linear", action="store_true", help="Include Q/K/V/O as well as MLP LoRA")
ap.add_argument("--encoder-lora-rank", type=int, default=0)
ap.add_argument("--encoder-lora-alpha", type=float, default=32.0)
args = ap.parse_args()

from dotenv import load_dotenv

load_dotenv(REPO / ".env")
args.ckpt = resolve_sft(args.ckpt)

import jax, jax.numpy as jnp, numpy as np, ml_dtypes
from omegaconf import OmegaConf
from utils.runtime.distributed import init_jax_distributed
from utils.artifacts.checkpoint import setup_gcs_credentials, load_inference_checkpoint, resolve_train_cfg
import orbax.checkpoint as ocp
from retrieval_layer.network.model import get_model
from retrieval_layer.network.model import embed_forward
from retrieval_layer.attention.search import set_global_mesh
from retrieval_layer.network.weights import split_weights
from retrieval_layer.attention.bank import embed_documents_tokenized
from inference.convert.vllm_weights import export_vllm_model, _hf_weight_name
from safetensors.numpy import save_file

init_jax_distributed()
setup_gcs_credentials()
print("devices:", jax.devices(), flush=True)

train_cfg, _, step = resolve_train_cfg(OmegaConf.create({"checkpoint_dir": args.ckpt}))
model_ckpt_dir = args.ckpt.rstrip("/").rsplit("/", 1)[0]
if not args.ckpt.startswith("gs://"):
    model_ckpt_dir = str(Path(model_ckpt_dir).resolve())
model_cfg = OmegaConf.create(OmegaConf.to_container(train_cfg.model, resolve=True))
projections = ["gate_proj", "up_proj", "down_proj"]
if args.lora_all_linear:
    projections.extend(("q_proj", "k_proj", "v_proj", "o_proj"))
    projections = [rf"\.{projection}$" for projection in projections]
if not args.lora_npz and (args.expected_rl_step or args.encoder_lora_rank or args.lora_all_linear):
    ap.error("RL options require --lora-npz")
if args.lora_npz:
    model_cfg.main_model.lora = {
        "enabled": True,
        "rank": args.lora_rank,
        "alpha": args.lora_alpha,
        "params": projections,
    }
    if args.encoder_lora_rank:
        model_cfg.embed_model.lora = {
            "enabled": True,
            "rank": args.encoder_lora_rank,
            "alpha": args.encoder_lora_alpha,
            "params": projections,
        }
train_cfg.model = model_cfg
model = get_model(model_cfg, 1)
mgr = ocp.CheckpointManager(
    model_ckpt_dir,
    ocp.PyTreeCheckpointer(),
    options=ocp.CheckpointManagerOptions(read_only=True, create=False),
)
t0 = time.time()
load_inference_checkpoint(mgr, model, step=step)
print(f"checkpoint step {step} restored in {time.time() - t0:.0f}s", flush=True)
cfg = model.cfg
rl_step = None
if args.lora_npz:
    from train.rl.checkpoints import overlay_sources

    with np.load(args.lora_npz, allow_pickle=False) as z:
        sources = overlay_sources(z.files)
        rl_step = int(z["step"])
        if args.expected_rl_step is not None and rl_step != args.expected_rl_step:
            raise ValueError(f"Expected RL step {args.expected_rl_step}, got {rl_step}")
        if args.lora_all_linear:
            missing = {k for k in model.weights if k.endswith(("_a_proj", "_b_proj"))} - sources.keys()
            if missing:
                raise ValueError(f"All-linear overlay is missing adapter tensors: {sorted(missing)}")
        for k, source in sources.items():
            value = z[source]
            old = model.weights[k]
            assert tuple(old.shape) == tuple(value.shape), (k, old.shape, value.shape)
            model.weights[k] = jax.device_put(
                jnp.asarray(value, jnp.float32 if "_a_proj" in k or "_b_proj" in k else old.dtype),
                old.sharding,
            )
    print(f"overlaid {len(sources)} RL tensors from {args.lora_npz} (RL step {rl_step})", flush=True)
print(
    "embed cfg:",
    {k: v for k, v in cfg["embed_model"].items() if k.startswith(("mask", "lora"))},
    flush=True,
)
embed_keys = sorted(k for k in model.weights if not k.startswith("main_model."))
print(
    "non-main weights:",
    [(k, tuple(model.weights[k].shape)) for k in embed_keys if "layers." not in k],
    flush=True,
)
if args.probe:
    os._exit(0)

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
tokenizer = model.tokenizer

# ---- merge decoder and encoder LoRA
lcfg = cfg["main_model"].get("lora") or train_cfg.model.main_model.get("lora")
lora_on = bool(lcfg and lcfg.get("enabled", False))
alpha = float(lcfg["alpha"]) if lora_on else 0.0
from inference.convert.merge_lora import merge_namespace

expected = len(lcfg.get("params", [])) * int(cfg["main_model"]["num_hidden_layers"]) if lora_on else 0
n_merged = merge_namespace(model.weights, "main_model", alpha, expected)
encoder_merged = merge_namespace(
    model.weights,
    "embed_model",
    args.encoder_lora_alpha,
    len(projections) * int(cfg["embed_model"]["num_hidden_layers"]) if args.encoder_lora_rank else 0,
)
print(f"merged {n_merged} LoRA adapters (alpha={alpha})", flush=True)

# ---- vLLM model dir (dummy 2-slot bank)
dummy = np.zeros((2, int(cfg["main_model"]["retrieval_k_dim"])), np.float32)
dummyv = np.zeros((2, int(cfg["main_model"]["retrieval_v_dim"])), np.float32)
export_vllm_model(model, dummy, dummyv, np.ones(2, bool), out / "model")


# ---- encoder (embed tower) for torch
def hf_name(name):  # embed_model.X -> Qwen3Model state_dict name (no leading "model.")
    n = _hf_weight_name("main_model." + name.removeprefix("embed_model."))
    return None if n is None else n.removeprefix("model.")


enc = {}
for k, v in model.weights.items():
    if not k.startswith("embed_model."):
        continue
    leaf = k.removeprefix("embed_model.")
    if leaf in ("retrieval_k_proj", "retrieval_v_proj"):
        enc[leaf] = np.asarray(jax.device_get(v)).astype(ml_dtypes.bfloat16)
        continue
    n = hf_name(k)
    if n is None:
        print("embed weight not exported:", k, flush=True)
        continue
    arr = np.asarray(jax.device_get(v))
    if n.endswith(("q_proj.weight", "k_proj.weight", "v_proj.weight")):
        arr = arr.reshape(-1, arr.shape[-1])
    elif n.endswith("o_proj.weight"):
        arr = arr.reshape(arr.shape[0], -1)
    enc[n] = arr.astype(ml_dtypes.bfloat16) if arr.dtype == np.float32 else arr
nk = [k for k in model.weights if k.endswith("retrieval_k_norm")]
assert nk and "retrieval_k_proj" in enc and "retrieval_v_proj" in enc, (nk, list(enc)[:5])
enc["retrieval_k_norm"] = np.asarray(jax.device_get(model.weights[nk[0]])).astype(ml_dtypes.bfloat16)
save_file({k: np.ascontiguousarray(v) for k, v in enc.items()}, out / "encoder.safetensors")
overlay_digest = hashlib.sha256()

if args.lora_npz:
    with Path(args.lora_npz).open("rb") as overlay_file:
        for block in iter(lambda: overlay_file.read(8 * 1024 * 1024), b""):
            overlay_digest.update(block)
meta = dict(
    ckpt=args.ckpt,
    step=step,
    sft_checkpoint=args.ckpt,
    sft_step=step,
    rl_lora_npz=args.lora_npz,
    rl_step=rl_step,
    rl_sha256=overlay_digest.hexdigest() if args.lora_npz else None,
    lora_rank=args.lora_rank if args.lora_npz else 0,
    lora_all_linear=args.lora_all_linear,
    lora_merged=n_merged,
    lora_alpha=alpha,
    main_model_id=cfg["main_model"]["model_id"],
    encoder_lora_merged=encoder_merged,
    encoder_lora_rank=args.encoder_lora_rank,
    encoder_lora_alpha=args.encoder_lora_alpha,
    embed_model_id=str(train_cfg.model.embed_model.model_id),
    encoder_config={k: v for k, v in cfg["embed_model"].items() if k not in ("lora", "mask_type")},
    retrieval_layers=list(cfg["main_model"]["retrieval_layers"]),
    retrieval_k_proj_shape=list(enc["retrieval_k_proj"].shape),
)
(out / "meta.json").write_text(json.dumps(meta, indent=1))
print("EXPORTED", out, meta, flush=True)

# ---- parity artifacts: JAX bank + JAX greedy generations
if args.reference_docs:
    from retrieval_layer.network.generation import generate_tokens

    some_w = next(v for v in model.weights.values() if hasattr(getattr(v, "sharding", None), "mesh"))
    mesh = some_w.sharding.mesh
    jax.set_mesh(mesh)
    set_global_mesh(mesh)
    docs = load_rl_split("hotpotqa", "docs")
    qa = list(load_rl_split("hotpotqa", "qa"))[:8]
    # gold docs of the first questions first, then fillers
    gold = []
    for r in qa:
        g = r.get("gold_ids", r.get("pos_doc_ids"))
        g = json.loads(g) if isinstance(g, str) else list(g)
        gold += [int(x) for x in g if int(x) >= 0]
    ids_all = np.array([int(r["id"]) for r in docs])
    sel = [int(np.where(ids_all == g)[0][0]) for g in dict.fromkeys(gold)]
    sel += [i for i in range(len(ids_all)) if i not in set(sel)][: max(0, args.reference_docs - len(sel))]
    sel = sel[: args.reference_docs]
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else 0
    eos = tokenizer.eos_token or "<|im_end|>"
    tok_ids = np.full((len(sel), args.chunk), pad_id, dtype=np.int32)
    for j, i in enumerate(sel):
        t = tokenizer(docs[int(i)]["text"] + eos, truncation=False)["input_ids"][: args.chunk]
        tok_ids[j, : len(t)] = t
    tok_masks = tok_ids != pad_id
    _main_w, embed_w = split_weights(model.weights, ["main_model", "embed_model"])
    embed_w = {k: jnp.asarray(v) if isinstance(v, np.ndarray) else v for k, v in embed_w.items()}
    embed_fn = lambda d, m: embed_forward(cfg["embed_model"], d, embed_w, m)
    retrieval_k, retrieval_v, retrieval_mask = embed_documents_tokenized(
        embed_fn, tok_ids, tok_masks, 16, mesh=mesh
    )
    valid = np.asarray(retrieval_mask).astype(bool).reshape(-1)
    raw_k = np.asarray(retrieval_k, dtype=np.float32)
    raw_v = np.asarray(retrieval_v, dtype=np.float32)
    w = np.array(model.weights[nk[0]]).astype(np.float32)
    eps = cfg["main_model"].get("rms_norm_eps", 1e-6)
    norm_k = (raw_k / np.sqrt(np.mean(raw_k**2, -1, keepdims=True) + eps) * w).astype(np.float32)
    ref = out / "reference"
    ref.mkdir(exist_ok=True)
    np.savez(
        ref / "bank.npz",
        raw_k=raw_k[valid],
        raw_v=raw_v[valid],
        norm_k=norm_k[valid],
        tok_ids=tok_ids,
        tok_masks=tok_masks,
    )
    # greedy generations over that bank with the full JAX reader
    if args.reference_prompts:
        prompts = json.loads(Path(args.reference_prompts).read_text())
    else:
        prompts = []
        for r in qa:
            msgs = [
                {
                    "role": "user",
                    "content": r["question"] + "\n\nAnswer the question using the retrieved documents.",
                }
            ]
            txt = tokenizer.apply_chat_template(
                msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True
            )
            prompts.append(tokenizer(txt)["input_ids"])
    model.cfg["main_model"]["retrieval_k_prenormed"] = True
    M = int(valid.sum())
    params = dict(model.weights)
    params["main_model.retrieval_k"] = jnp.asarray(norm_k[valid], dtype=jnp.bfloat16)
    params["main_model.retrieval_v"] = jnp.asarray(raw_v[valid], dtype=jnp.bfloat16)
    params["main_model.retrieval_mask"] = jnp.ones((M,), dtype=bool)
    gens = []
    for ids in prompts:
        x = jnp.asarray(np.array(ids, np.int32)[None])
        t0 = time.perf_counter()
        g, lp = generate_tokens(
            model.forward,
            model.init_kv,
            params,
            x,
            args.reference_new_tokens,
            pad_mask=jnp.ones_like(x, dtype=bool),
            temperature=0.0,
        )
        g = np.asarray(g)[0].tolist()
        lp = np.asarray(lp, dtype=np.float32)[0].tolist()
        gens.append(
            dict(
                prompt_ids=[int(t) for t in ids],
                gen_ids=g,
                gen_logprobs=lp,
                wall_s=time.perf_counter() - t0,
            )
        )
        print("ref gen", len(ids), "->", tokenizer.decode(g[:20]), flush=True)
    (ref / "jax_generations.json").write_text(
        json.dumps(dict(slots=M, new_tokens=args.reference_new_tokens, generations=gens))
    )
    print("REFERENCE written", ref, flush=True)
sys.stdout.flush()
os._exit(0)
