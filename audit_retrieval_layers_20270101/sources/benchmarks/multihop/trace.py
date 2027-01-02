"""Read-only decode diagnostics for a single, eager, in-process retrieval block."""

import hashlib
import math
import statistics
from pathlib import Path

import numpy as np


class DecodeTrace:
    def __init__(self, block, slot_docs):
        self.block = block
        self.bank = block.cagra
        if len(slot_docs) != self.bank.n or block.bank_k.shape[0] != len(slot_docs):
            raise ValueError("Document IDs do not match the loaded bank")
        self.docs = np.asarray(slot_docs)
        self.ids = set(np.unique(self.docs).tolist())
        self.search = self.bank.search
        self.samples = []

    def begin(self, prompt_length, gold_ids, collect):
        import torch

        if not gold_ids or not set(gold_ids).issubset(self.ids):
            raise ValueError("Missing support document")
        self.skip = prompt_length * self.block.num_heads
        self.collect = collect
        self.mass = []
        self.queries = []
        self.gold = torch.as_tensor(np.isin(self.docs, gold_ids), device=self.block.bank_k.device)
        self.bank.search = self.record

    def record(self, q):
        import torch

        ids = self.search(q)
        skip = min(self.skip, len(q))
        self.skip -= skip
        if skip < len(q):
            query = q[skip:]
            shortlist = ids[skip:].long()
            valid = (shortlist >= 0) & (shortlist < self.bank.n)
            safe = shortlist.clamp(0, self.bank.n - 1)
            # Mirror the reader's BF16 rerank and preserve the original search output.
            dots = torch.bmm(self.block.bank_k[safe], query.unsqueeze(-1)).squeeze(-1).float()
            scores = dots * (1 / math.sqrt(query.shape[1]) / self.bank.softmax_temperature)
            topk, which = scores.masked_fill(~valid, float("-inf")).topk(self.block.top_k, dim=-1)
            selected = safe.gather(-1, which)
            self.mass.append((self.gold[selected] * topk.softmax(-1)).sum(-1))
            if self.collect:
                self.queries.append(query.detach().clone())
        return ids

    def finish(self, generated_tokens):
        import torch

        self.bank.search = self.search
        expected = generated_tokens - 1
        if self.skip or not self.mass or sum(t.numel() for t in self.mass) != expected * self.block.num_heads:
            raise ValueError(
                "Decode trace length mismatch. Use one eager request with at least two generated tokens."
            )
        mass = float(torch.cat(self.mass).mean())
        if not math.isfinite(mass):
            raise ValueError("Non-finite attention mass")
        if self.collect:
            self.samples.append(torch.cat(self.queries).reshape(expected, self.block.num_heads, -1).cpu())
        return mass

    def save(self, path, seed):
        import torch

        queries = torch.cat(self.samples)
        if len(queries) < 64:
            raise ValueError("Need at least 64 decode steps for the audit")
        selected = torch.randperm(len(queries), generator=torch.Generator().manual_seed(seed))[:64]
        with path.open("xb") as handle:
            torch.save(
                dict(queries=queries[selected], selected_indices=torch.arange(64), source_indices=selected),
                handle,
            )


def _local_blocks(worker):
    import os

    from benchmarks.multihop import trace

    trace._capture.extend(worker.get_model().retrieval_blocks())
    return os.getpid()


def get_block(engine):
    """Return only the process ID through RPC, keeping GPU weights local."""
    import os

    global _capture
    _capture = []
    try:
        pids = engine.llm.collective_rpc(_local_blocks)
        if list(pids) != [os.getpid()] or len(_capture) != 1:
            raise RuntimeError("Trace requires a single in-process, single-layer model")
        return _capture[0]
    finally:
        _capture = []


