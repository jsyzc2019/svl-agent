"""Orbax checkpoints, run directories and configuration recovery."""

import orbax.checkpoint as ocp
import os
import jax
from hydra.core.hydra_config import HydraConfig
import re

from utils.artifacts.checkpoint_names import normalize_train_config, source_keys


def setup_gcs_credentials():
    """Use application default credentials and an optional project override."""
    if os.getenv("GCS_BUCKET_PROJECT"):
        os.environ["GCLOUD_PROJECT"] = os.environ["GCS_BUCKET_PROJECT"]


def upload_config_to_gcs(cfg, gcs_run_dir: str):
    """Upload .hydra/ directory to {gcs_run_dir}/.hydra/ (process 0 only)."""
    if jax.process_index() != 0:
        return
    from google.cloud import storage

    bucket_name = gcs_run_dir[5:].split("/")[0]
    prefix = gcs_run_dir[5 + len(bucket_name) + 1 :]  # path within bucket
    client = storage.Client(project=os.environ.get("GCLOUD_PROJECT"))
    bucket = client.bucket(bucket_name)
    hydra_dir = os.path.join(HydraConfig.get().runtime.output_dir, ".hydra")
    for filename in os.listdir(hydra_dir):
        local_path = os.path.join(hydra_dir, filename)
        if os.path.isfile(local_path):
            blob_path = f"{prefix}/.hydra/{filename}"
            bucket.blob(blob_path).upload_from_filename(local_path)
    print(f"[0] .hydra/ uploaded to {gcs_run_dir}/.hydra/")


# The timestamp half of a run-dir / run id.
RUN_STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2}$")


def run_dir_name(cfg) -> str:
    """Use the same timestamp for checkpoint and tracking directories on every worker."""
    stamp = cfg.get("trainer", {}).get("run_start_time", None)
    if stamp:
        stamp = str(stamp)
        if not RUN_STAMP_RE.match(stamp):
            raise ValueError(f"trainer.run_start_time must be YYYY-MM-DD-HH-MM-SS, got {stamp!r}")
        return f"{get_run_name(cfg)}-{stamp}"

    # Date/time from the Hydra output dir (outputs/YYYY-MM-DD/HH-MM-SS/...)
    output_dir = HydraConfig.get().runtime.output_dir  # absolute path
    parts = output_dir.replace("\\", "/").split("/")
    try:
        idx = next(i for i, p in enumerate(parts) if p == "outputs")
        date_str, time_str = parts[idx + 1], parts[idx + 2]
    except (StopIteration, IndexError):
        from datetime import datetime

        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H-%M-%S")
    return f"{get_run_name(cfg)}-{date_str}-{time_str}"


def _build_gcs_run_dir(cfg) -> str | None:
    """Returns gs://{bucket}/{run_dir_name(cfg)} if GCS_BUCKET is set."""
    bucket = os.environ.get("GCS_BUCKET")
    if not bucket:
        return None
    return f"gs://{bucket}/{run_dir_name(cfg)}"


def setup_checkpointing(cfg):
    from orbax.checkpoint.checkpoint_manager import MultiprocessingOptions

    resume_from = cfg.trainer.get("resume_from")
    resume_step = None
    resume_from_dir = None
    if resume_from:
        resume_from = str(resume_from)
        # If a step number is embedded at the end of the path (e.g. gs://.../relay_lm/100000),
        # strip it to get the CheckpointManager directory and record the step explicitly.
        parts = resume_from.rstrip("/").rsplit("/", 1)
        if len(parts) == 2 and parts[1].isdigit():
            resume_step = int(parts[1])
            resume_from_dir = parts[0]
        else:
            resume_from_dir = resume_from
        if resume_from_dir and not resume_from_dir.startswith("gs://"):
            resume_from_dir = os.path.abspath(resume_from_dir)

    gcs_run_dir = _build_gcs_run_dir(cfg)
    if gcs_run_dir:
        upload_config_to_gcs(cfg, gcs_run_dir)
        checkpoint_dir = f"{gcs_run_dir}/{cfg.model.name}"
    else:
        checkpoint_dir = os.path.abspath(os.path.join(HydraConfig.get().runtime.output_dir, cfg.model.name))

    options = ocp.CheckpointManagerOptions(
        max_to_keep=cfg.trainer.get("max_to_keep", 4),
        save_interval_steps=cfg.trainer.checkpoint_interval,
        multiprocessing_options=MultiprocessingOptions(primary_host=0),
    )
    checkpoint_manager = ocp.CheckpointManager(
        checkpoint_dir,
        ocp.StandardCheckpointer(),
        options=options,
    )
    return checkpoint_manager, resume_step, resume_from_dir


