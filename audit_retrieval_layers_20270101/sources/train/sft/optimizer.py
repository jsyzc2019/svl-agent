"""SFT parameter groups, stage schedules and AdamW updates."""

import os
import jax
import jax.numpy as jnp
import optax
import re


def parse_training_stages(cfg):
    """
    Parse and validate training stages from config.

    Args:
        cfg: Hydra config

    Returns:
        List of stage dicts with 'trainable_params' and 'steps' keys,
        or None if no stages configured
    """
    if not cfg.trainer.get("training_stages"):
        return None

    stages = []
    for stage_cfg in cfg.trainer.training_stages:
        stage = {
            "trainable_params": list(stage_cfg["trainable_params"]),
            "max_step": stage_cfg["max_step"],
        }
        # Per-stage loss weight overrides
        if "ce_weight" in stage_cfg:
            stage["ce_weight"] = float(stage_cfg["ce_weight"])
        if "aux_losses" in stage_cfg:
            stage["aux_losses"] = {k: dict(v) for k, v in stage_cfg["aux_losses"].items()}
        # Per-stage LR schedule
        if "lr_schedule" in stage_cfg:
            stage["lr_schedule"] = str(stage_cfg["lr_schedule"])
        if "min_lr" in stage_cfg:
            stage["min_lr"] = float(stage_cfg["min_lr"])
        if "warmup_steps" in stage_cfg:
            stage["warmup_steps"] = int(stage_cfg["warmup_steps"])
        stages.append(stage)

    # Validation
    if not stages:
        return None

    for i, stage in enumerate(stages):
        if i > 0 and stage["max_step"] <= stages[i - 1]["max_step"]:
            raise ValueError(
                f"Stage {i} max_step ({stage['max_step']}) must be > stage {i - 1} max_step ({stages[i - 1]['max_step']})"
            )

    if stages[-1]["max_step"] != cfg.trainer.steps:
        raise ValueError(
            f"Final stage max_step ({stages[-1]['max_step']}) must equal total steps ({cfg.trainer.steps})"
        )

    return stages


def get_current_stage_idx(step, stages):
    """
    Determine which stage we're in based on current step.

    Args:
        step: Current training step
        stages: List of stage configs from parse_training_stages()

    Returns:
        stage_idx: Index of current stage (0-indexed)
    """
    if stages is None:
        return 0

    for idx, stage in enumerate(stages):
        if step < stage["max_step"]:
            return idx
    return len(stages) - 1


def promote_trainable_to_fp32(weights, training_stages):
    """Keep master weights in FP32 for every leaf that trains in any stage."""
    patterns = set()
    for st in training_stages or []:
        for p in st.get("trainable_params") or []:
            patterns.add(p)
    if not patterns:
        print("[promote_fp32] no training_stages / trainable_params found; skipping")
        return weights

    if "all" in patterns:
        compiled = None  # match everything trainable
    else:
        compiled = [re.compile(p) for p in patterns]

    promoted = []  # (dotted_key, shape, dtype_before)

    def cast_fn(path, x):
        key = ".".join(str(getattr(p, "key", p)) for p in path)
        matched = (compiled is None) or any(p.search(key) for p in compiled)
        if not matched:
            return x
        # Idempotent: only promote bf16 leaves. Already-fp32 or int leaves pass through.
        if getattr(x, "dtype", None) == jnp.bfloat16:
            promoted.append((key, tuple(x.shape), "bfloat16"))
            return x.astype(jnp.float32)
        return x

    weights = jax.tree_util.tree_map_with_path(cast_fn, weights)

    print(f"\n[promote_fp32] promoted {len(promoted)} leaves bf16 -> fp32:")
    total_elems = 0
    large_warn_thresh = int(os.environ.get("PROMOTE_FP32_LARGE_LEAF_WARN", 500_000_000))
    for key, shape, _ in sorted(promoted):
        elems = 1
        for d in shape:
            elems *= d
        total_elems += elems
        print(f"  {key:<60}  shape={list(shape)}  elems={elems}")
        if elems > large_warn_thresh:
            gb_fp32 = elems * 4 / 1e9
            print(
                f"  [WARN] {key} is large ({elems} elems, {gb_fp32:.1f} GB fp32). "
                f"Adam mu+nu double that. Raise PROMOTE_FP32_LARGE_LEAF_WARN if intentional."
            )
    print(
        f"[promote_fp32] total promoted params: {total_elems} ({total_elems * 4 / 1e9:.2f} GB fp32; "
        f"+{total_elems * 2 / 1e9:.2f} GB vs bf16). Plus 2x for Adam mu+nu.\n"
    )

    return weights


