"""Exact retrieval for the ReLay vLLM reader.

BF16 banks use top-64 search and optional fused reads. The INT8 diagnostic
uses a BF16 key copy for search and the original bank for reranking.
"""

import math
import time

import torch

DIRECT_ARMS = ("exact-direct", "exact-tiled-direct")
TILED_ARMS = ("exact-tiled", "exact-tiled-direct")
FUSED_ARMS = ("exact-fused", "exact-tiled", *DIRECT_ARMS)


def dense_search(query, keys, backend):
    if backend in DIRECT_ARMS:
        # No int32 round-trip or concatenation on the usual single chunk.
        chunk = max(1, min(1024, (3 << 29) // (4 * len(keys))))
        parts = [(part @ keys.T).topk(64, dim=-1).indices for part in query.split(chunk)]
        return parts[0] if len(parts) == 1 else torch.cat(parts)
    # Same BF16 GEMM scoring as the historical exact arm. Every local top64
    # is merged globally by the existing production retrieval operation.
    chunk = max(1, min(1024, (3 << 29) // (4 * len(keys))))
    return torch.cat(
        [(part @ keys.T).topk(64, dim=-1).indices.to(torch.int32) for part in query.split(chunk)]
    )


def fused_read(q, bank_k, bank_v, top_k, bank):
    """BF16 exact search with the reader's TP score exchange and FP32 output."""
    from .kernels import weighted_sum64

    direct = getattr(bank, "backend", None) in DIRECT_ARMS
    if direct:
        from .kernels import ordered_sum64, rerank64

    if top_k != 64 or bank_k.shape[0] < 64 or bank_v.dtype != torch.bfloat16:
        raise ValueError("Fused exact retrieval requires 64 or more BF16 slots per shard and top_k=64")
    scale = 1.0 / math.sqrt(q.shape[-1]) / bank.softmax_temperature
    group = getattr(bank, "group", None)
    distributed = group is not None and group.world_size > 1
    counters = getattr(bank, "audit_counts", None)
    outs = []
    for part in q.split(512):
        ids = bank.search(part)
        # Preserve the reader's BF16 bmm and local ordering. Changing the FP32
        # reduction tree can round a cutoff score to the adjacent BF16 value.
        selected = bank_k.index_select(0, ids.reshape(-1)).view(len(ids), 64, -1) if direct else bank_k[ids]
        dots = torch.bmm(selected, part.unsqueeze(-1)).squeeze(-1)
        del selected
        if direct:
            scores, ids = rerank64(dots, ids, scale)
        else:
            scores, order = (dots.float() * scale).topk(64, dim=-1)
            ids = ids.gather(-1, order)
        if distributed:
            all_scores = group.all_gather(scores, dim=-1)
            scores, positions = all_scores.topk(64, dim=-1)
            weights = torch.zeros_like(all_scores).scatter(-1, positions, scores.softmax(-1))
            probs = weights.narrow(-1, group.rank_in_group * 64, 64)
        else:
            probs = scores.softmax(-1)
        if direct:
            if counters is not None:
                counters["rerank"].add_(1)
            read = ordered_sum64(
                bank_v, ids, probs, verified_rows=getattr(bank, "verified_rows", None), counters=counters
            )
        else:
            read = weighted_sum64(bank_v, ids, probs)
        outs.append(group.all_reduce(read) if distributed else read)
    return outs[0] if len(outs) == 1 else torch.cat(outs)


def initialize(bank, keys, key_scale, candidates):
    start = time.perf_counter()
    bank.n, bank.dim = keys.shape
    bank.candidates = min(candidates, bank.n)
    bank.backend = "dense_exact"
    bank.exact_search = True
    bank.quantized = False
    bank.norm_dims = 0
    bank.search_scale = torch.zeros((), device=keys.device)  # Not used by dense search.
    bank.dataset = torch.empty(keys.shape, dtype=torch.bfloat16, device=keys.device)
    for i in range(0, bank.n, 8192):
        rows = keys[i : i + 8192].float()
        if key_scale is not None:
            rows = rows * key_scale[i : i + 8192]
        bank.dataset[i : i + len(rows)] = rows.to(torch.bfloat16)
    del rows
    torch.cuda.synchronize()
    bank.build_s = time.perf_counter() - start


def search(bank, q):
    assert q.dtype == torch.bfloat16, "Diagnostic expects the exported BF16 reader"
    outputs = []
    # At 100M/TP8, 16 query rows require about 1 GiB of temporary FP32 scores.
    for part in q.split(16):
        scores = torch.mm(part, bank.dataset.T, out_dtype=torch.float32)
        outputs.append(scores.topk(bank.candidates, dim=-1).indices.to(torch.int32))
        del scores
    return torch.cat(outputs)
