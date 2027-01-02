"""Qwen3-4B one-shot global SnapKV. Probe each KV head over the full prefilled
stream, select once and rotate surviving keys to their compact positions."""

import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

NL_TOKEN_TEXT = "\n"


# ------------------------------------------------------------------ RoPE (plain or YaRN), as retrieval_layer/network/qwen3.py
def _yarn_find_correction_dim(num_rotations, dim, base, max_pos):
    return (dim * math.log(max_pos / (num_rotations * 2 * math.pi))) / (2 * math.log(base))


def _yarn_find_correction_range(low_rot, high_rot, dim, base, max_pos, truncate=True):
    low = _yarn_find_correction_dim(low_rot, dim, base, max_pos)
    high = _yarn_find_correction_dim(high_rot, dim, base, max_pos)
    if truncate:
        low, high = math.floor(low), math.ceil(high)
    return max(low, 0), min(high, dim - 1)


def _yarn_linear_ramp_factor(lo, hi, dim):
    if lo == hi:
        hi += 0.001
    return np.clip((np.arange(dim, dtype=np.float64) - lo) / (hi - lo), 0, 1)


def rope_params(theta, dim, factor=None, original_max_pos=32768):
    """-> (inv_freq float32 np [dim/2], attention_scaling). factor None/<=1 -> plain RoPE."""
    pos_freqs = theta ** (np.arange(0, dim, 2, dtype=np.float64) / dim)
    if not factor or factor <= 1.0:
        return (1.0 / pos_freqs).astype(np.float32), 1.0
    extra = 1.0 / pos_freqs
    inter = 1.0 / (factor * pos_freqs)
    low, high = _yarn_find_correction_range(32.0, 1.0, dim, theta, original_max_pos)
    ext_factor = 1 - _yarn_linear_ramp_factor(low, high, dim // 2)
    inv = inter * (1 - ext_factor) + extra * ext_factor
    return inv.astype(np.float32), 0.1 * math.log(factor) + 1.0


# ------------------------------------------------------------------ small ops
def rms(x, w, eps):
    dt = x.dtype
    xf = x.float()
    xf = xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + eps)
    return w * xf.to(dt)


def rotate(x, cos, sin):
    """x [..., H, D], cos/sin broadcastable to [..., 1, D/2] in x.dtype; rotate-half RoPE (HF / retrieval_layer.network.qwen3.apply_rope)."""
    h = x.shape[-1] // 2
    x1, x2 = x[..., :h], x[..., h:]
    return torch.cat([x1 * cos - x2 * sin, x2 * cos + x1 * sin], dim=-1)


def _flash(q, k, v, T, S):
    """Causal attention of T queries (the last T positions) against S keys; bottom-right aligned (FA2 varlen)."""
    from vllm.vllm_flash_attn import flash_attn_varlen_func

    dev = q.device
    cuq = torch.tensor([0, T], dtype=torch.int32, device=dev)
    cuk = torch.tensor([0, S], dtype=torch.int32, device=dev)
    return flash_attn_varlen_func(
        q, k, v, max_seqlen_q=T, cu_seqlens_q=cuq, max_seqlen_k=S, cu_seqlens_k=cuk, causal=True, fa_version=2
    )


def _rms_fused(x, w, eps):
    xf = x.float()
    xf = xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + eps)
    return w * xf.to(x.dtype)


def _rotate_fused(x, cos, sin):
    h = x.shape[-1] // 2
    x1, x2 = x[..., :h], x[..., h:]
    return torch.cat([x1 * cos - x2 * sin, x2 * cos + x1 * sin], dim=-1)


def _swiglu(gu):
    g, u = gu.chunk(2, dim=-1)
    return F.silu(g) * u


_rms_c = torch.compile(_rms_fused, dynamic=False)
_rotate_c = torch.compile(_rotate_fused, dynamic=False)
_swiglu_c = torch.compile(_swiglu, dynamic=False)