def parameter_group(key: str) -> str | None:
    """Classify retrieval projections before the reader or encoder that contains them."""
    if "retrieval_" in key:
        return "retrieval"
    if "embed_model" in key:
        return "embed"
    if "main_model" in key:
        return "main"
    return None


def setup_optimizer_for_stage(cfg, model, stage_config, all_stages=None):
    """Preserve the optimizer tree across stages by scaling updates per leaf."""
    params = model.weights
    trainable_patterns = stage_config["trainable_params"]
    duration = stage_config["max_step"]
    if all_stages:
        index = all_stages.index(stage_config)
        if index:
            duration -= all_stages[index - 1]["max_step"]
    warmup = int(stage_config["warmup_steps"])
    lr_by_group = cfg.trainer.learning_rates
    peak_retrieval = float(lr_by_group["retrieval"])

    def _build_schedule(peak):
        schedule = stage_config.get("lr_schedule", "constant")
        if schedule == "cosine":
            # Match the original Optax horizon, which already subtracts warmup once.
            return optax.warmup_cosine_decay_schedule(
                init_value=1e-8,
                peak_value=peak,
                warmup_steps=warmup,
                decay_steps=max(1, duration - warmup),
                end_value=stage_config.get("min_lr", 0.0),
            )
        if schedule != "constant":
            raise ValueError(f"Unsupported learning rate schedule {schedule}")
        return optax.join_schedules(
            [optax.linear_schedule(1e-8, peak, warmup), optax.constant_schedule(peak)],
            [warmup],
        )

    patterns = [re.compile(p) for p in trainable_patterns]
    mask = jax.tree_util.tree_map_with_path(
        lambda path, _: not any(p.search(path[0].key) for p in patterns), params
    )
    # Scale each group relative to the retrieval schedule.
    base_lr = _build_schedule(peak_retrieval)
    ratios_by_group = {
        "retrieval": 1.0,
        "embed": float(lr_by_group.get("embed", peak_retrieval)) / peak_retrieval,
        "main": float(lr_by_group.get("main", peak_retrieval)) / peak_retrieval,
        "frozen": 0.0,
    }
    group_counts = {"retrieval": 0, "embed": 0, "main": 0, "frozen": 0}

    def _joint_ratio(path, param, is_frozen):
        key = ".".join(str(getattr(p, "key", p)) for p in path)
        grp = "frozen" if is_frozen else parameter_group(key)
        if grp is None:
            raise RuntimeError(f"Unrecognized trainable parameter {key!r}")
        group_counts[grp] += 1
        return jnp.asarray(ratios_by_group[grp], dtype=jnp.float32)

    ratio_tree = jax.tree_util.tree_map_with_path(_joint_ratio, params, mask)
    print("\n[optimizer] per-group param counts:")
    for grp in list(group_counts.keys()):
        rate = ratios_by_group[grp] * peak_retrieval
        print(f"  {grp:8s}: {group_counts[grp]} leaves  (peak LR = {rate:.3e})")
    total_trainable = sum(c for g, c in group_counts.items() if g != "frozen")
    if total_trainable == 0:
        raise RuntimeError(
            "[optimizer] no trainable leaves in ANY group — stage config or group patterns are broken."
        )
    for grp in lr_by_group:
        if group_counts.get(grp, 0) == 0:
            print(
                f"[optimizer] note: group {grp!r} has 0 trainable leaves "
                f"this stage (its LR is inert until a later stage unlocks it)."
            )

    # Custom scale_by_tree — a stateless transform that multiplies each
    # update leaf by the corresponding ratio_tree leaf. Kept private so the
    # ratio_tree closes over the current stage's mask.
    def _scale_by_tree(ratio_pytree):
        def init_fn(_):
            return optax.EmptyState()

        def update_fn(updates, state, params=None):
            del params
            scaled = jax.tree_util.tree_map(
                lambda u, r: u * r,
                updates,
                ratio_pytree,
            )
            return scaled, state

        return optax.GradientTransformation(init_fn, update_fn)

    inner = optax.adamw(
        learning_rate=base_lr,
        weight_decay=cfg.trainer.weight_decay,
        b1=cfg.trainer.get("adam_b1", 0.9),
        b2=cfg.trainer.get("adam_b2", 0.999),
        mu_dtype=jnp.bfloat16,
    )
    optimizer = optax.chain(
        optax.clip_by_global_norm(cfg.trainer.clip_grad_norm),
        inner,
        _scale_by_tree(ratio_tree),
    )
    return optimizer, model, base_lr


def setup_optimizer(cfg, model):
    return setup_optimizer_for_stage(cfg, model, cfg.trainer.training_stages[0])