def _rename_parameters(tree, names):
    """Rename flat parameter maps in weights and optimizer moments without copying arrays."""
    if not names:
        return tree

    def parameter_map(value):
        return isinstance(value, dict) and any(key in names for key in value)

    def rename(value):
        if parameter_map(value):
            return {names.get(key, key): leaf for key, leaf in value.items()}
        return value

    return jax.tree.map(rename, tree, is_leaf=parameter_map)


def _restore_state(manager, step, template):
    """Match the target names to the saved tree before Orbax selects partial leaves."""
    # The original composite layout uses "state" alongside "data_iter".
    # A default-item manager cannot inspect or restore that layout directly.
    root = manager.directory / str(step)
    composite = (root / "state").exists() and not (root / "default").exists()
    with ocp.PyTreeCheckpointer() as checkpointer:
        if composite:
            metadata = checkpointer.metadata(root / "state").item_metadata
        else:
            metadata = manager.metadata(step).item_metadata
        names = source_keys(metadata["weights"])
        stored = {key: source for key, source in names.items() if key != source}
        target = _rename_parameters(template, stored)
        # The release may have been trained with a different accelerator topology.
        args = ocp.args.PyTreeRestore(
            item=target,
            restore_args=ocp.checkpoint_utils.construct_restore_args(target),
            partial_restore=True,
        )
        if composite:
            restored = checkpointer.restore(root / "state", args=args)
        else:
            try:
                restored = manager.restore(step, args=args)
            except (TypeError, ValueError):
                # A manager registered for StandardRestore may reject PyTreeRestore.
                restored = checkpointer.restore(root / "default", args=args)
    return _rename_parameters(restored, {source: key for key, source in stored.items()})


def load_checkpoint(
    checkpoint_manager,
    model,
    opt_state,
    return_stage_idx=False,
    resume_step=None,
    resume_from_dir=None,
):
    step = 0
    stage_idx = 0
    load_manager = checkpoint_manager
    if resume_from_dir is not None:
        from orbax.checkpoint.checkpoint_manager import MultiprocessingOptions

        load_options = ocp.CheckpointManagerOptions(
            multiprocessing_options=MultiprocessingOptions(primary_host=0),
        )
        load_manager = ocp.CheckpointManager(
            resume_from_dir,
            ocp.StandardCheckpointer(),
            options=load_options,
        )
    ckpt_step = resume_step if resume_step is not None else load_manager.latest_step()
    if ckpt_step is not None:

        def restore_and_reshard(r, a):
            # Fall back to initialized value for missing/None leaves.
            val = a if r is None else r
            if hasattr(val, "dtype") and hasattr(a, "dtype") and val.dtype != a.dtype:
                val = val.astype(a.dtype)
            # Re-apply the sharding from the initialized array so TP einsums work.
            if hasattr(a, "sharding"):
                return jax.device_put(val, a.sharding)
            return val

        # A step-specific warm start keeps the new optimizer. A directory resumes training.
        template = {"weights": model.weights}
        if resume_step is None:
            template.update(opt_state=opt_state, stage_idx=0)
        restored = _restore_state(load_manager, ckpt_step, template)
        model.weights = jax.tree_util.tree_map(
            restore_and_reshard, restored["weights"], model.weights, is_leaf=lambda x: x is None
        )
        if resume_step is None:
            opt_state = jax.tree_util.tree_map(
                restore_and_reshard,
                restored["opt_state"],
                opt_state,
                is_leaf=lambda x: x is None,
            )
            stage_idx = restored.get("stage_idx", 0)
            step = ckpt_step

    if return_stage_idx:
        return step, opt_state, stage_idx
    return step, opt_state


def load_inference_checkpoint(checkpoint_manager, model, step=None):
    if step is None:
        step = checkpoint_manager.latest_step()
    restored = _restore_state(checkpoint_manager, step, {"weights": model.weights})

    # Restore None back to original empty arrays, then put on device
    def restore_none(r, a):
        return a if r is None else r

    model.weights = jax.tree_util.tree_map(
        restore_none, restored["weights"], model.weights, is_leaf=lambda x: x is None
    )

    # Multi-host: orbax restores sharded weights as GLOBAL arrays (not fully addressable),
    # and a bare device_put on those raises "must be a fully addressable array" — they are
    # already placed by the restore. Only put host-side leaves (same guard style as
    # save_checkpoint's unshard below).
    def _put_local(x):
        if hasattr(x, "is_fully_addressable") and not x.is_fully_addressable:
            return x
        return jax.device_put(x)

    model.weights = jax.tree_util.tree_map(_put_local, model.weights)
    return step


