"""Exercise the JAX trainer and its CPU TRL subprocess on synthetic data."""

import os
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.update(JAX_PLATFORMS="cpu", HF_HUB_OFFLINE="1", CUDA_VISIBLE_DEVICES="")
from train.rl.train import TRLObjective
from train.rl.__main__ import settings

a, _ = settings(["rl300", "--sft-ckpt", "dummy/100000", "--cohorts", "dummy"])
client = TRLObjective(a.trl_python)
try:
    cfg = client.init(
        dict(learning_rate=a.lr, warmup_steps=a.warmup, max_grad_norm=a.grad_clip),
        a.group,
        a.steps,
    )
    assert cfg["loss_type"] == "dapo"
    print("DAPO initialized", cfg)
    rates = [client.lr(i) for i in (0, 5, 150, 300)]
    np.testing.assert_allclose(rates, [0, a.lr, a.lr, a.lr])
    print("learning rates", rates)
    rewards = np.tile(np.arange(16, dtype=np.float32) % 2, 32)
    with client.call("adv", rewards=rewards, G=16) as z:
        adv = z["adv"]
    assert adv.shape == (512,) and np.isfinite(adv).all()
    mask = np.ones((512, 8), dtype=np.float32)
    mask[:, -1] = 0
    with client.call(
        "grad",
        logps=-np.ones_like(mask),
        mask=mask,
        adv=adv,
        num_items=mask.sum(),
        entropies=np.ones_like(mask),
    ) as z:
        assert np.isfinite(z["loss"]) and np.isfinite(z["grad"]).all()
        np.testing.assert_allclose(z["grad"], -adv[:, None] * mask / mask.sum(), atol=1e-7)
    print("PASS JAX trainer and CPU TRL subprocess, 32 groups x 16 synthetic rollouts, 8 tokens")
finally:
    client.p.stdin.close()
    client.p.wait(timeout=30)
    shutil.rmtree(client.tmp)
