"""Check TRL gradients, rewards and decode tracing on CPU."""

import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch
from trl import GRPOConfig
from trl.rewards import get_soft_overlong_punishment

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from train.rl.trl_objective import _Stub, advantages, dapo_loss_and_grad, make_config
from benchmarks.multihop.trace import DecodeTrace, get_block


def check_objective():
    rng = np.random.default_rng(0)
    G, groups, T = 8, 4, 24
    B = G * groups
    rew = rng.integers(0, 2, B).astype(np.float32)
    rew[:G] = 1.0  # degenerate group
    rew[G + 3] = np.nan  # unscorable (failed judge)
    adv, st = advantages(rew, G)

    assert np.allclose(adv[:G], 0.0)
    for gi in range(1, groups):
        r = rew[gi * G : (gi + 1) * G]
        ok = ~np.isnan(r)
        ref = np.where(ok, (r - r[ok].mean()) / (r[ok].std(ddof=1) + 1e-4), 0.0)
        assert np.allclose(adv[gi * G : (gi + 1) * G], ref, atol=1e-5), (
            gi,
            adv[gi * G : (gi + 1) * G],
            ref,
        )
    assert adv[G + 3] == 0.0

    lens = rng.integers(3, T, B)
    mask = (np.arange(T)[None] < lens[:, None]).astype(np.float32)
    logps = -rng.random((B, T)).astype(np.float32)
    N = float(mask.sum())
    loss, g, ge, m = dapo_loss_and_grad(logps, mask, adv, N)
    assert np.abs(g - (-(adv[:, None] / N) * mask)).max() < 1e-6 and np.abs(ge).max() == 0
    assert abs(loss - float((-(adv[:, None]) * mask).sum() / N)) < 1e-5 and m["clip_ratio/region_mean"] == 0.0

    old = logps + rng.normal(0, 0.5, logps.shape).astype(np.float32)
    _, g2, _, m2 = dapo_loss_and_grad(logps, mask, adv, N, old_logps=old)
    assert m2["clip_ratio/region_mean"] > 0

    # entropy bonus: TRL's L = L_policy - coef * mean_entropy  =>  dL/dentropy = -coef / (#masked tokens)

    if "entropy_coef" not in GRPOConfig.__dataclass_fields__:
        try:
            make_config({"entropy_coef": 0.01}, 2)
        except ValueError as exc:
            assert "does not support entropy_coef" in str(exc)
        else:
            raise AssertionError("unsupported entropy bonus silently accepted")
    else:
        ent = rng.random((B, T)).astype(np.float32)
        stub = _Stub(make_config({"entropy_coef": 0.01}, 2))
        _, g3, ge3, m3 = dapo_loss_and_grad(logps, mask, adv, N, entropies=ent, stub=stub)
        stub.entropy_coef = 0.01
        _, g3, ge3, m3 = dapo_loss_and_grad(logps, mask, adv, N, entropies=ent, stub=stub)
        assert np.allclose(ge3, -0.01 * mask / mask.sum(), atol=1e-8), np.abs(
            ge3 + 0.01 * mask / mask.sum()
        ).max()

    # other TRL loss types run and differ (grpo = per-sequence mean normalisation)
    _, gg, _, _ = dapo_loss_and_grad(logps, mask, adv, N, stub=_Stub(make_config({"loss_type": "grpo"}, 2)))
    assert not np.allclose(gg, g)


def check_penalty():
    from train.rl.rewards import soft_overlong_penalty as ours

    for L, C in [(1024, 384), (1536, 512), (2048, 256)]:
        lens = [
            1,
            300,
            L - C - 1,
            L - C,
            L - C + 1,
            L - C // 2,
            L - 100,
            L - 1,
            L,
            L + 1,
            L + 500,
        ]
        ref = np.array(get_soft_overlong_punishment(L, C)([[0] * n for n in lens]), np.float32)
        got = ours(lens, L, C)
        assert np.allclose(ref, got, atol=1e-6), (L, C, ref, got)
        assert got[0] == 0.0 and got[-1] == -1.0 and (np.diff(got) <= 0).all()
        for weight in (0.0, 0.2, 1.0):
            weighted = ours(lens, L, C, weight=weight)
            assert np.allclose(weighted, weight * ref, atol=1e-6), (
                weight,
                weighted,
                ref,
            )
            assert np.all(weighted <= 0) and np.all(weighted >= -weight)
    assert np.allclose(ours([640, 832, 1024], 1024, 384, weight=0.2), [0, -0.1, -0.2])
    for invalid in (-1.0, float("nan"), float("inf")):
        try:
            ours([832], 1024, 384, weight=invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid weight {invalid}")


def check_trace():
    def search(q):
        return torch.tensor([0, 1, -1]).repeat(len(q), 1)

    bank = SimpleNamespace(n=2, search=search, softmax_temperature=0.5)
    block = SimpleNamespace(cagra=bank, bank_k=torch.eye(2, dtype=torch.bfloat16), num_heads=2, top_k=2)
    engine = SimpleNamespace(
        llm=SimpleNamespace(
            collective_rpc=lambda f: [
                f(SimpleNamespace(get_model=lambda: SimpleNamespace(retrieval_blocks=lambda: [block])))
            ]
        )
    )
    trace = DecodeTrace(get_block(engine), [20, 30])
    trace.begin(2, [30], True)
    q = torch.tensor([[0.0, 1.0]] * 6, dtype=torch.bfloat16)
    assert torch.equal(bank.search(q[:2]), search(q[:2]))
    assert torch.equal(bank.search(q[2:]), search(q[2:]))
    expected = torch.softmax(torch.tensor([0.0, 2.0**0.5]), dim=-1)[1]
    assert abs(trace.finish(2) - expected.item()) < 1e-6
    assert trace.samples[0].shape == (1, 2, 2) and bank.search is search
    trace.begin(1, [20], False)
    bank.search(q[:4])
    try:
        trace.finish(3)
    except ValueError:
        pass
    else:
        raise AssertionError("Incomplete trace accepted")
    assert bank.search is search


if __name__ == "__main__":
    check_objective()
    check_penalty()
    check_trace()
    print("TRL objective, overlong penalty and decode trace passed")
