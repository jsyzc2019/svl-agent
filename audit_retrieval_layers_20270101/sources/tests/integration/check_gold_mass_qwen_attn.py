"""CPU checks for baselines/attention/gold_mass.py: gold placement, RoPE plan, per-head pooling.

uv run python tests/integration/check_gold_mass_qwen_attn.py
"""

import sys

import numpy as np

sys.path.insert(0, ".")

import argparse  # noqa: E402

from baselines.attention.gold_mass import (
    N_GOLD,
    check_probe,
    fit_grid,
    gold_depths,
    interleave,
    pool_regions,  # noqa: E402
    rope_plan,
)


# gold placement
u = gold_depths("musique:3", 2)
assert np.array_equal(u, gold_depths("musique:3", 2)), "depths fixed per question"
assert not np.array_equal(u, gold_depths("musique:4", 2)), "depths differ between questions"
assert ((u >= 0) & (u < 1)).all(), "depths in [0, 1)"
lay = interleave(list(range(10)), ["a", "b"], [0.25, 0.9])
assert [i for k, i in lay if k == "dist"] == list(range(10)), "all distractors kept in order"
assert lay.index(("gold", 0)) == 2 and lay.index(("gold", 1)) == 9 + 1, (
    "gold at relative depth: u=0.25 of 10 -> before distractor 2 (round 2.5 -> 2), u=0.9 -> before 9"
)
assert interleave([], ["a", "b"], [0.7, 0.1]) == [("gold", 0), ("gold", 1)], (
    "D=0: golds only, in gold order on ties"
)
lay2 = interleave(list(range(1000)), ["a"], [0.5])
lay3 = interleave(list(range(100)), ["a"], [0.5])
assert abs(lay2.index(("gold", 0)) / 1000 - lay3.index(("gold", 0)) / 100) < 0.02, (
    "same relative depth at any D"
)
assert interleave([0, 1], ["a"], [0.99])[-1] == ("gold", 0), "u near 1 -> after the last distractor"

# rope plan
ctx = {0: 500, 8: 1500, 128: 18000, 512: 70000, 1000: 128000}
plan = rope_plan(ctx, 1536, [0, 8, 128, 512, 1000], native=32768)
assert plan == [
    (0, "native"),
    (8, "native"),
    (128, "native"),
    (512, "yarn"),
    (1000, "yarn"),
    (128, "yarn"),
], "native while ctx + resp fits 32k, yarn beyond, crossover point measured both ways"
assert rope_plan({0: 10, 8: 20}, 100, [0, 8], native=1000) == [(0, "native"), (8, "native")], (
    "all native -> no crossover"
)

# grid fitting
cl = {0: 1000, 8: 2000, 2048: 250_000, 8192: 1_150_000}.get
assert fit_grid([0, 8, 2048], cl, 1536, 131072, 1049, "add") == [0, 8, 1049], (
    "add: keep fitting points, add the window end after them"
)
assert fit_grid([0, 8, 2048, 8192], cl, 1536, 1048576, 7100, "replace") == [0, 8, 2048, 7100], (
    "replace: a dropped point is replaced by the window end"
)
assert fit_grid([0, 8, 2048], cl, 1536, 1048576, 8600, "replace") == [0, 8, 2048], (
    "replace: nothing dropped -> no extra point"
)

# pooling
R = N_GOLD + 3
regs = np.zeros((2, 3, 4, R))  # [L, H, T, R]
regs[..., 0], regs[..., 1], regs[..., N_GOLD], regs[..., N_GOLD + 1], regs[..., N_GOLD + 2] = (
    0.1,
    0.1,
    0.2,
    0.5,
    0.1,
)
regs[1, 2, :, 0] = 0.3  # one head reads gold 0 more ...
regs[1, 2, :, N_GOLD + 1] = 0.3  # ... and the prompt less (still sums to 1)
m = pool_regions(regs, 2)
assert np.isclose(m["gold_mass"][0, 0], 0.2 / 0.4), "gold mass = gold / (gold + distractor docs)"
assert np.isclose(m["doc_share"][0, 0], 0.4), "doc share = doc tokens / total"
assert np.isclose(m["gold_mass"][1, 2], 0.4 / 0.6) and np.isclose(m["doc_share"][1, 2], 0.6), (
    "per head: the reading head"
)
assert np.allclose(m["gold_each"].sum(0), m["gold_mass"]), "per-gold shares sum to gold mass"
assert m["gold_sum"][0, 0] == np.float64(0.2 * 4) or np.isclose(m["gold_sum"][0, 0], 0.8), (
    "pooled over positions as sums (not mean of ratios)"
)
r0 = np.zeros((1, 1, 3, R))
r0[..., 0], r0[..., N_GOLD + 1] = 0.3, 0.7
assert pool_regions(r0, 1)["gold_mass"][0, 0] == 1.0, "D=0 (no distractor mass): gold mass exactly 1"
assert np.isnan(pool_regions(np.zeros((1, 1, 2, R)) + np.eye(R)[N_GOLD + 2], 1)["gold_mass"][0, 0]), (
    "no doc mass -> nan, not a crash"
)

# probe alignment (vLLM prompt log-probs vs the JAX backend's logits)
V = 50
table = np.random.default_rng(1).normal(size=(V, V)) * 3  # fake model: logits depend only on the input token


