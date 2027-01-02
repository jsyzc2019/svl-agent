"""Reduce CAGRA construction peaks without changing its dataset or parameters."""

import os
import time


def build_with_offloaded_keys(bank, keys, build):
    import torch

    assert keys.is_cuda and not keys.requires_grad
    device = keys.device
    bank.build_memory_stages = []

    def snapshot(stage):
        torch.cuda.synchronize(device)
        free, total = torch.cuda.mem_get_info(device)
        bank.build_memory_stages.append(
            dict(
                stage=stage,
                free_bytes=free,
                total_bytes=total,
                torch_allocated_bytes=torch.cuda.memory_allocated(device),
                torch_reserved_bytes=torch.cuda.memory_reserved(device),
            )
        )

    snapshot("before_key_offload")
    started = time.perf_counter()
    host = keys.cpu()
    # Construction runs before compilation/capture. Preserve the Tensor object
    # shared by the registered buffer and loader, but release its GPU storage.
    keys.data = host
    torch.cuda.empty_cache()
    snapshot("keys_offloaded")
    bank.key_offload_s = time.perf_counter() - started
    index = build()
    bank.resources.sync()
    snapshot("index_built_keys_on_cpu")
    started = time.perf_counter()
    keys.data = host.to(device)
    torch.cuda.synchronize(device)
    bank.key_restore_s = time.perf_counter() - started
    bank.keys_roundtrip_exact = None
    if os.environ.get("RELAY_CAGRA_VERIFY_RESTORED_KEYS") == "1":
        for start in range(0, len(keys), 8192):
            assert torch.equal(keys[start : start + 8192].cpu(), host[start : start + 8192])
        bank.keys_roundtrip_exact = True
    snapshot("keys_restored")
    bank.build_key_offload = True
    return index