class Qwen3Engine:
    """Batch-1 Qwen3-4B engine. Slot index == RoPE position everywhere (prefill, compact cache, decode)."""

    def __init__(
        self,
        model="Qwen/Qwen3-4B",
        device="cuda",
        yarn_factor=None,
        chunk=8192,
        win=96,
        pool=7,
        temperature=0.6,
        top_k=0,
        top_p=1.0,
        revision=None,
        tensor_parallel_size=1,
    ):
        from huggingface_hub import snapshot_download
        from safetensors import safe_open
        from transformers import AutoConfig, AutoTokenizer

        self.dev = torch.device(device)
        self.tp = tensor_parallel_size
        self.rank = 0
        if self.tp > 1:
            import torch.distributed as dist

            assert dist.is_initialized() and dist.get_world_size() == self.tp
            self.rank = dist.get_rank()
        cfg = AutoConfig.from_pretrained(model, revision=revision)
        self.cfg = cfg
        self.L, self.D = cfg.num_hidden_layers, cfg.hidden_size
        self.nq, self.nkv, self.hd = cfg.num_attention_heads, cfg.num_key_value_heads, cfg.head_dim
        assert self.nq % self.tp == self.nkv % self.tp == cfg.intermediate_size % self.tp == 0
        self.nq //= self.tp
        self.nkv //= self.tp
        self.g = self.nq // self.nkv
        self.eps = cfg.rms_norm_eps
        self.tok = AutoTokenizer.from_pretrained(model, revision=revision)
        self.eos_ids = {
            self.tok.eos_token_id,
            self.tok.convert_tokens_to_ids("<|im_end|>"),
            self.tok.convert_tokens_to_ids("<|endoftext|>"),
        }
        self.eos = self.tok.eos_token_id
        self.NL = self.tok(NL_TOKEN_TEXT, add_special_tokens=False)["input_ids"][-1]
        self.chunk, self.win, self.pool = chunk, win, pool
        self.temperature, self.top_k, self.top_p = temperature, top_k, top_p
        self.set_rope(yarn_factor)
        d = snapshot_download(model, revision=revision, allow_patterns=["*.safetensors", "*.json"])
        W = {}
        for f in sorted(Path(d).glob("*.safetensors")):
            with safe_open(str(f), framework="pt", device=str(self.dev)) as sf:
                for k in sf.keys():
                    value = sf.get_tensor(k)
                    # Column-parallel QKV/MLP inputs, row-parallel outputs;
                    # embeddings, head, and norms remain replicated.
                    if self.tp > 1:
                        if any(
                            k.endswith(s)
                            for s in [
                                "q_proj.weight",
                                "k_proj.weight",
                                "v_proj.weight",
                                "gate_proj.weight",
                                "up_proj.weight",
                            ]
                        ):
                            value = value.chunk(self.tp, dim=0)[self.rank].contiguous()
                        elif any(k.endswith(s) for s in ["o_proj.weight", "down_proj.weight"]):
                            value = value.chunk(self.tp, dim=1)[self.rank].contiguous()
                    W[k] = value.to(torch.bfloat16)
        self.embed = W["model.embed_tokens.weight"]
        self.lm_head = W.get("lm_head.weight", self.embed)
        self.norm = W["model.norm.weight"]
        self.layers = []
        for i in range(self.L):
            p = f"model.layers.{i}."
            self.layers.append(
                dict(
                    ln1=W[p + "input_layernorm.weight"],
                    ln2=W[p + "post_attention_layernorm.weight"],
                    qn=W[p + "self_attn.q_norm.weight"],
                    kn=W[p + "self_attn.k_norm.weight"],
                    wqkv=torch.cat(
                        [
                            W[p + "self_attn.q_proj.weight"],
                            W[p + "self_attn.k_proj.weight"],
                            W[p + "self_attn.v_proj.weight"],
                        ],
                        0,
                    ).contiguous(),
                    wo=W[p + "self_attn.o_proj.weight"],
                    wgu=torch.cat(
                        [W[p + "mlp.gate_proj.weight"], W[p + "mlp.up_proj.weight"]], 0
                    ).contiguous(),
                    wd=W[p + "mlp.down_proj.weight"],
                )
            )
            for k in list(W):
                if k.startswith(p):
                    del W[k]
        del W
        torch.cuda.empty_cache()
        self.graphs = {}
        self.kb = self.vb = None  # big (prefill / control) cache
        self.ck = self.cv = None  # compact cache (snapkv)
        self.static_ready = False
        self.fuse = True  # decode: compiled pointwise fusion + merged q/k norm and rope (graph-captured)
        self.dec_attn = (
            "flash"  # "flash": FA2 varlen with seqused_k (cost ~ valid length); "bmm": masked batched matmul
        )

    # -------------------------------------------------------------- rope
    def _reduce(self, value):
        if self.tp > 1:
            import torch.distributed as dist

            dist.all_reduce(value)
        return value

    def close(self):
        # NCCL communicators referenced by captured graphs must be released
        # before destroy_process_group, otherwise TP shutdown can wait forever.
        import gc

        torch.cuda.synchronize()
        for graph in self.graphs.values():
            graph.reset()
        self.graphs.clear()
        gc.collect()
        torch.cuda.synchronize()

    def set_rope(self, yarn_factor):
        cd = self.cfg.to_dict()
        theta = cd.get("rope_theta") or cd["rope_parameters"]["rope_theta"]
        inv, scaling = rope_params(float(theta), self.hd, yarn_factor)
        self.yarn_factor = yarn_factor
        self.inv_freq = torch.tensor(inv, dtype=torch.float32, device=self.dev)
        self.rope_scaling = scaling
        self.graphs = {}  # graphs bake nothing about rope except via inv_freq buffer values; drop to be safe

    def cos_sin(self, positions):
        """positions int tensor [T] -> cos, sin [T, 1, hd/2] bf16 (fp32 angle, scaled by attention_scaling, as HF)."""
        ang = positions.float()[:, None] * self.inv_freq[None, :]
        cos = (ang.cos() * self.rope_scaling).to(torch.bfloat16)[:, None, :]
        sin = (ang.sin() * self.rope_scaling).to(torch.bfloat16)[:, None, :]
        return cos, sin

    # -------------------------------------------------------------- caches
    def alloc_big(self, n_slots):
        n_slots = (n_slots + 15) // 16 * 16
        self.free_big()
        self.kb = [
            torch.empty(n_slots, self.nkv, self.hd, dtype=torch.bfloat16, device=self.dev)
            for _ in range(self.L)
        ]
        self.vb = [
            torch.empty(n_slots, self.nkv, self.hd, dtype=torch.bfloat16, device=self.dev)
            for _ in range(self.L)
        ]
        self.n_big = n_slots

    def free_big(self):
        self.kb = self.vb = None
        self.graphs = {k: v for k, v in self.graphs.items() if k[0] != "big"}
        torch.cuda.empty_cache()

    def alloc_compact(self, n_slots):
        n_slots = (n_slots + 15) // 16 * 16
        self.ck = [
            torch.empty(n_slots, self.nkv, self.hd, dtype=torch.bfloat16, device=self.dev)
            for _ in range(self.L)
        ]
        self.cv = [
            torch.empty(n_slots, self.nkv, self.hd, dtype=torch.bfloat16, device=self.dev)
            for _ in range(self.L)
        ]
        self.n_compact = n_slots
        self.graphs = {k: v for k, v in self.graphs.items() if k[0] != "compact"}

    # -------------------------------------------------------------- one layer on a chunk (prefill / probe / tail)
    def _qkv(self, l, x, positions):
        w = self.layers[l]
        h = rms(x, w["ln1"], self.eps)
        qkv = h @ w["wqkv"].t()
        T = x.shape[0]
        q = qkv[:, : self.nq * self.hd].view(T, self.nq, self.hd)
        k = qkv[:, self.nq * self.hd : (self.nq + self.nkv) * self.hd].view(T, self.nkv, self.hd)
        v = qkv[:, (self.nq + self.nkv) * self.hd :].view(T, self.nkv, self.hd)
        q = rms(q, w["qn"], self.eps)
        k = rms(k, w["kn"], self.eps)
        cos, sin = self.cos_sin(positions)
        return rotate(q, cos, sin), rotate(k, cos, sin), v

    def _mlp(self, l, x):
        w = self.layers[l]
        h = rms(x, w["ln2"], self.eps)
        gu = h @ w["wgu"].t()
        g, u = gu.chunk(2, dim=-1)
        return x + self._reduce((F.silu(g) * u) @ w["wd"].t())

    @torch.no_grad()
    def forward_chunk(self, ids, pos0, kc, vc, want_logits=False):
        """Run token ids (list or tensor [T]) at positions pos0..pos0+T-1, writing K/V into slots pos0.. of kc/vc."""
        ids = torch.as_tensor(ids, dtype=torch.long, device=self.dev)
        T = ids.shape[0]
        positions = torch.arange(pos0, pos0 + T, device=self.dev)
        x = self.embed[ids]
        S = pos0 + T
        for l in range(self.L):
            q, k, v = self._qkv(l, x, positions)
            kc[l][pos0:S] = k
            vc[l][pos0:S] = v
            a = _flash(q, kc[l][:S], vc[l][:S], T, S)
            x = x + self._reduce(a.reshape(T, -1) @ self.layers[l]["wo"].t())
            x = self._mlp(l, x)
        if want_logits:
            return (rms(x[-1:], self.norm, self.eps) @ self.lm_head.t()).float()[0]
        return None

    @torch.no_grad()
    def prefill(self, ids, kc, vc, pos0=0, want_logits=False):
        T = len(ids)
        logits = None
        for s in range(0, T, self.chunk):
            e = min(T, s + self.chunk)
            logits = self.forward_chunk(ids[s:e], pos0 + s, kc, vc, want_logits=want_logits and e == T)
        return logits

    # -------------------------------------------------------------- SnapKV probe + eviction (per layer)
    @torch.no_grad()
    def probe_and_compact(self, S, probe_ids, C):
        """Stream already prefilled in self.kb/vb[0:S]. Runs the observation window at positions S..S+win-1 through all
        layers (writing its K/V into big-cache slots S..S+win-1, which must exist), scores, and writes the compact
        keep-set (slots 0..C-1) into self.ck/cv. Returns stats."""
        win = len(probe_ids)
        ids = torch.as_tensor(probe_ids, dtype=torch.long, device=self.dev)
        positions = torch.arange(S, S + win, device=self.dev)
        x = self.embed[ids]
        Sk = S + win
        # window causal mask over keys: key j visible to window row r iff j <= r + S
        rows = torch.arange(win, device=self.dev)[:, None]
        cols = torch.arange(Sk, device=self.dev)[None, :]
        vis = cols <= rows + S  # [win, Sk]
        offs = list(range(-(self.pool // 2), self.pool // 2 + 1))
        dst = torch.arange(C, device=self.dev, dtype=torch.float32)
        for l in range(self.L):
            q, k, v = self._qkv(l, x, positions)
            self.kb[l][S:Sk] = k
            self.vb[l][S:Sk] = v
            K = self.kb[l][:Sk]
            # scores: softmax attention of the window queries, summed over window positions and the query heads of each KV group
            qg = q.view(win, self.nkv, self.g, self.hd).float()
            sc = torch.empty(self.nkv, Sk, dtype=torch.float32, device=self.dev)
            for h in range(self.nkv):
                logit = torch.einsum("wgd,sd->gws", qg[:, h], K[:, h].float()) / math.sqrt(self.hd)
                logit = logit.masked_fill(~vis[None], -1e30)
                sc[h] = torch.softmax(logit, dim=-1).sum(dim=(0, 1))
            a = _flash(q, K, self.vb[l][:Sk], win, Sk)
            x = x + self._reduce(a.reshape(win, -1) @ self.layers[l]["wo"].t())
            x = self._mlp(l, x)
            # smoothing + top-C over [0, S) per KV head, sorted ascending
            s0 = sc[:, :S]
            pooled = torch.stack([torch.roll(s0, o, dims=-1) for o in offs]).mean(0)
            idx = torch.topk(pooled, C, dim=-1).indices.sort(dim=-1).values  # [Kh, C]
            kk = (
                self.kb[l][:S].permute(1, 0, 2).gather(1, idx[:, :, None].expand(-1, -1, self.hd))
            )  # [Kh, C, hd]
            vv = self.vb[l][:S].permute(1, 0, 2).gather(1, idx[:, :, None].expand(-1, -1, self.hd))
            delta = dst[None, :] - idx.float()  # [Kh, C]
            ang = delta[..., None] * self.inv_freq[None, None, :]  # [Kh, C, hd/2]
            h2 = self.hd // 2
            cs, sn = ang.cos(), ang.sin()
            kf = kk.float()
            k1, k2 = kf[..., :h2], kf[..., h2:]
            kr = torch.cat([k1 * cs - k2 * sn, k2 * cs + k1 * sn], dim=-1).to(torch.bfloat16)
            self.ck[l][:C] = kr.permute(1, 0, 2)
            self.cv[l][:C] = vv.permute(1, 0, 2)
            del sc, pooled, idx, kk, vv, kr
        return dict(window=win, C=C)

    # -------------------------------------------------------------- decode (CUDA graphs over a static cache)
    def _ensure_static(self, max_out):
        if self.static_ready and self.out_buf.shape[0] >= max_out:
            return
        d = self.dev
        self.tok_buf = torch.zeros(1, dtype=torch.long, device=d)
        self.pos_buf = torch.zeros(1, dtype=torch.long, device=d)
        self.cnt_buf = torch.zeros(1, dtype=torch.long, device=d)
        self.out_buf = torch.zeros(max_out + 8, dtype=torch.long, device=d)
        self.cuq1 = torch.tensor([0, 1], dtype=torch.int32, device=d)
        self._bts = {}
        self.static_ready = True
        self.graphs = {}
        self.pool_handle = None

    def _sample(self, logits):
        # Replicated logits can differ at the rounding level across ranks.
        # Rank zero owns sampling; broadcasting also works inside CUDA graphs.
        token = self._sample_local(logits)
        if self.tp > 1:
            import torch.distributed as dist

            dist.broadcast(token, src=0)
        return token

    def _sample_local(self, logits):
        if self.temperature == 0:
            return logits.argmax().view(1)
        lg = logits / self.temperature
        if self.top_k and self.top_k > 0:
            kth = torch.topk(lg, self.top_k).values[-1]
            lg = lg.masked_fill(lg < kth, float("-inf"))
        if self.top_p < 1.0:
            sl, si = torch.sort(lg, descending=True)
            cp = torch.softmax(sl, -1).cumsum(-1)
            rm = cp - torch.softmax(sl, -1) > self.top_p
            sl = sl.masked_fill(rm, float("-inf"))
            lg = torch.full_like(lg, float("-inf")).scatter(0, si, sl)
        u = torch.rand_like(lg).clamp_(1e-20, 1.0)
        return (lg - torch.log(-torch.log(u))).argmax().view(1)

    def _decode_body(self, kc, vc, Sb):
        pos = self.pos_buf
        x = self.embed[self.tok_buf]  # [1, D]
        cos, sin = self.cos_sin(pos)
        mask = (torch.arange(Sb, device=self.dev) <= pos)[None, None, :] if self.dec_attn != "flash" else None
        used = (pos + 1).to(torch.int32)
        if self.dec_attn == "flash":
            bt = self._block_table(Sb)
        for l in range(self.L):
            w = self.layers[l]
            h = _rms_c(x, w["ln1"], self.eps) if self.fuse else rms(x, w["ln1"], self.eps)
            qkv = h @ w["wqkv"].t()
            v = qkv[:, (self.nq + self.nkv) * self.hd :].view(1, self.nkv, self.hd)
            if self.fuse:
                if "qkn" not in w:
                    w["qkn"] = torch.cat(
                        [w["qn"][None].expand(self.nq, -1), w["kn"][None].expand(self.nkv, -1)], 0
                    ).contiguous()
                qk = _rotate_c(
                    _rms_c(
                        qkv[:, : (self.nq + self.nkv) * self.hd].view(1, self.nq + self.nkv, self.hd),
                        w["qkn"],
                        self.eps,
                    ),
                    cos,
                    sin,
                )
                q, k = qk[:, : self.nq], qk[:, self.nq :]
            else:
                q = qkv[:, : self.nq * self.hd].view(1, self.nq, self.hd)
                k = qkv[:, self.nq * self.hd : (self.nq + self.nkv) * self.hd].view(1, self.nkv, self.hd)
                q = rotate(rms(q, w["qn"], self.eps), cos, sin)
                k = rotate(rms(k, w["kn"], self.eps), cos, sin)
            kc[l].index_copy_(0, pos, k)
            vc[l].index_copy_(0, pos, v)
            if self.dec_attn == "flash":
                from vllm.vllm_flash_attn import flash_attn_varlen_func

                # the cache viewed as a paged cache (block 16, one sequence, identity block table); FA2 loops only over
                # the first seqused_k slots, so cost is proportional to the valid length
                kp = kc[l][:Sb].view(Sb // 16, 16, self.nkv, self.hd)
                vp = vc[l][:Sb].view(Sb // 16, 16, self.nkv, self.hd)
                a = flash_attn_varlen_func(
                    q,
                    kp,
                    vp,
                    max_seqlen_q=1,
                    cu_seqlens_q=self.cuq1,
                    max_seqlen_k=Sb,
                    seqused_k=used,
                    block_table=bt,
                    causal=False,
                    fa_version=2,
                ).reshape(1, self.nq * self.hd)
            else:
                K = kc[l][:Sb].permute(1, 0, 2)  # [Kh, Sb, hd] (strided view)
                V = vc[l][:Sb].permute(1, 0, 2)
                qh = q.view(self.nkv, self.g, self.hd)
                s = torch.bmm(qh, K.transpose(1, 2)) * (1.0 / math.sqrt(self.hd))  # [Kh, g, Sb]
                s = s.float().masked_fill(~mask, float("-inf"))
                p = torch.softmax(s, dim=-1).to(torch.bfloat16)
                a = torch.bmm(p, V).reshape(1, self.nq * self.hd)
            x = x + self._reduce(a @ w["wo"].t())
            x = self._mlp_dec(l, x)
        logits = (
            (_rms_c(x, self.norm, self.eps) if self.fuse else rms(x, self.norm, self.eps)) @ self.lm_head.t()
        ).float()[0]
        nxt = self._sample(logits)
        self.tok_buf.copy_(nxt)
        self.out_buf.index_copy_(0, self.cnt_buf, nxt)
        self.pos_buf.add_(1)
        self.cnt_buf.add_(1)

    def _block_table(self, Sb):
        bt = self._bts.get(Sb)
        if bt is None:
            bt = torch.arange(Sb // 16, dtype=torch.int32, device=self.dev)[None, :].contiguous()
            self._bts[Sb] = bt
        return bt

    def _mlp_dec(self, l, x):
        if not self.fuse:
            return self._mlp(l, x)
        w = self.layers[l]
        h = _rms_c(x, w["ln2"], self.eps)
        return x + self._reduce(_swiglu_c(h @ w["wgu"].t()) @ w["wd"].t())

    def _sb(self, which, cur_pos, bucket):
        n_slots = self.n_big if which == "big" else self.n_compact
        if self.dec_attn == "flash":
            return n_slots  # attention cost follows seqused_k, so a single graph covers the whole cache
        return min(n_slots, ((cur_pos + 1 + bucket - 1) // bucket) * bucket)

    def _graph_for(self, which, Sb):
        key = (which, Sb)
        g = self.graphs.get(key)
        if g is not None:
            return g
        kc, vc = (self.kb, self.vb) if which == "big" else (self.ck, self.cv)
        if self.dec_attn == "flash":
            self._block_table(Sb)
        # warmup on a side stream (cuBLAS/handles), then capture; restore the static state around both
        torch.cuda.synchronize()
        saved = (self.tok_buf.clone(), self.pos_buf.clone(), self.cnt_buf.clone())
        torch.cuda.synchronize()
        s = torch.cuda.Stream()
        s.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(s), torch.no_grad():
            for _ in range(2):
                self._decode_body(kc, vc, Sb)
        torch.cuda.current_stream().wait_stream(s)
        self.tok_buf.copy_(saved[0])
        self.pos_buf.copy_(saved[1])
        self.cnt_buf.copy_(saved[2])
        g = torch.cuda.CUDAGraph()
        if self.pool_handle is None:
            self.pool_handle = torch.cuda.graph_pool_handle()
        with torch.cuda.graph(g, pool=self.pool_handle), torch.no_grad():
            self._decode_body(kc, vc, Sb)
        self.tok_buf.copy_(saved[0])
        self.pos_buf.copy_(saved[1])
        self.cnt_buf.copy_(saved[2])
        self.graphs[key] = g
        return g

    @torch.no_grad()
    def decode(
        self,
        which,
        first_logits,
        pos0,
        max_new,
        seed,
        bucket=2048,
        block=64,
        loop_check=None,
        force_ids=None,
        main_max=None,
    ):
        """Sample the first token from `first_logits` (eager), then decode in CUDA graphs until EOS or max_new tokens.
        `pos0` = position/slot of the first generated token. Returns dict(tokens, n, decode_s, looped, forced)."""
        first_started = time.perf_counter()
        self._ensure_static(max_new + 64)
        kc, vc = (self.kb, self.vb) if which == "big" else (self.ck, self.cv)
        n_slots = self.n_big if which == "big" else self.n_compact
        torch.cuda.synchronize()
        self.tok_buf.zero_()
        self.pos_buf.fill_(pos0)
        self.cnt_buf.fill_(1)  # valid state for graph warmup writes
        torch.cuda.synchronize()
        # capture every graph this decode can need BEFORE seeding, so graph warmup/capture does not consume RNG offsets
        # and sampled tokens are reproducible for a given seed regardless of which graphs already existed
        for p_ in range(pos0, min(pos0 + max_new + 200, n_slots), bucket):
            self._graph_for(which, self._sb(which, p_, bucket))
        self._graph_for(which, self._sb(which, min(pos0 + max_new + 200, n_slots) - 1, bucket))
        torch.manual_seed(seed)
        first = self._sample(first_logits)
        self.out_buf[0:1] = first
        self.tok_buf.copy_(first)
        self.pos_buf.fill_(pos0)
        self.cnt_buf.fill_(1)
        out_limit = main_max if main_max is not None else max_new
        done = bool(int(first.item()) in self.eos_ids)
        n_have = 1
        looped = False
        step_events = []
        t_start = torch.cuda.Event(enable_timing=True)
        torch.cuda.synchronize()
        first_token_s = time.perf_counter() - first_started
        t_start.record()
        steps_done = 0
        next_check = 128
        toks = [int(first.item())]
        cur_pos = pos0
        while not done and n_have < out_limit:
            nblock = min(block, out_limit - n_have)
            for _ in range(nblock):
                # bucket: attend over the first Sb slots, Sb >= cur_pos + 1
                g = self._graph_for(which, self._sb(which, cur_pos, bucket))
                g.replay()
                ev = torch.cuda.Event(enable_timing=True)
                ev.record()
                step_events.append(ev)
                cur_pos += 1
                steps_done += 1
            torch.cuda.synchronize()
            new = self.out_buf[n_have : n_have + nblock].tolist()
            hit = None
            for j, t in enumerate(new):
                toks.append(int(t))
                if int(t) in self.eos_ids:
                    hit = j
                    break
            if hit is not None:
                n_have += hit + 1
                done = True
                break
            n_have += nblock
            if loop_check is not None and n_have >= next_check:
                next_check = (n_have // 128 + 1) * 128
                text = self.tok.decode(toks, skip_special_tokens=True)
                if "</think>" not in text and loop_check(text):
                    looped = True
                    break
        # exact decode time: up to the step that produced the last kept token
        n_steps_used = len(toks) - 1
        if n_steps_used > 0:
            decode_s = t_start.elapsed_time(step_events[n_steps_used - 1]) / 1000.0
        else:
            decode_s = 0.0
        res = dict(
            tokens=toks,
            n=len(toks),
            decode_s=decode_s,
            looped=looped,
            forced=0,
            done=done,
            first_token_s=first_token_s,
        )
        if looped and not done and force_ids is not None:
            # force a conclusion: close </think>, decode <=150 tokens
            t0 = time.perf_counter()
            torch.cuda.synchronize()
            fpos = pos0 + len(toks) - 1  # slot of the last generated token (not yet written)
            # write the last generated token + force ids as a chunk at fpos
            chunk_ids = [toks[-1]] + list(force_ids)
            lg = self.forward_chunk(chunk_ids, fpos, kc, vc, want_logits=True)
            toks2 = list(force_ids)
            base = fpos + len(chunk_ids)
            self.tok_buf.copy_(self._sample(lg))
            self.pos_buf.fill_(base)
            self.cnt_buf.fill_(1)
            self.out_buf[0:1] = self.tok_buf
            first2 = int(self.tok_buf.item())
            more = [first2]
            cur = base
            fin = first2 in self.eos_ids
            while not fin and len(more) < 150:
                self._graph_for(which, self._sb(which, cur, bucket)).replay()
                cur += 1
                t = int(self.tok_buf.item())
                more.append(t)
                fin = t in self.eos_ids
            torch.cuda.synchronize()
            res["tokens"] = toks + toks2 + more
            res["n"] = len(res["tokens"])
            res["decode_s"] = decode_s + (time.perf_counter() - t0)
            res["forced"] = len(force_ids)
            res["done"] = fin
        return res


def has_repetition(text, min_len=50, tail_window=250, search_window=900):
    if len(text) < tail_window:
        return False
    tail_chunk = text[-tail_window:][-min_len:]
    return tail_chunk in text[-(search_window + tail_window) : -tail_window]
