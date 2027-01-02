"""Local RL overlays and trusted, checksum-verified optimizer sidecars."""

from pathlib import Path
import re

import numpy as np

from utils.artifacts.checkpoint_names import source_keys


def overlay_sources(names):
    """Map active parameters to NPZ entries, excluding the step and two retired leaves."""
    return {
        key: source
        for key, source in source_keys(names).items()
        if key != "step"
        and not re.fullmatch(r"main_model\.layers\.\d+\.(?:retrieval_o_norm|retrieval_layer_scale)", key)
    }


def save_lora(path, trainable, step):
    import jax

    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        step=step,
        **{k: np.asarray(jax.device_get(v)) for k, v in trainable.items()},
    )


def save_training_state(path, opt_state, key, opt_steps, cursor, step):
    """Trusted local checkpoint sidecar; banks are reconstructed from saved encoder weights."""
    import jax
    import pickle, hashlib, os, json

    path = Path(path)
    target = path.with_suffix(".state.pkl")
    tmp = target.with_suffix(".tmp")
    payload = dict(
        opt_state=jax.device_get(opt_state),
        key=np.asarray(key),
        opt_steps=opt_steps,
        cursor=dict(cursor),
        step=step,
    )
    with tmp.open("wb") as f:
        pickle.dump(payload, f, protocol=5)
    os.replace(tmp, target)
    with path.open("rb") as f:
        params_sha = hashlib.file_digest(f, "sha256").hexdigest()
    with target.open("rb") as f:
        state_sha = hashlib.file_digest(f, "sha256").hexdigest()
    meta = dict(step=step, parameters_sha256=params_sha, state_sha256=state_sha)
    path.with_suffix(".state.json").write_text(json.dumps(meta, indent=2) + "\n")


def restore_training_state(path, template):
    import jax
    from optax import ScaleByAdamState
    from jax.sharding import PartitionSpec as P
    import pickle, hashlib, json

    path = Path(path)
    target = path.with_suffix(".state.pkl")
    meta = json.loads(path.with_suffix(".state.json").read_text())
    for file, key in ((path, "parameters_sha256"), (target, "state_sha256")):
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != meta[key]:
                raise ValueError(f"Checkpoint checksum mismatch: {file}")
    with target.open("rb") as f:
        state = pickle.load(f)
    if state["step"] != meta["step"]:
        raise ValueError("Inconsistent checkpoint steps")

    # Adam moments use the same flat names as the trained parameters.
    def migrate_moments(saved):
        if not isinstance(saved, ScaleByAdamState):
            return saved

        def active(moment):
            return {k: moment[source] for k, source in overlay_sources(moment).items()}

        return saved._replace(mu=active(saved.mu), nu=active(saved.nu))

    state["opt_state"] = jax.tree.map(
        migrate_moments, state["opt_state"], is_leaf=lambda x: isinstance(x, ScaleByAdamState)
    )
    state["opt_state"] = jax.tree.map(
        lambda x, t: jax.device_put(x, t.sharding) if isinstance(t, jax.Array) else x,
        state["opt_state"],
        template,
    )
    state["key"] = jax.device_put(state["key"], P())
    return state
