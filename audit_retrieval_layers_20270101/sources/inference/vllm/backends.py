"""Retrieval backends and optional profiling for each vLLM worker.

The fused variants use the same BF16 bank and TP score exchange as exact.
The tiled search targets single-token decode with four query heads.
"""

import os
import time

import torch

from .cagra import _BANKS, CagraBank, _cview
from .exact import FUSED_ARMS, TILED_ARMS, dense_search


def cagra_settings(profile="selected"):
    assert profile in ("selected", "multihop", "multihop_int8")
    return dict(
        algo="multi_cta",
        itopk=2048 if profile == "selected" else 256,
        width=4 if profile == "selected" else 14,
        team=16,
        random_samplings=180 if profile == "selected" else 1,
        candidates=256,
        norm_dims=128,
        max_iterations=0,
        graph_degree=64,
    )


class SearchBank(CagraBank):
    """Select exact or CAGRA search for one worker, before graph capture."""

    def __init__(self, keys, **kwargs):
        backend = os.environ.get("RELAY_BACKEND")
        if backend is None:
            # The fixed BEAM protocol supplies the native CAGRA settings directly.
            super().__init__(keys, **kwargs)
            return
        if backend not in ("exact", "cagra", *FUSED_ARMS):
            raise ValueError(f"Unknown ReLay search backend: {backend}")
        profile = os.environ.get("RELAY_CAGRA_PROFILE", "selected")
        self.relay_profile = (backend, profile)
        settings = cagra_settings(profile)
        direct_int8 = os.environ.get("RELAY_CAGRA_DIRECT_INT8") == "1"
        assert keys.dtype in (torch.bfloat16, torch.int8)
        assert (kwargs.get("key_scale") is not None) == (keys.dtype == torch.int8)
        started = time.perf_counter()
        if backend != "cagra":
            assert keys.dtype == torch.bfloat16
            self.n, self.dim = keys.shape
            # Device-side increments are replayed by CUDA graphs. Python call
            # counts would only see tracing. Timing runs omit all audit ops.
            self.audit_counts = None
            if os.environ.get("RELAY_AUDIT") == "1":
                self.audit_counts = {
                    label: torch.zeros((), device=keys.device, dtype=torch.long)
                    for label in (
                        "prefill",
                        "decode",
                        "segments",
                        "single_token_segments",
                        "tiled",
                        "rerank",
                        "ordered",
                        "einsum",
                    )
                }
            self.dataset = keys  # Alias: no additional bank-sized allocation.
            self.candidates = 64
            self.backend = "dense_exact" if backend == "exact" else backend
            self.quantized = False
            self.norm_dims = 0
            self.build_s = 0.0
            self.handle = len(_BANKS)
            _BANKS[self.handle] = self
            return

        import cupy as cp
        from cuvs.neighbors import cagra

        build = cagra.build
        retained = {}

        def fp16_graph_int8_dataset(params, dataset, **build_kwargs):
            # Build graph topology in FP16, then attach the SAME edges to INT8
            # coordinates. Building the graph directly in INT8 changes the arm.
            fp16_index = build(params, dataset, **build_kwargs)
            data = self.dataset
            assert data.dtype == torch.float16 and self.norm_dims == 128
            scale = torch.stack(
                [data[i : i + 8192].abs().max().float() for i in range(0, len(data), 8192)]
            ).max()
            group = kwargs.get("group")
            if group is not None and group.world_size > 1:
                torch.distributed.all_reduce(
                    scale,
                    op=torch.distributed.ReduceOp.MAX,
                    group=group.device_group,
                )
            scale = scale.clamp_min(1e-12) / 127
            quantized = torch.empty_like(data, dtype=torch.int8)
            for i in range(0, len(data), 8192):
                quantized[i : i + 8192] = (
                    (data[i : i + 8192].float() / scale).round().clamp(-127, 127).to(torch.int8)
                )
            # Own the graph view independently of the temporary FP16 index.
            graph = cp.asarray(fp16_index.graph).copy()
            index = cagra.from_graph(
                graph,
                _cview(quantized, cp.int8),
                resources=build_kwargs["resources"],
            )
            assert bool(cp.all(cp.asarray(index.graph) == graph).item())
            retained.update(dataset=quantized, scale=scale, graph=graph)
            return index

        # The multihop Table 3 path retains FP16 search data. The INT8 control
        # changes only the search budget relative to the original sweep.
        if profile != "multihop" and not direct_int8:
            kwargs["index_builder"] = fp16_graph_int8_dataset
        super().__init__(keys, **kwargs)
        if retained:
            self.dataset = retained["dataset"]
            self.search_scale = retained["scale"]
            self.graph_owner = retained["graph"]
            self.quantized = True
        self.backend = "cagra"
        self.params = cagra.SearchParams(
            algo=settings["algo"],
            itopk_size=settings["itopk"],
            search_width=settings["width"],
            team_size=settings["team"],
            num_random_samplings=settings["random_samplings"],
            min_iterations=0,
            max_iterations=0,
        )
        self.candidates = 256
        torch.cuda.synchronize()
        self.build_s = time.perf_counter() - started
        torch.cuda.empty_cache()

    def search(self, query):
        if self.backend == "cagra" or getattr(self, "exact_search", False):
            return super().search(query)
        backend = self.relay_profile[0]
        if backend in TILED_ARMS and len(query) <= 4:
            if self.audit_counts is not None:
                self.audit_counts["tiled"].add_(1)
            from .kernels import exact_top64

            return exact_top64(query, self.dataset)
        return dense_search(query, self.dataset, backend)

    def memory_bytes(self):
        if not hasattr(self, "relay_profile"):
            return super().memory_bytes()
        if self.backend != "cagra":
            return {"extra_search_dataset_bytes": 0}
        if not self.quantized:
            return {
                "dataset_fp16": self.dataset.numel() * self.dataset.element_size(),
                "index_graph_bytes": self.n * self.index.graph_degree * 4,
            }
        if not hasattr(self, "graph_owner"):
            return {
                "dataset_int8": self.dataset.numel() * self.dataset.element_size(),
                "index_graph_bytes": self.n * self.index.graph_degree * 4,
            }
        return {
            "dataset_int8": self.dataset.numel() * self.dataset.element_size(),
            "retained_graph_view_bytes": int(self.graph_owner.nbytes),
        }