def save_checkpoint(checkpoint_manager, model, opt_state, step, stage_idx=0):
    jax.effects_barrier()

    def prune(tree):
        # Orbax cannot save zero-sized arrays; drop them from the pytree.
        # Works on sharded jax arrays too (.size is defined on any Array-like).
        if isinstance(tree, dict):
            return {k: prune(v) for k, v in tree.items() if getattr(v, "size", -1) != 0}
        return jax.tree_util.tree_map(lambda x: None if getattr(x, "size", -1) == 0 else x, tree)

    save_weights = prune(model.weights)
    save_opt_state = prune(opt_state)

    checkpoint_manager.save(
        step,
        args=ocp.args.StandardSave(
            {
                "weights": save_weights,
                "opt_state": save_opt_state,
                "stage_idx": stage_idx,
            }
        ),
    )

    checkpoint_manager.wait_until_finished()
    jax.effects_barrier()

    if not (
        os.path.exists(checkpoint_manager.directory)
        and len(
            [
                d
                for d in os.listdir(checkpoint_manager.directory)
                if os.path.isdir(os.path.join(checkpoint_manager.directory, d))
            ]
        )
        > 0
    ):
        print(
            f"[{jax.process_index()}] Saved step {step} to {checkpoint_manager.directory}",
            flush=True,
        )


def get_run_name(cfg):
    """
    Use the configured run name or identify the model and retrieval budget.
    """
    trainer = cfg.get("trainer", {})

    # Check if run_name or wandb_name is explicitly provided
    custom_run_name = trainer.get("run_name") or trainer.get("wandb_name")
    if custom_run_name:
        return custom_run_name

    model_name = cfg.model.main_model.model_id.replace("/", "-")

    return f"relay_{model_name}_k{cfg.model.retrieval.top_k}"


# A run-dir basename: <run_name>-<YYYY-MM-DD>-<HH-MM-SS>. The name may contain '-', so anchor on
# the fixed-width timestamp at the end.
RUN_DIR_RE = re.compile(r"^(?P<name>.+)-(?P<ts>\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2})$")


def wandb_run_id_from_run_dir(run_dir):
    """Deterministic wandb run id for ONE launch, derived from its run-dir (see run_dir_name).

    Keying on the run-dir rather than the run name is what makes wandb runs and GCS folders 1:1:
    the timestamp makes every launch unique, so re-using a run_name can never append to an older
    run's curve, and an eval box pointed at a dir can compute the id without being told it.

    NOT byte-equal to the dir: wandb ids are length-capped (<=64) and a real dir is longer —
    '<51-char run_name>-<19-char stamp>' is 71 — so the name is slugged to wandb's charset and
    truncated to 40, giving <=60. Uniqueness comes from the timestamp, which is kept in full, so
    truncating the name is safe.

    Accepts a bare basename or a full gs:// path.
    """
    base = str(run_dir).rstrip("/").split("/")[-1]
    m = RUN_DIR_RE.match(base)
    if not m:
        raise ValueError(f"not a run-dir basename ('<run_name>-<YYYY-MM-DD>-<HH-MM-SS>'): {base!r}")
    slug = re.sub(r"[^A-Za-z0-9_-]", "-", m.group("name"))[:40].strip("-")
    return f"{slug}-{m.group('ts')}"


def resolve_wandb_run_id(cfg, run_dir):
    """trainer.wandb_run_id -> the id to pass to wandb.init, or None to let wandb generate one.

    null/absent (default) => None: unchanged legacy behaviour, a fresh auto-id run per launch.
    "auto"                => derived from this launch's run_dir (see wandb_run_id_from_run_dir).
    any other string      => used verbatim. This is the escape hatch for keeping ONE curve across
                             a preemption-resume: a resume mints a NEW run-dir, so "auto" would
                             open a second wandb run — pass the original id to continue the first.
    """
    rid = cfg.get("trainer", {}).get("wandb_run_id", None)
    if rid is None:
        return None
    return wandb_run_id_from_run_dir(run_dir) if rid == "auto" else str(rid)


def resolve_train_cfg(cfg):
    from omegaconf import OmegaConf

    checkpoint_dir = cfg.get("checkpoint_dir")
    if not checkpoint_dir:
        return cfg, None, None

    parts = str(checkpoint_dir).rstrip("/").split("/")
    step = int(parts[-1])
    run_dir = "/".join(parts[:-2])
    train_config_path = f"{run_dir}/.hydra/config.yaml"

    if str(checkpoint_dir).startswith("gs://"):
        import gcsfs

        with gcsfs.GCSFileSystem().open(train_config_path[5:]) as f:
            train_cfg = OmegaConf.load(f)
    else:
        train_cfg = OmegaConf.load(train_config_path)
    return normalize_train_config(train_cfg), str(checkpoint_dir), step
