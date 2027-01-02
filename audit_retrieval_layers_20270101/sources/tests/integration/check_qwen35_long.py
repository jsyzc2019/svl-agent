"""CPU checks for baselines/attention/qwen35_long.py (the long-context Qwen3.5 path of the gold-mass baseline):
chunked GatedDeltaNet = per-token scan, blockwise attention = dense softmax (+ region mass), YaRN = transformers,
and a tiny random-weight Qwen3.5 through the sharded chunked path = baselines/attention/qwen3_5.forward on a fake 4-device
mesh (the real-weight check runs on the TPU: gold_mass.py --arch qwen3_5 --selftest).

    XLA_FLAGS=--xla_force_host_platform_device_count=4 uv run python tests/integration/check_qwen35_long.py
"""

import os
import sys

os.environ.setdefault("XLA_FLAGS", "--xla_force_host_platform_device_count=4")
import jax
import jax.numpy as jnp
import numpy as np

sys.path.insert(0, ".")

from baselines.attention import qwen35_long as ql  # noqa: E402

jax.config.update("jax_default_matmul_precision", "highest")


rng = np.random.default_rng(0)

# chunked gated delta rule == scan
T, H, dk, dv = 192, 4, 8, 16
l2 = lambda t: t / np.linalg.norm(t, axis=-1, keepdims=True)  # noqa: E731
q = jnp.asarray(l2(rng.normal(size=(T, H, dk))) / np.sqrt(dk), jnp.float32)
k = jnp.asarray(l2(rng.normal(size=(T, H, dk))), jnp.float32)
v = jnp.asarray(rng.normal(size=(T, H, dv)), jnp.float32)
g = jnp.asarray(-np.abs(rng.normal(size=(T, H))) * 0.3, jnp.float32)
beta = jnp.asarray(rng.uniform(size=(T, H)), jnp.float32)
S0 = jnp.asarray(rng.normal(size=(H, dk, dv)) * 0.1, jnp.float32)
o1, s1 = ql.gdn_scan(q, k, v, g, beta, S0)
o2, s2 = ql.gdn_chunked(q, k, v, g, beta, S0)
assert np.allclose(o1, o2, atol=0.0001), (
    "chunked GDN output == scan",
    f"max diff {float(jnp.abs(o1 - o2).max()):.2e}",
)
assert np.allclose(s1, s2, atol=0.0001), (
    "chunked GDN final state == scan",
    f"max diff {float(jnp.abs(s1 - s2).max()):.2e}",
)
o3, s3 = ql.gdn_chunked(q[:64], k[:64], v[:64], g[:64], beta[:64], S0)
o4, s4 = ql.gdn_chunked(q[64:], k[64:], v[64:], g[64:], beta[64:], s3)
assert np.allclose(jnp.concatenate([o3, o4]), o1, atol=0.0001), "chunked GDN carries state across calls"

