"""Torch bank builder with the TRAINED ReLay encoder (outside vLLM).

Loads ``encoder.safetensors`` written by ``inference.convert`` (trained Qwen3-Embedding-0.6B tower, retrieval_k_proj,
retrieval_v_proj, retrieval_k_norm) into a bidirectional Qwen3Model and mirrors
``retrieval_layer.network.model.embed_forward``: last hidden state -> retrieval_{k,v}_proj; keys are then
RMS-normalised with retrieval_k_norm (the ``retrieval_k_prenormed`` convention of the vLLM model). One bank slot per
non-pad document token. Document rows are 256-token chunks; padded rows are masked out of attention and out of the bank.

    enc = TrainedBankEncoder(export_dir)                      # export_dir = .../exports/rl300
    keys, values = enc.encode_docs(tok_ids, tok_masks)        # [n_docs,256] int / bool -> bf16 [slots, 1024] (host)
    keys, values = enc.encode_stream(token_ids_1d)            # BEAM/RULER: split a token stream into 256-token chunks
    enc.timings  # {'compile_and_capture_s', 'encode_s', 'tokens'}  (encode_s is what per-query latency should add)
"""

import json
import time
from pathlib import Path

import torch
from safetensors.torch import load_file
from transformers import AutoConfig, AutoModel

from utils.artifacts.checkpoint_names import export_config, normalize_keys

_EPS = 1e-6


def rms_norm(x, weight, eps=_EPS):
    xf = x.float()
    return (weight.float() * xf * torch.rsqrt(xf.square().mean(-1, keepdim=True) + eps)).to(x.dtype)


class TrainedBankEncoder:
    def __init__(self, export_dir, doc_len=256, docs_per_batch=64, device="cuda", compile=True):
        export_dir = Path(export_dir)
        self.meta = export_config(json.loads((export_dir / "meta.json").read_text()))
        if self.meta.get("embed_conv"):
            raise ValueError("Convolutional encoder exports are unsupported")
        self.doc_len, self.docs_per_batch, self.device = doc_len, docs_per_batch, torch.device(device)
        tensors = normalize_keys(load_file(str(export_dir / "encoder.safetensors")))
        # All trained tensors are in the export. Older exports only need
        # the original architecture config from the local HF cache or Hub.
        if "encoder_config" in self.meta:
            config = AutoConfig.for_model(**self.meta["encoder_config"])
        else:
            config = AutoConfig.from_pretrained(self.meta["embed_model_id"])
        model = AutoModel.from_config(config, dtype=torch.bfloat16, attn_implementation="sdpa")
        tower = {k: v for k, v in tensors.items() if not k.startswith("retrieval_")}
        model.load_state_dict(tower, strict=True)
        self.model = model.to(device=device, dtype=torch.bfloat16).eval()
        d = lambda k: tensors[k].to(device=device, dtype=torch.bfloat16)  # noqa: E731
        self.retrieval_k_proj, self.retrieval_v_proj, self.retrieval_k_norm = (
            d("retrieval_k_proj"),
            d("retrieval_v_proj"),
            d("retrieval_k_norm"),
        )
        assert self.retrieval_k_proj.ndim == 2, "GQA per-kv-head banks are not supported"

        def encode(ids, valid):
            b, s = ids.shape
            mask = valid[:, None, None, :].expand(b, 1, s, s)  # bidirectional, key-padding only
            h = self.model(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state
            return rms_norm(h @ self.retrieval_k_proj, self.retrieval_k_norm), h @ self.retrieval_v_proj

        self._use_graph = compile and self.device.type == "cuda"
        self._encode = torch.compile(encode, fullgraph=True) if self._use_graph else encode
        self._ids = torch.zeros(docs_per_batch, doc_len, dtype=torch.long, device=device)
        self._valid = torch.ones(docs_per_batch, doc_len, dtype=torch.bool, device=device)
        self._graph = None
        self.timings = {}

    @torch.inference_mode()
    def _capture(self):
        if not self._use_graph:
            return
        stream = torch.cuda.Stream()
        stream.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(stream):
            for _ in range(3):
                self._encode(self._ids, self._valid)
        torch.cuda.current_stream().wait_stream(stream)
        torch.cuda.synchronize(self.device)
        self._graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(self._graph):
            self._out_k, self._out_v = self._encode(self._ids, self._valid)

    def _run(self):
        if self._graph is not None:
            self._graph.replay()
            return self._out_k, self._out_v
        return self._encode(self._ids, self._valid)

    @torch.inference_mode()
    def encode_docs(self, tok_ids, tok_masks, return_raw_shapes=False):
        """tok_ids/tok_masks [n_docs, doc_len] -> bf16 host (keys, values) for the valid tokens, in row-major order."""
        tok_ids = torch.as_tensor(tok_ids, dtype=torch.long)
        tok_masks = torch.as_tensor(tok_masks, dtype=torch.bool)
        assert tok_ids.shape[1] == self.doc_len
        n = tok_ids.shape[0]
        t0 = time.perf_counter()
        if self._graph is None and self._use_graph:
            self._capture()
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)
        compile_s = time.perf_counter() - t0
        total_valid = int(tok_masks.sum())
        keys = torch.empty(total_valid, self.retrieval_k_proj.shape[1], dtype=torch.bfloat16)
        values = torch.empty(total_valid, self.retrieval_v_proj.shape[1], dtype=torch.bfloat16)
        pos = 0
        t0 = time.perf_counter()
        for lo in range(0, n, self.docs_per_batch):
            hi = min(lo + self.docs_per_batch, n)
            self._ids.zero_()
            self._valid.fill_(True)
            self._ids[: hi - lo] = tok_ids[lo:hi].to(self.device)
            self._valid[: hi - lo] = tok_masks[lo:hi].to(self.device)
            k, v = self._run()
            m = self._valid[: hi - lo].reshape(-1)
            cnt = int(m.sum())
            keys[pos : pos + cnt].copy_(k[: hi - lo].reshape(-1, k.shape[-1])[m])
            values[pos : pos + cnt].copy_(v[: hi - lo].reshape(-1, v.shape[-1])[m])
            pos += cnt
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)
        assert pos == total_valid
        self.timings = dict(
            compile_and_capture_s=compile_s,
            encode_s=time.perf_counter() - t0,
            tokens=total_valid,
        )
        return keys, values

    def encode_stream(self, token_ids):
        """1-D token stream -> 256-token chunks (last chunk padded with mask False)."""
        token_ids = torch.as_tensor(token_ids, dtype=torch.long).reshape(-1)
        n = token_ids.numel()
        rows = -(-n // self.doc_len)
        ids = torch.zeros(rows * self.doc_len, dtype=torch.long)
        ids[:n] = token_ids
        mask = torch.zeros(rows * self.doc_len, dtype=torch.bool)
        mask[:n] = True
        return self.encode_docs(ids.view(rows, self.doc_len), mask.view(rows, self.doc_len))

    def close(self):
        self._graph = None
        del self.model
        if self.device.type == "cuda":
            torch.cuda.empty_cache()
