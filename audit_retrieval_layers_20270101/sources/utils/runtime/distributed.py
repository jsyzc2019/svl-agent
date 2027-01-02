"""JAX mesh discovery and multi-host initialization."""

import os
import jax


def is_jax_mesh_active():
    """Return True if a JAX device mesh context is currently active."""
    try:
        mesh = jax.sharding.get_abstract_mesh()
        return mesh is not None and len(mesh.shape) > 0
    except Exception:
        return False


# Port for the jax.distributed coordinator on a multi-host GCE slice. 8476 is JAX's own default
# for TPU clusters; it only has to be free and identical across the slice's workers.
_JAX_COORDINATOR_PORT = int(os.environ.get("JAX_COORDINATOR_PORT", "8476"))


def _gce_instance_attribute(name):
    """One `instance/attributes/<name>` value from GCE metadata, or None if absent/unreachable."""
    import urllib.request

    try:
        req = urllib.request.Request(
            f"http://metadata.google.internal/computeMetadata/v1/instance/attributes/{name}",
            headers={"Metadata-Flavor": "Google"},
        )
        return urllib.request.urlopen(req, timeout=2).read().decode().strip()
    except Exception:
        return None


def _tpu_worker_endpoints():
    """`worker-network-endpoints` from GCE metadata, or None if absent/unreachable."""
    return _gce_instance_attribute("worker-network-endpoints")


def init_jax_distributed():
    """Handle single-host jobs and bare TPU hostnames before JAX auto-detection."""
    if os.environ.get("JAX_FORCE_SINGLE_HOST") == "1":
        print(
            "[jax] JAX_FORCE_SINGLE_HOST=1: skipping jax.distributed.initialize() "
            "(this slice worker runs standalone)"
        )
        return

    # A single-task Slurm allocation is already one Python process controlling all of the
    # GPUs assigned to that task.  Letting JAX auto-detect Slurm here makes it treat the task
    # as a one-process distributed job and (via SLURM_LOCALID=0) restrict the PJRT client to
    # local device 0.  The resulting run looks multi-GPU from CUDA_VISIBLE_DEVICES but silently
    # puts the entire model and batch on one GPU.  Do not initialize a distributed runtime when
    # there is no second process to coordinate; ordinary single-process JAX then exposes every
    # CUDA device in CUDA_VISIBLE_DEVICES.
    slurm_tasks = os.environ.get("SLURM_NTASKS") or os.environ.get("SLURM_NPROCS")
    slurm_nodes = os.environ.get("SLURM_JOB_NUM_NODES") or os.environ.get("SLURM_NNODES")
    if slurm_tasks == "1" and (slurm_nodes is None or slurm_nodes == "1"):
        print(
            "[jax] single-task Slurm allocation: skipping jax.distributed.initialize() "
            "so one process can use all local devices"
        )
        return

    endpoints = _tpu_worker_endpoints()
    if endpoints is not None and not any(e.count(":") >= 2 for e in endpoints.split(",")):
        workers = [e for e in endpoints.split(",") if e]
        if len(workers) <= 1:
            print(
                f"[jax] GCE-attached TPU (worker-network-endpoints={endpoints!r}); "
                "single host, skipping jax.distributed.initialize()"
            )
            return
        # Multi-host slice. The bare names are GCE instance names, resolvable over the VPC's
        # internal DNS, so worker 0 is a usable coordinator. process_id comes from the metadata
        # key the TPU agent sets per host (agent-worker-number); TPU_WORKER_ID inside `tpu-env`
        # carries the same value if that key is ever absent.
        process_id = _gce_instance_attribute("agent-worker-number")
        if process_id is None:
            raise RuntimeError(
                f"multi-host GCE TPU slice ({len(workers)} workers: {endpoints!r}) but metadata "
                "key 'agent-worker-number' is absent, so this process cannot know its rank. "
                "Set JAX_PROCESS_ID or fix the box image."
            )
        coordinator = f"{workers[0]}:{_JAX_COORDINATOR_PORT}"
        print(
            f"[jax] multi-host GCE TPU slice: {len(workers)} workers, process_id={process_id}, "
            f"coordinator={coordinator} (explicit init — auto-detect cannot parse bare names)"
        )
        jax.distributed.initialize(
            coordinator_address=coordinator,
            num_processes=len(workers),
            process_id=int(process_id),
        )
        return
    jax.distributed.initialize()