# blockwise attention == dense
S, Kh, N, Hd, blk = 128, 2, 4, 16, 32
kc = jnp.asarray(rng.normal(size=(S, Kh, Hd)), jnp.float32)
vc = jnp.asarray(rng.normal(size=(S, Kh, Hd)), jnp.float32)
for pos, Tq in ((37, 5), (0, 1), (96, 32)):
    qq = jnp.asarray(rng.normal(size=(Tq, N, Hd)), jnp.float32)
    rid = jnp.asarray(rng.integers(0, 3, size=S), jnp.int32)
    out, reg = ql.block_attention(qq, kc, vc, pos, blk, rid, 3)
    kk = np.repeat(np.asarray(kc), N // Kh, axis=1)
    vv = np.repeat(np.asarray(vc), N // Kh, axis=1)
    s = np.einsum("tnh,snh->nts", qq, kk) / np.sqrt(Hd)
    s = np.where(np.arange(S)[None, None] <= (pos + np.arange(Tq))[None, :, None], s, -np.inf)
    p = np.exp(s - s.max(-1, keepdims=True))
    p /= p.sum(-1, keepdims=True)
    ref = np.einsum("nts,snh->tnh", p, vv)
    rref = np.einsum("nts,sr->ntr", p, np.eye(3)[np.asarray(rid)])
    assert np.allclose(out, ref, atol=0.0001), (
        f"block attention == dense softmax (pos {pos}, T {Tq})",
        f"max diff {np.abs(np.asarray(out) - ref).max():.2e}",
    )
    assert np.allclose(reg, rref, atol=1e-05) and np.allclose(np.asarray(reg).sum(-1), 1, atol=1e-05), (
        f"region mass == dense (pos {pos}, T {Tq}), sums to 1"
    )

# YaRN on the rotary dims == transformers
cfg_stub = {"rotary_dim": 64, "rope_theta": 1e7}
from importlib.util import find_spec

if find_spec("torch") is None:
    print("SKIP transformers YaRN reference requires torch")
else:
    from transformers import PretrainedConfig  # noqa: E402
    from transformers.modeling_rope_utils import _compute_yarn_parameters  # noqa: E402

    hc = PretrainedConfig()
    hc.hidden_size, hc.num_attention_heads, hc.head_dim, hc.rope_theta = 2560, 16, 256, 1e7
    hc.partial_rotary_factor, hc.max_position_embeddings = 0.25, 1048576
    hc.rope_scaling = {"rope_type": "yarn", "factor": 4.0, "original_max_position_embeddings": 262144}
    inv, fac = _compute_yarn_parameters(hc, "cpu")
    myinv, mysc = ql.rope_params(cfg_stub, True)
    assert np.allclose(myinv, inv.numpy(), rtol=1e-05), (
        "YaRN inv_freq (64 rotary dims) == transformers",
        f"max rel {np.abs(np.asarray(myinv) - inv.numpy()).max() / inv.numpy().max():.1e}",
    )
    assert abs(mysc - fac) < 1e-06, ("YaRN attention factor == transformers", f"{mysc:.5f} vs {fac:.5f}")
pinv, psc = ql.rope_params(cfg_stub, False)
assert psc == 1.0 and np.allclose(pinv, 10000000.0 ** (-np.arange(0, 64, 2) / 64)), (
    "plain rope = theta^(-2i/d), factor 1"
)

# full model (tiny random Qwen3.5) vs baselines/attention/qwen3_5.forward, sharded over 4 fake devices
from baselines.attention import qwen3_5 as q35  # noqa: E402

D_, N_, Kh_, Hd_, F_, V_ = 64, 8, 4, 32, 128, 101
nk_, nv_, dk_, dv_, K_ = 2, 4, 16, 16, 4
types = ["linear_attention"] * 3 + ["full_attention"] + ["linear_attention"] * 3 + ["full_attention"]
cfg = {
    "num_hidden_layers": 8,
    "hidden_size": D_,
    "num_attention_heads": N_,
    "num_key_value_heads": Kh_,
    "head_dim": Hd_,
    "rms_norm_eps": 1e-6,
    "rope_theta": 1e7,
    "partial_rotary_factor": 0.25,
    "rotary_dim": 8,
    "layer_types": types,
    "linear_num_key_heads": nk_,
    "linear_num_value_heads": nv_,
    "linear_key_head_dim": dk_,
    "linear_value_head_dim": dv_,
    "linear_conv_kernel_dim": K_,
    "tie_word_embeddings": True,
    "mask_type": "causal",
}
r = lambda *sh, sc=0.08: jnp.asarray(rng.normal(size=sh) * sc, jnp.bfloat16)  # noqa: E731
W = {"embed_tokens": r(V_, D_, sc=0.5), "norm": r(D_)}
conv_dim = 2 * nk_ * dk_ + nv_ * dv_
for li, lt in enumerate(types):
    p_ = f"layers.{li}."
    W.update(
        {
            p_ + "input_layernorm": r(D_),
            p_ + "post_attention_layernorm": r(D_),
            p_ + "gate_proj": r(F_, D_),
            p_ + "up_proj": r(F_, D_),
            p_ + "down_proj": r(D_, F_),
        }
    )
    if lt == "linear_attention":
        W.update(
            {
                p_ + "in_proj_qkv": r(conv_dim, D_),
                p_ + "in_proj_z": r(nv_ * dv_, D_),
                p_ + "in_proj_b": r(nv_, D_),
                p_ + "in_proj_a": r(nv_, D_),
                p_ + "out_proj": r(D_, nv_ * dv_),
                p_ + "conv1d": r(K_, conv_dim, sc=0.3),
                p_ + "dt_bias": jnp.asarray(rng.normal(size=nv_), jnp.float32),
                p_ + "A_log": jnp.asarray(rng.normal(size=nv_) * 0.3, jnp.float32),
                p_ + "linear_attn_norm": r(dv_, sc=1),
            }
        )
    else:
        W.update(
            {
                p_ + "q_proj": r(N_, Hd_, D_),
                p_ + "q_gate_proj": r(N_, Hd_, D_),
                p_ + "k_proj": r(Kh_, Hd_, D_),
                p_ + "v_proj": r(Kh_, Hd_, D_),
                p_ + "o_proj": r(D_, N_, Hd_),
                p_ + "q_norm": r(Hd_),
                p_ + "k_norm": r(Hd_),
            }
        )
from jax.sharding import AxisType  # noqa: E402

jax.set_mesh(
    jax.make_mesh((1, 1), ("data", "model"), axis_types=(AxisType.Explicit,) * 2, devices=jax.devices()[:1])
)
ids = rng.integers(0, V_, size=192).astype(np.int32)
ref = np.asarray(
    q35.forward(cfg, jnp.asarray(ids)[None], W, cache=q35.init_cache(cfg, 1, 256), dtype=jnp.bfloat16).logits[
        0
    ],
    np.float32,
)
long = ql.Long(weights=W, cfg=cfg, tokenizer=None, block=64)
jax.set_mesh(long.mesh)
assert long.n_model == 4, ("mesh splits the 4 KV heads over 4 devices", f"n_model {long.n_model}")
cache = long.init_cache(256)
cache, lg1 = long.run(cache, ids[:128], 0, False)  # chunked GDN (2 x 64), 2 attention blocks
cache, lg2 = long.run(cache, ids[128:160], 128, False)  # scan path (T=32)
outs = [np.asarray(lg1), np.asarray(lg2)]
for t in range(160, 192):  # decode, T=1, jax-array ids
    cache, lg = long.run(cache, jnp.asarray(ids[t : t + 1]), t, False)
    outs.append(np.asarray(lg))
got = np.concatenate(outs).astype(np.float32)
rel = np.abs(got - ref).max() / np.abs(ref).max()
agree = (got.argmax(-1) == ref.argmax(-1)).mean()
# bf16 on tiny random weights: rounding only (float32 below agrees to ~1e-6); loose bound + argmax agreement
assert rel < 0.06 and agree >= 0.95, (
    "bf16: sharded chunked prefill + scan + decode ~ baselines/attention/qwen3_5.forward",
    f"max rel diff {rel:.2e}, argmax agree {agree:.3f}",
)
# float32 end to end: the bf16 gap above must shrink to rounding, else it is a real difference
jax.set_mesh(
    jax.make_mesh((1, 1), ("data", "model"), axis_types=(AxisType.Explicit,) * 2, devices=jax.devices()[:1])
)
W32 = {k: jnp.asarray(np.asarray(v, np.float32)) for k, v in W.items()}
ref32 = np.asarray(
    q35.forward(
        cfg,
        jnp.asarray(ids)[None],
        W32,
        cache=q35.init_cache(cfg, 1, 256, dtype=jnp.float32),
        dtype=jnp.float32,
    ).logits[0],
    np.float32,
)
long32 = ql.Long(weights=W32, cfg=cfg, tokenizer=None, block=64, dtype=jnp.float32)
jax.set_mesh(long32.mesh)
c32 = long32.init_cache(256)
c32, a1 = long32.run(c32, ids[:128], 0, False)
c32, a2 = long32.run(c32, ids[128:160], 128, False)
o32 = [np.asarray(a1), np.asarray(a2)]
for t in range(160, 192):
    c32, lg = long32.run(c32, jnp.asarray(ids[t : t + 1]), t, False)
    o32.append(np.asarray(lg))
rel32 = np.abs(np.concatenate(o32) - ref32).max() / np.abs(ref32).max()
assert rel32 < 0.0001, (
    "float32: sharded chunked prefill + scan + decode == baselines/attention/qwen3_5.forward to rounding",
    f"max rel diff {rel32:.2e}",
)
jax.set_mesh(long.mesh)

cache = long.init_cache(256)
cache, _ = long.run(cache, ids[:128], 0, False)
rid = jnp.asarray(np.r_[np.zeros(64), np.ones(64), np.full(128, 2)].astype(np.int32))
cache, lg3, rg = long.run(cache, ids[128:160], 128, False, rid, 3)
rg = np.asarray(rg)
assert rg.shape == (2, 8, 32, 3) and np.allclose(rg.sum(-1), 1, atol=0.001), (
    "trace: regions [2 full layers, 8 heads, 32, 3], rows sum to 1",
    f"shape {rg.shape}",
)
assert np.abs(np.asarray(lg3) - np.asarray(lg2)).max() / np.abs(np.asarray(lg2)).max() < 0.01, (
    "trace logits == plain step"
)
cache = long.init_cache(256)
cache, ly = long.run(cache, ids[:128], 0, True)
assert np.abs(np.asarray(ly) - np.asarray(lg1)).max() > 0.001, "yarn path runs and differs from plain"

# the decode loop of gold_mass.py --arch qwen3_5: logits -> penalized sample -> feed back
from baselines.attention.gold_mass import mark_seen, penalized_sample  # noqa: E402

jax.set_mesh(long.mesh)
cache = long.init_cache(256)
cache, lg = long.run(cache, ids[:128], 0, False)
seen = jnp.zeros(V_, bool)
key = jax.random.PRNGKey(0)
gen = []
for t in range(128, 160):
    key, sk = jax.random.split(key)
    tok, seen = penalized_sample(lg, sk, 1.0, seen, 1.5)
    gen.append(int(np.asarray(tok).reshape(-1)[0]))
    cache, lg = long.run(cache, tok, t, False)
assert len(gen) == 32 and int(seen.sum()) == len(set(gen)), (
    "decode loop under the long mesh: sample (presence penalty) -> run(token) -> sample, 32 steps",
    f"{len(set(gen))} distinct tokens, seen {int(seen.sum())}",
)
assert int(mark_seen(jnp.zeros(V_, bool), jnp.asarray([7])).sum()) == 1, "mark_seen adds one token"

print("All checks passed")