def audit(block, original_keys, original_values, query_path):
    import torch

    saved = torch.load(query_path, map_location="cpu", weights_only=True)
    queries = saved["queries"][saved["selected_indices"]].cuda()
    bank = block.cagra
    assert queries.shape == (64, 4, 1024) and block.top_k == 64
    result = dict(
        query_source=str(query_path),
        query_sha256=hashlib.sha256(Path(query_path).read_bytes()).hexdigest(),
        n_steps=64,
        n_head_queries=256,
        timings={},
        reference="Exhaustive FP32 scoring of original BF16 keys, TF32 disabled; final top-64 softmax at T=0.5",
        index_dtype=str(bank.dataset.dtype),
        key_dtype=str(block.bank_k.dtype),
        value_dtype=str(block.bank_v.dtype),
        search_scale=float(bank.search_scale),
        norm_dims=bank.norm_dims,
    )
    with torch.inference_mode():
        static = queries[0].clone()
        for name, fn in {
            "search": lambda: bank.search(static),
            "search_rerank_read": lambda: torch.ops.vllm.retrieval_read_cagra(
                static, block.bank_k, block.bank_v, 64, bank.handle
            ),
        }.items():
            stream = torch.cuda.Stream()
            with torch.cuda.stream(stream):
                for _ in range(10):
                    fn()
            stream.synchronize()
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph, stream=stream):
                output = fn()
            times = []
            for _ in range(5):
                begin, end = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                begin.record()
                for q in queries:
                    static.copy_(q)
                    graph.replay()
                end.record()
                end.synchronize()
                times.append(begin.elapsed_time(end) / len(queries))
            captured = output.clone()
            static.copy_(queries[0])
            graph.replay()
            torch.cuda.synchronize()
            assert not torch.equal(captured, output), "Graph did not respond to changed input"
            assert torch.isfinite(output).all()
            result["timings"][name] = dict(ms_per_step=times, median_ms=statistics.median(times))
            del graph, output
        torch.backends.cuda.matmul.allow_tf32 = False
        ref_keys = original_keys.to(device="cuda", dtype=torch.float32)
        exact_ids, exact_scores, exact_reads = [], [], []
        for q in queries.flatten(0, 1).split(16):
            scores, ids = ((q.float() @ ref_keys.T) / math.sqrt(1024) / 0.5).topk(64, dim=-1)
            vals = original_values[ids.cpu()].cuda().float()
            exact_ids.append(ids)
            exact_scores.append(scores)
            exact_reads.append(torch.einsum("qk,qkv->qv", scores.softmax(-1), vals))
        del ref_keys
        exact_ids, exact_scores, exact_reads = map(torch.cat, (exact_ids, exact_scores, exact_reads))
        shortlists, final_ids, reads = [], [], []
        for q in queries:
            ids = bank.search(q).long()
            assert (ids >= 0).all() and (ids < bank.n).all()
            candidate_keys = block.bank_k[ids]
            if candidate_keys.dtype == torch.int8:
                candidate_keys = (candidate_keys.float() * bank.key_scale[ids]).to(q.dtype)
            scores = torch.bmm(candidate_keys, q.unsqueeze(-1)).squeeze(-1).float() / math.sqrt(1024) / 0.5
            scores, positions = scores.topk(64, dim=-1)
            selected = ids.gather(-1, positions)
            values = block.bank_v[selected].float()
            if block.bank_v.dtype == torch.int8:
                values *= bank.value_scale[selected]
            reads.append(torch.einsum("qk,qkv->qv", scores.softmax(-1), values))
            shortlists.append(ids)
            final_ids.append(selected)
        shortlist, final, reads = map(torch.cat, (shortlists, final_ids, reads))
        covered = (exact_ids[:, :, None] == shortlist[:, None, :]).any(-1)
        matched = (exact_ids[:, :, None] == final[:, None, :]).any(-1)
        result.update(
            shortlist_exact_top64_coverage=covered.float().mean().item(),
            reranked_exact_top64_recall=matched.float().mean().item(),
            worst_head_recall=matched.float().mean(-1).min().item(),
            retained_exact_top64_attention_mass=(matched * exact_scores.softmax(-1)).sum(-1).mean().item(),
            relative_read_l2_error=((reads - exact_reads).norm() / exact_reads.norm()).item(),
        )
        if bank.quantized:
            result["query_component_clip_fraction"] = (
                (queries.float().abs() > 127 * bank.search_scale).float().mean().item()
            )
        result["storage_bytes"] = dict(
            keys=block.bank_k.numel() * block.bank_k.element_size(),
            values=block.bank_v.numel() * block.bank_v.element_size(),
            index_dataset=bank.dataset.numel() * bank.dataset.element_size(),
            scales=sum(
                getattr(bank, n).numel() * getattr(bank, n).element_size()
                for n in ["key_scale", "value_scale"]
                if hasattr(bank, n)
            ),
        )
    return result
