"""Optional instrumentation for kernel and checkpoint comparisons."""

import hashlib
import os
import time
from functools import wraps

import torch

from .exact import DIRECT_ARMS


def profile_bank_loading(original):
    """Only synchronize and time bank loading during a profiling run."""
    probe = (
        os.environ.get("RELAY_VERIFY") == "1" and os.environ.get("RELAY_BACKEND") in DIRECT_ARMS
    )
    if not probe and os.environ.get("RELAY_TIME_BANK_SETUP") != "1":
        return original

    @wraps(original)
    def timed_load(self, keys, values):
        torch.cuda.synchronize()
        started = time.perf_counter()
        result = original(self, keys, values)
        if probe:
            from .kernels import verify_reduction

            self.cagra.verified_rows = verify_reduction(
                self.bank_k, self.bank_v, self.bank_group.rank_in_group
            )
        torch.cuda.synchronize()
        self.bank_setup_s = time.perf_counter() - started
        self.bank_nonindex_setup_s = self.bank_setup_s - self.cagra.build_s
        assert self.bank_nonindex_setup_s >= 0
        return result

    return timed_load


def inspect_worker(worker):
    blocks = []
    for block in worker.get_model().retrieval_blocks():
        bank = block.cagra
        row = dict(
            trained=bool(getattr(worker.get_model(), "retrieval_weights_loaded", False)),
            layer=block.layer_idx,
            slots=block.capacity,
            start=block.bank_start,
            bank_key_dtype=str(block.bank_k.dtype),
            bank_value_dtype=str(block.bank_v.dtype),
            backend=bank.backend,
            verified_ordered_rows=getattr(bank, "verified_rows", None),
            dataset_dtype=str(bank.dataset.dtype),
            build_s=bank.build_s,
            storage=bank.memory_bytes(),
            bank_key_bytes=block.bank_k.numel() * block.bank_k.element_size(),
            bank_value_bytes=block.bank_v.numel() * block.bank_v.element_size(),
            bank_scale_bytes=sum(
                getattr(block, name).numel() * getattr(block, name).element_size()
                for name in ("bank_k_scale", "bank_v_scale")
                if hasattr(block, name)
            ),
            bank_setup_s=getattr(block, "bank_setup_s", None),
            bank_nonindex_setup_s=getattr(block, "bank_nonindex_setup_s", None),
            retrieval_temperature=bank.softmax_temperature,
            build_key_offload=getattr(bank, "build_key_offload", False),
            keys_roundtrip_exact=getattr(bank, "keys_roundtrip_exact", None),
            key_offload_s=getattr(bank, "key_offload_s", None),
            key_restore_s=getattr(bank, "key_restore_s", None),
        )
        if os.environ.get("RELAY_VERIFY") == "1":
            hashes = {}
            for name in (
                "retrieval_q_proj",
                "retrieval_o_proj",
                "retrieval_q_norm",
                "retrieval_k_norm",
                "retrieval_layernorm",
            ):
                # The reader stores the output projection transposed in FP32.
                t = block.retrieval_o_proj_f32.T if name == "retrieval_o_proj" else getattr(block, name)
                raw = t.detach().to(device="cpu", dtype=torch.bfloat16).contiguous().view(torch.uint8)
                hashes[name] = hashlib.sha256(raw.numpy()).hexdigest()
            row["reader_sha256"] = hashes
        if bank.backend == "cagra":
            row["search"] = dict(
                algo="multi_cta",
                itopk=bank.params.itopk_size,
                width=bank.params.search_width,
                team=bank.params.team_size,
                random_samplings=bank.params.num_random_samplings,
                candidates=bank.candidates,
                norm_dims=bank.norm_dims,
                max_iterations=bank.params.max_iterations,
                graph_degree=bank.index.graph_degree,
            )
        blocks.append(row)
    return dict(blocks=blocks, torch_peak_allocated=torch.cuda.max_memory_allocated())


def start_audit(worker):
    """Install a read-only observer after graph capture, outside the timed process."""
    model = worker.get_model()
    bank = model.retrieval_blocks()[0].cagra
    if bank.audit_counts is None:
        raise RuntimeError("Reinstall the isolated runtime and restart with retrieval auditing enabled")
    torch.cuda.synchronize()
    with torch.inference_mode():
        for counter in bank.audit_counts.values():
            counter.zero_()
    torch.cuda.synchronize()
    bank.logit_hashes = []

    def record(_module, _inputs, output):
        if output is None:
            return
        if output.ndim != 2 or output.shape != (1, model.config.vocab_size):
            raise RuntimeError(f"Expected one full-vocabulary logits row, received {tuple(output.shape)}")
        logits = output.detach().contiguous().cpu()
        if not torch.isfinite(logits).all():
            raise RuntimeError("Nonfinite model logits")
        raw = logits.view(torch.uint8).numpy()
        bank.logit_hashes.append((str(logits.dtype), hashlib.sha256(raw).hexdigest()))

    bank.logit_handle = model.logits_processor.register_forward_hook(record)


def finish_audit(worker):
    bank = worker.get_model().retrieval_blocks()[0].cagra
    bank.logit_handle.remove()
    return {
        "rank": bank.group.rank_in_group,
        "counts": {name: counter.item() for name, counter in bank.audit_counts.items()},
        "logits": bank.logit_hashes,
    }