class FakeBackend:
    def new_cache(self, S):
        return None

    def prefill(self, cache, stream, rope):
        assert len(stream) % 64 == 0, "prefill gets whole 64-token chunks"
        return cache, None

    def logits(self, cache, chunk, pos, rope):
        return cache, table[np.asarray(chunk)] + (0.0 if rope == "yarn" else 1.5 * np.sin(np.arange(V)))


def lsm(x):
    m = x.max(-1, keepdims=True)
    return x - m - np.log(np.exp(x - m).sum(-1, keepdims=True))


stream = list(np.random.default_rng(2).integers(0, V, size=3008))  # a multiple of 64, like every prompt
Pf = argparse.Namespace(NL=0, point=lambda qi, D, rope: (stream, None, None, 4096))
rng3 = np.random.default_rng(3)
toks, lps, prev = [], [], stream[-1]
for _ in range(128):  # what vLLM would return: sampled tokens + their log-probs
    pr = np.exp(lsm(table[prev]))
    t = int(rng3.choice(V, p=pr / pr.sum()))
    toks.append(t)
    lps.append(float(lsm(table[prev])[t]))
    prev = t
rec = {"tokens": toks, "logprobs": lps}
mad, corr, n = check_probe(FakeBackend(), Pf, (0, 32, "yarn"), rec, "yarn")
assert mad < 1e-09 and n == 128, (
    "probe check: same model -> zero difference (row i predicts sampled token i)",
    f"mad {mad:.2e}, n {n}",
)
mad2, _, _ = check_probe(FakeBackend(), Pf, (0, 32, "yarn"), rec, "native")
assert mad2 > 0.1, ("probe check: a different model (other RoPE) -> clearly nonzero", f"mad {mad2:.3f}")
rec_shift = {"tokens": toks, "logprobs": lps[1:] + lps[:1]}
mad3, _, _ = check_probe(FakeBackend(), Pf, (0, 32, "yarn"), rec_shift, "yarn")
assert mad3 > 0.1, ("probe check: an off-by-one between tokens and log-probs is detected", f"mad {mad3:.3f}")

# presence penalty (vLLM semantics)
import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
from jax.sharding import AxisType  # noqa: E402

from baselines.attention.gold_mass import penalized_sample  # noqa: E402

jax.set_mesh(
    jax.make_mesh((1, 1), ("data", "model"), axis_types=(AxisType.Explicit,) * 2, devices=jax.devices()[:1])
)
lg = jnp.asarray([[5.0, 4.9, 0.0, 0.0] + [-20.0] * 28])
seen = jnp.zeros(32, bool).at[0].set(True)
draws = [int(penalized_sample(lg, jax.random.PRNGKey(i), 0.6, seen, 1.5)[0][0]) for i in range(200)]
assert draws.count(1) > 150 and draws.count(0) < 50, (
    "presence penalty 1.5 moves mass off a seen token (5.0 -> 3.5 < 4.9)",
    f"token0 {draws.count(0)}, token1 {draws.count(1)}",
)
draws0 = [int(penalized_sample(lg, jax.random.PRNGKey(i), 0.6, seen, 0.0)[0][0]) for i in range(200)]
assert draws0.count(0) > draws0.count(1), (
    "no penalty: the seen token keeps its probability",
    f"{draws0.count(0)} vs {draws0.count(1)}",
)
tok, seen2 = penalized_sample(lg, jax.random.PRNGKey(0), 0.6, jnp.zeros(32, bool), 1.5)
assert bool(seen2[int(tok[0])]) and int(seen2.sum()) == 1, "the sampled token joins `seen`"

# self-test statistics
from baselines.attention.gold_mass import (  # noqa: E402
    logit_agreement,
    logit_agreement_detail,
)

ref = np.random.default_rng(5).normal(size=(10, 40)) * 3
got = ref.copy()
got[7, 3] -= 40.0  # huge diff on a token that is already ~impossible -> harmless
ref[7, 3] = -30.0
got[7, 3] = -70.0
kl0, rel0, ag0 = logit_agreement(ref, got)
det0 = logit_agreement_detail(ref, got, {"a": (0, 5), "b": (5, 10)})
assert (
    kl0 < 1e-09
    and det0["max_diff_at"]["row"] == 7
    and (det0["max_diff_at"]["token"] == 3)
    and (det0["max_diff_at"]["ref_prob"] < 1e-09)
), (
    "huge logit diff on a ~0-probability token: KL ~0, detail points at it with ref_prob ~0",
    f"kl {kl0:.1e}, at {det0['max_diff_at']}",
)
got2 = ref.copy()
got2[2] = np.roll(ref[2], 1)  # one bad row
kl2, _, _ = logit_agreement(ref, got2)
det2 = logit_agreement_detail(ref, got2, {"a": (0, 5), "b": (5, 10)})
assert det2["worst_row"] == 2 and det2["worst_row_kl"] > 0.5 and (det2["worst_row_kl"] > 5 * kl2), (
    "one bad row: the worst-row KL catches it even when the mean is diluted",
    f"mean {kl2:.2f}, worst {det2['worst_row_kl']:.2f}",
)

print("All checks passed")
