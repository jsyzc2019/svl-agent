"""Compute the TRL objective for the JAX training loop in a CPU subprocess.

JAX supplies per-token log probabilities and entropies. TRL's GRPOTrainer
computes the DAPO loss, and PyTorch autograd returns its gradients for replay
in JAX. We also use TRL's group normalization and the Transformers scheduler.
The two processes exchange JSON commands and NumPy arrays in temporary files.
"""

import json
import sys
from collections import defaultdict
from types import SimpleNamespace

import numpy as np
import torch
from trl import GRPOConfig
from trl.trainer.grpo_trainer import GRPOTrainer
from trl.trainer.utils import nanstd


def advantages(rewards, num_generations, scale_rewards="group"):
    """rewards [B] float (NaN = unscorable), groups are contiguous blocks of `num_generations`.
    Returns (advantages [B], stats dict) using TRL's formula."""
    r = torch.as_tensor(np.asarray(rewards, np.float32))
    G = num_generations
    unscorable = torch.isnan(r)
    mean = torch.nanmean(r.view(-1, G), dim=1).repeat_interleave(G, dim=0)
    if scale_rewards in ("group", "none"):
        std = nanstd(r.view(-1, G), dim=1).repeat_interleave(G, dim=0) if G > 1 else torch.zeros_like(r)
    elif scale_rewards == "batch":
        std = nanstd(r).expand_as(r) if r.numel() > 1 else torch.zeros_like(r)
    else:
        raise ValueError(f"scale_rewards must be group|batch|none, got {scale_rewards}")
    adv = r - mean
    if scale_rewards != "none":
        adv = adv / (std + 1e-4)
    is_std_zero = torch.isclose(std, torch.zeros_like(std))
    adv = torch.nan_to_num(adv, nan=0.0)
    adv[unscorable] = 0.0
    return adv.numpy(), {"frac_reward_zero_std": float(is_std_zero.float().mean())}


class _Acc:
    num_processes = 1
    process_index = 0
    sync_gradients = True

    def gather(self, x):
        return x

    def gather_for_metrics(self, x):
        return x

    def reduce(self, x, reduction="sum"):
        return x


class _Stub(GRPOTrainer):
    """Provide the state GRPOTrainer._compute_loss needs for the JAX policy."""

    current_gradient_accumulation_steps = 1
    _injected = None

    def __init__(self, args):
        self.args = args
        self.loss_type = args.loss_type
        self.epsilon_low = args.epsilon
        self.epsilon_high = args.epsilon_high if args.epsilon_high is not None else args.epsilon
        self.importance_sampling_level = args.importance_sampling_level
        self.top_entropy_quantile = args.top_entropy_quantile
        self.off_policy_mask_threshold = args.off_policy_mask_threshold
        self.beta = 0.0  # no reference model in this setup
        self.use_vllm = False
        self.aux_loss_enabled = False
        self.entropy_coef = args.entropy_coef
        self.use_adaptive_entropy = args.use_adaptive_entropy
        self._entropy_bonus_enabled = self.entropy_coef != 0.0 or self.use_adaptive_entropy
        self._last_world_entropy = float("inf")
        self._entropy_window_stats = None
        self.accelerator = _Acc()
        self.model = SimpleNamespace(training=True)
        self._metrics = {"train": defaultdict(list), "eval": defaultdict(list)}

    def _get_per_token_logps_and_entropies(self, model, input_ids, attention_mask, logits_to_keep, **kw):
        # Match the two outputs consumed by the pinned TRL 0.29.1 trainer.
        return self._injected, self._injected_ent


def make_config(overrides, num_generations):
    cfg = dict(
        output_dir="/tmp/_trl_cfg",
        report_to="none",
        use_cpu=True,
        loss_type="dapo",
        epsilon=0.2,
        epsilon_high=0.28,
        scale_rewards="group",
        mask_truncated_completions=True,
        beta=0.0,
        importance_sampling_level="token",
        top_entropy_quantile=1.0,
        entropy_coef=0.0,
        lr_scheduler_type="constant_with_warmup",
        warmup_steps=5,
        learning_rate=1e-5,
        weight_decay=0.0,
        max_grad_norm=1.0,
        num_generations=num_generations,
        num_iterations=1,
        per_device_train_batch_size=num_generations,
        steps_per_generation=1,
    )
    cfg.update(overrides or {})
    # Older TRL releases implement the same zero-entropy DAPO loss but expose no
    # entropy knobs. Preserve that supported subset; reject requested bonuses.
    supported = GRPOConfig.__dataclass_fields__
    extras = {}
    for key, default in (("entropy_coef", 0.0), ("use_adaptive_entropy", False)):
        if key not in supported:
            value = cfg.pop(key, default)
            if value != default:
                raise ValueError(f"Installed TRL does not support {key}={value}")
            extras[key] = value
    result = GRPOConfig(**cfg)
    for key, value in extras.items():
        setattr(result, key, value)
    return result


