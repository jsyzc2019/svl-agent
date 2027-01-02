"""Exact chunk-content cache: quantize once, preserve duplicate slots through recipes.
No gold-dependent chunk selection. A recipe reproduces every 256/196 window in order.
"""

import json
import os
from pathlib import Path

import numpy as np


def load_recipe(model, path):
    import torch

    r = json.loads(Path(path).read_text())
    if "chunk_ids" not in r:
        raise ValueError("Expected a chunk cache recipe with chunk_ids and lengths")
    cache = Path(r["cache"])
    m = json.loads((cache / "meta.json").read_text())
    ids = np.asarray(r["chunk_ids"])
    ends = np.cumsum(r["lengths"])
    starts = np.r_[0, ends[:-1]]
    # Map only committed chunks referenced by this immutable recipe. A single
    # encoder may append another question while GPU readers load older recipes.
    committed_extent = int(ids.max()) + 1
    for b in model.retrieval_blocks():
        assert b.bank_int8 and b.cagra is None
        lo = b.bank_start if b.bank_group is not None else 0
        n = b.capacity
        persistent = os.environ.get("RELAY_PERSISTENT_BANKS") == "1"
        if persistent:
            rank = b.bank_group.rank_in_group if b.bank_group is not None else 0
            world = b.bank_group.world_size if b.bank_group is not None else 1
            lo = int(ends[-1]) * rank // world
            n = int(ends[-1]) * (rank + 1) // world - lo
            assert 0 < n <= b.capacity
            b.bank_start = lo
            b.bank_active_slots = n
            b.bank_n.fill_(n)
        for kind, dim in [("k", m["kdim"]), ("v", m["vdim"])]:
            data = np.memmap(
                cache / f"{kind}.bin",
                dtype=np.int8,
                mode="r",
                shape=(committed_extent, 256, dim),
            )
            scales = np.memmap(
                cache / f"{kind}_scale.bin",
                dtype=np.float32,
                mode="r",
                shape=(committed_extent, 256, 1),
            )
            device = b.retrieval_q_proj.device
            target = torch.empty((b.capacity if persistent else n, dim), dtype=torch.int8, device=device)
            scale = torch.empty((len(target), 1), dtype=torch.float32, device=device)
            for offset in range(0, n, 8192):
                positions = np.arange(lo + offset, lo + min(offset + 8192, n))
                ci = np.searchsorted(ends, positions, side="right")
                ti = positions - starts[ci]
                cached = ids[ci]
                target[offset : offset + len(positions)].copy_(torch.from_numpy(data[cached, ti]))
                scale[offset : offset + len(positions)].copy_(torch.from_numpy(scales[cached, ti]))
            if persistent:
                getattr(b, "bank_" + kind).data = target
                name = "bank_" + kind + "_scale"
                if hasattr(b, name):
                    getattr(b, name).data = scale
                else:
                    b.register_buffer(name, scale, persistent=False)
            else:
                setattr(b, "bank_" + kind, target)
                b.register_buffer("bank_" + kind + "_scale", scale, persistent=False)
            del target, scale
            if kind == "k":
                b.build_cagra()
        b.cagra.key_scale = b.bank_k_scale
        b.cagra.value_scale = b.bank_v_scale