def _tensor(x):
    return torch.as_tensor(np.asarray(x, np.float32))


def dapo_loss_and_grad(
    logps,
    mask,
    adv,
    num_items_in_batch,
    epsilon_low=0.2,
    epsilon_high=0.28,
    old_logps=None,
    loss_type="dapo",
    entropies=None,
    stub=None,
):
    """logps/mask/entropies [B,T] (mask 1 = trained completion token), adv [B]. Returns (loss, dL/dlogps, dL/dentropy,
    metrics). On-policy (old_logps None) TRL uses old = logps.detach(), exactly as in its num_iterations==1 path."""
    if stub is None:
        stub = _Stub(
            make_config({"loss_type": loss_type, "epsilon": epsilon_low, "epsilon_high": epsilon_high}, 2)
        )
    lp = _tensor(logps).clone().requires_grad_(True)
    ent = (torch.zeros_like(lp) if entropies is None else _tensor(entropies).clone()).requires_grad_(True)
    stub._injected, stub._injected_ent = lp, ent
    B, T = lp.shape
    inputs = {
        "prompt_ids": torch.zeros(B, 1, dtype=torch.long),
        "prompt_mask": torch.ones(B, 1, dtype=torch.long),
        "completion_ids": torch.zeros(B, T, dtype=torch.long),
        "completion_mask": _tensor(mask),
        "advantages": _tensor(adv),
        "num_items_in_batch": torch.tensor(float(num_items_in_batch)),
    }
    if old_logps is not None:
        inputs["old_per_token_logps"] = _tensor(old_logps)
    stub._metrics["train"].clear()
    loss = stub._compute_loss(None, inputs)
    g_lp, g_ent = torch.autograd.grad(loss, [lp, ent], allow_unused=True)
    g_ent = torch.zeros_like(lp) if g_ent is None else g_ent
    metrics = {k: float(np.nanmean(v)) for k, v in stub._metrics["train"].items() if len(v)}
    return float(loss.detach()), g_lp.numpy(), g_ent.numpy(), metrics


def _serve():
    import transformers

    stub, args, sched_fn = None, None, None
    for line in sys.stdin:
        req = json.loads(line)
        try:
            z = np.load(req["in"]) if req.get("in") else None
            if req["cmd"] == "init":
                args = make_config(json.loads(str(z["config"])), int(z["G"]))
                stub = _Stub(args)
                opt = torch.optim.SGD([torch.nn.Parameter(torch.zeros(1))], lr=args.learning_rate)
                sched = transformers.get_scheduler(
                    args.lr_scheduler_type,
                    optimizer=opt,
                    num_warmup_steps=args.get_warmup_steps(int(z["total_steps"])),
                    num_training_steps=int(z["total_steps"]),
                    scheduler_specific_kwargs=args.lr_scheduler_kwargs or {},
                )
                sched_fn = lambda s: float(sched.lr_lambdas[0](s) * args.learning_rate)  # noqa: E731
                keys = [
                    "loss_type",
                    "epsilon",
                    "epsilon_high",
                    "delta",
                    "scale_rewards",
                    "mask_truncated_completions",
                    "importance_sampling_level",
                    "top_entropy_quantile",
                    "entropy_coef",
                    "use_adaptive_entropy",
                    "off_policy_mask_threshold",
                    "lr_scheduler_type",
                    "learning_rate",
                    "weight_decay",
                    "max_grad_norm",
                    "adam_beta1",
                    "adam_beta2",
                    "adam_epsilon",
                ]
                resolved = {k: getattr(args, k) for k in keys}
                np.savez(req["out"], resolved=json.dumps(resolved))
            elif req["cmd"] == "lr":
                np.savez(req["out"], lr=sched_fn(int(z["step"])))
            elif req["cmd"] == "adv":
                a, st = advantages(z["rewards"], int(z["G"]), args.scale_rewards)
                np.savez(req["out"], adv=a, stats=json.dumps(st))
            elif req["cmd"] == "grad":
                loss, g, ge, m = dapo_loss_and_grad(
                    z["logps"],
                    z["mask"],
                    z["adv"],
                    float(z["num_items"]),
                    entropies=z["entropies"],
                    stub=stub,
                )
                np.savez(
                    req["out"],
                    loss=loss,
                    grad=g,
                    grad_ent=ge,
                    metrics=json.dumps(m),
                    entropy_coef=float(stub.entropy_coef),
                )
            else:
                raise ValueError(req["cmd"])
            print("ok", flush=True)
        except Exception as e:  # report, keep serving
            import traceback

            traceback.print_exc(file=sys.stderr)
            print("err", repr(e), flush=True)


if __name__ == "__main__":
    _serve()
