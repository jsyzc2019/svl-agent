"""Inference-only Triton kernels for the exact BF16 ReLay reader.

Inputs are flattened query heads [R,D], local key/value shards [M,D],
and local candidate IDs [R,64]. Score conversion deliberately follows the
reader's BF16 dot -> FP32 scale -> FP32 softmax contract.
"""

import torch
import triton
import triton.language as tl


@triton.jit
def _sum_values(V, I, P, Out, M, sv, si, ii, sp, ip, DV: tl.constexpr, BV: tl.constexpr):
    r = tl.program_id(0)
    d = tl.program_id(1) * BV + tl.arange(0, BV)
    j = tl.arange(0, 64)
    ids = tl.load(I + r * si + j * ii)
    valid = (ids >= 0) & (ids < M)
    probs = tl.load(P + r * sp + j * ip)
    v = tl.load(V + ids[:, None].to(tl.int64) * sv + d[None, :], valid[:, None], 0.0)
    out = tl.sum(v.to(tl.float32) * probs[:, None], axis=0)
    tl.store(Out + r * DV + d, out)


def _bank(x):
    if (
        x.ndim != 2
        or x.dtype != torch.bfloat16
        or x.stride(1) != 1
        or x.shape[1] < 16
        or x.shape[1] > 2048
        or x.shape[1] & (x.shape[1] - 1)
    ):
        raise ValueError("expected a BF16 matrix with contiguous power-of-two width 16–2048")


def _inputs(q, keys):
    _bank(q)
    _bank(keys)
    if q.shape[1] != keys.shape[1] or q.device != keys.device:
        raise ValueError("queries and keys must have matching device and width")


def _ids(ids, rows, device):
    if ids.shape != (rows, 64) or ids.dtype not in (torch.int32, torch.int64) or ids.device != device:
        raise ValueError("expected 64 local int32 or int64 indices per query on the same device")


def weighted_sum64(values, ids, probs):
    """Accumulate a shard's FP32 contribution after TP score exchange and global top-k."""
    _bank(values)
    rows, dv = len(ids), values.shape[1]
    _ids(ids, rows, values.device)
    if probs.shape != ids.shape or probs.dtype != torch.float32 or probs.device != values.device:
        raise ValueError("expected FP32 probabilities aligned with IDs")
    out = values.new_empty((rows, dv), dtype=torch.float32)
    if rows:
        bv = min(dv, 32 if rows < 32 else 128)
        _sum_values[(rows, dv // bv)](
            values,
            ids,
            probs,
            out,
            len(values),
            values.stride(0),
            *ids.stride(),
            *probs.stride(),
            dv,
            bv,
            num_warps=2 if bv <= 32 else 4,
        )
    return out


@triton.jit
def _rank_bits(x):
    # The low half of the FP32 representation of a rounded BF16 is free.
    # Invert negative magnitudes for signed integer order. Reserve the low
    # bits for reverse lane IDs, so earlier keys win exact score ties.
    bits = x.to(tl.bfloat16).to(tl.float32).to(tl.int32, bitcast=True)
    bits = tl.where(bits == -2147483648, 0, bits)
    return bits ^ tl.where(bits < 0, 0x7FFF0000, 0)


@triton.jit
def _scan(
    Q, K, Part, R, M, sq, sk, D: tl.constexpr, BN: tl.constexpr, BD: tl.constexpr, DECODE: tl.constexpr
):
    block = tl.program_id(0)
    lane = tl.arange(0, BN)
    cols = block * BN + lane
    qr = tl.arange(0, 16)
    if DECODE:
        # Hopper MMA operates on 16 rows. Discard 12 padded rows *before*
        # the bitonic selection so four decode heads only sort four rows.
        rows = qr // 4
        active = (rows < R) & ((qr % 4) == 0)
    else:
        rows = tl.program_id(1) * 16 + qr
        active = rows < R
    acc = tl.full((16, BN), 0.0, tl.float32)
    for k in range(D // BD):
        d = k * BD + tl.arange(0, BD)
        q = tl.load(Q + rows[:, None] * sq + d[None, :], active[:, None], 0.0)
        keys = tl.load(K + cols[:, None].to(tl.int64) * sk + d[None, :], (cols < M)[:, None], 0.0)
        acc = tl.dot(q, tl.trans(keys), acc)
    if DECODE:
        # Take rows 0, 4, 8, 12 by splitting off odd rows twice. Summing
        # each live row with three zeros forced a cross-warp reduction.
        even, _ = tl.split(tl.permute(tl.reshape(acc, (8, 2, BN)), (0, 2, 1)))
        scores, _ = tl.split(tl.permute(tl.reshape(even, (4, 2, BN)), (0, 2, 1)))
        outrows = tl.arange(0, 4)
    else:
        scores = acc
        outrows = rows
    ordered = _rank_bits(scores) | (65535 - lane[None, :])
    packed = tl.where(cols[None, :] < M, ordered, -2147483648)
    best = tl.topk(packed, 64)
    base = (outrows * tl.num_programs(0) + block) * 64
    tl.store(Part + base[:, None] + tl.arange(0, 64)[None, :], best, (outrows < R)[:, None])


@triton.jit
def _merge_runs(items, N: tl.constexpr):
    # Each input run is already descending. Opposite pairs form bitonic
    # sequences, so a compare/exchange can discard the losing half before
    # restoring order. Four rounds cover a maximum of sixteen 64-item runs.
    for level in tl.static_range(4):
        if N > (64 << level):
            runs = tl.reshape(items, (N >> (7 + level), 2, 64))
            a, b = tl.split(tl.permute(runs, (0, 2, 1)))
            items = tl.bitonic_merge(tl.maximum(a, tl.flip(b, 1)), descending=True)
    return tl.reshape(items, (64,))


@triton.jit
def _merge(
    Src,
    Ids,
    Next,
    NewIds,
    Scores,
    Count,
    SPAN: tl.constexpr,
    N: tl.constexpr,
    FINAL: tl.constexpr,
    RETURN_SCORES: tl.constexpr,
):
    block, row = tl.program_id(0), tl.program_id(1)
    lane = tl.arange(0, N)
    start = block * N
    base = row * Count + start
    packed = tl.load(Src + base + lane, start + lane < Count, -2147483648)
    # Replacing the low half with the source lane preserves tie order
    # because the inputs are consecutive, individually sorted runs.
    candidates = (packed & -65536) | (65535 - lane)
    winners = _merge_runs(candidates, N)
    which = 65535 - (winners & 65535)
    if SPAN <= 65536:
        old = tl.load(Src + base + which)
        loc = (which // 64) * SPAN + 65535 - (old & 65535)
    else:
        loc = tl.load(Ids + base + which)
    dst = (row * tl.num_programs(0) + block) * 64 + tl.arange(0, 64)
    if FINAL:
        tl.store(NewIds + dst, loc)
        if RETURN_SCORES:
            bits = (winners & -65536) ^ tl.where(winners < 0, 0x7FFF0000, 0)
            tl.store(Scores + dst, bits.to(tl.float32, bitcast=True))
    else:
        if SPAN * (N // 64) <= 65536:
            merged = (winners & -65536) | (65535 - loc)
        else:
            if SPAN <= 65536:
                loc += block * (SPAN * (N // 64))
            tl.store(NewIds + dst, loc)
            merged = winners
        tl.store(Next + dst, merged)


def _scan_chunk(q, keys, ids, scores, tile, stages):
    rows, width = q.shape
    groups = triton.cdiv(len(keys), tile)
    part = q.new_empty((rows, groups * 64), dtype=torch.int32)
    _scan[(groups, triton.cdiv(rows, 16))](
        q,
        keys,
        part,
        rows,
        len(keys),
        q.stride(0),
        keys.stride(0),
        width,
        tile,
        min(width, 64),
        rows <= 4,
        num_warps=4,
        num_stages=stages,
    )
    span = tile
    old_ids = None
    while True:
        count = groups * 64
        block = min(1024, triton.next_power_of_2(count))
        groups = triton.cdiv(count, block)
        span_next = span * (block // 64)
        final = groups == 1
        dst = None if final else part.new_empty((rows, groups * 64))
        new_ids = ids if final else (torch.empty_like(dst) if span_next > 65536 else None)
        # One warp merges up to sixteen runs without a shared-memory exchange.
        _merge[(groups, rows)](
            part, old_ids, dst, new_ids, scores, count, span, block, final, scores is not None, num_warps=1
        )
        if final:
            break
        part, old_ids, span = dst, new_ids, span_next


def exact_top64(q, keys, *, return_scores=False):
    """Exhaustive BF16 search returning [R,64] int32 local IDs, lower IDs first on ties.

    With return_scores=True return (unscaled BF16 scores, IDs). The historical
    torch.topk tie order is unspecified.
    The two H100 geometries keep 64 packed candidates per 128 or 256 keys.
    """
    _inputs(q, keys)
    tile, stages = (128, 3) if len(keys) <= 16384 else (256, 4)
    if not 64 <= len(keys) < 2**31:
        raise ValueError("a shard must have 64 to 2**31-1 rows")
    ids = q.new_empty((len(q), 64), dtype=torch.int32)
    scores = q.new_empty(ids.shape) if return_scores else None
    # Limit scratch on large prefill batches while preserving 16-row MMA tiles.
    per_row = triton.cdiv(len(keys), tile) * 64 * 4
    chunk = min(65520, max(1, (256 << 20) // per_row))
    for start in range(0, len(q), chunk):
        sl = slice(start, start + chunk)
        _scan_chunk(q[sl], keys, ids[sl], None if scores is None else scores[sl], tile, stages)
    return (scores, ids) if return_scores else ids


@triton.jit
def _gather_fp32(V, I, Out, M, sv, si, ii, DV: tl.constexpr):
    row = tl.program_id(0)
    i = tl.load(I + (row // 64) * si + (row % 64) * ii)
    d = tl.arange(0, DV)
    v = tl.load(V + i.to(tl.int64) * sv + d, (i >= 0) & (i < M), 0.0)
    tl.store(Out + row * DV + d, v.to(tl.float32))


def gather_values_fp32(values, ids):
    """Gather directly into the FP32 input of the reader's original einsum."""
    _bank(values)
    rows, dv = len(ids), values.shape[1]
    _ids(ids, rows, values.device)
    out = values.new_empty((rows, 64, dv), dtype=torch.float32)
    if rows:
        _gather_fp32[(rows * 64,)](
            values, ids, out, len(values), values.stride(0), *ids.stride(), dv, num_warps=4
        )
    return out


@triton.jit
def _sum_ordered(V, I, P, Out, M, sp, GROUPS: tl.constexpr, BLOCK: tl.constexpr):
    row = tl.program_id(0)
    d = tl.program_id(1) * BLOCK + tl.arange(0, BLOCK)
    offset = tl.arange(0, GROUPS) * (64 // GROUPS)
    acc = tl.full((GROUPS, BLOCK), 0, tl.float32)
    for j in tl.static_range(64 // GROUPS):
        ids = tl.load(I + row * 64 + offset + j)
        p = tl.load(P + row * sp + offset + j)
        valid = (ids >= 0) & (ids < M)
        x = tl.load(V + ids[:, None].to(tl.int64) * 1024 + d[None, :], valid[:, None], 0.0)
        x = x.to(tl.float32)
        acc = tl.fma(x, tl.broadcast_to(p[:, None], (GROUPS, BLOCK)), acc)
    # The four-row GEMV combines the eight partial sums in the order
    # (0+4, 1+5, 2+6, 3+7), then (0+2, 1+3), then (0+1).
    for level in tl.static_range(3):
        if GROUPS > (1 << level):
            parts = tl.reshape(acc, (2, GROUPS >> (level + 1), BLOCK))
            lo, hi = tl.split(tl.permute(parts, (1, 2, 0)))
            acc = lo + hi
    tl.store(Out + row * 1024 + d, tl.reshape(acc, (BLOCK,)))


def ordered_sum64(values, ids, probs, *, verified_rows=None, counters=None):
    """Fuse value selection and accumulation in the reference GEMV order.

    Separate exact specializations cover 4 heads and 128 tokens x 4 heads.
    Use the original einsum on untested layouts and software stacks. The
    reduction tree depends on the cuBLAS algorithm selected for that shape.
    """
    _bank(values)
    rows, width = len(ids), values.shape[1]
    _ids(ids, rows, values.device)
    if probs.shape != ids.shape or probs.dtype != torch.float32 or probs.device != values.device:
        raise ValueError("expected FP32 probabilities aligned with IDs")
    verified = (
        torch.__version__.split("+")[0] == "2.9.0" and torch.version.cuda == "12.8"
        if verified_rows is None
        else rows in verified_rows
    )
    if (
        width != 1024
        or rows not in (4, 512)
        or not values.is_contiguous()
        or not ids.is_contiguous()
        or probs.stride() not in ((64, 1), (128, 1))
        or not verified
        or torch.cuda.get_device_capability(values.device) != (9, 0)
        or torch.backends.cuda.matmul.fp32_precision == "tf32"
        or torch.backends.fp32_precision == "tf32"
    ):
        if counters is not None:
            counters["einsum"].add_(1)
        return torch.einsum("qk,qkv->qv", probs, gather_values_fp32(values, ids))
    if counters is not None:
        counters["ordered"].add_(1)
    groups, block = (8, 32) if rows == 4 else (1, 512)
    out = values.new_empty((rows, width), dtype=torch.float32)
    _sum_ordered[(rows, width // block)](
        values, ids, probs, out, len(values), probs.stride(0), groups, block, num_warps=4
    )
    return out


@triton.jit
def _rerank64(Scores, Ids, Out, Order, Scale):
    row = tl.program_id(0)
    j = tl.arange(0, 64)
    src = row * 64
    dots = tl.load(Scores + src + j)
    packed = _rank_bits(dots) | (65535 - j)
    winners = tl.sort(packed, descending=True)
    old = 65535 - (winners & 65535)
    raw = (winners & -65536) ^ tl.where(winners < 0, 0x7FFF0000, 0)
    scaled = raw.to(tl.float32, bitcast=True) * Scale
    idx = tl.load(Ids + src + old)
    tl.store(Out + src + j, scaled)
    tl.store(Order + src + j, idx)


def rerank64(dots, ids, scale):
    """Sort all 64 BF16 dot products and permute IDs in the same warp.

    The original rerank selects 64 of 64 entries. There is no filtering.
    Use input order to break ties, matching the pinned CUDA topk at k=64.
    """
    if dots.ndim != 2 or dots.shape[1] != 64 or dots.dtype != torch.bfloat16:
        raise ValueError("expected BF16 scores with width 64")
    _ids(ids, len(dots), dots.device)
    if not dots.is_contiguous() or not ids.is_contiguous():
        raise ValueError("reranking requires contiguous scores and IDs")
    scores = torch.empty_like(dots, dtype=torch.float32)
    reordered = torch.empty_like(ids)
    if len(dots):
        _rerank64[(len(dots),)](dots, ids, scores, reordered, scale, num_warps=1)
    return scores, reordered


@triton.jit
def _square(X, Out, N, BLOCK: tl.constexpr):
    idx = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
    x = tl.load(X + idx, idx < N, 0.0).to(tl.float32)
    tl.store(Out + idx, x * x, idx < N)


@triton.jit
def _scale(X, Gain, Mean, Y, Eps, WIDTH: tl.constexpr, BLOCK: tl.constexpr):
    row = tl.program_id(0)
    d = tl.arange(0, BLOCK)
    lane = row * WIDTH + d
    x = tl.load(X + lane, d < WIDTH, 0.0).to(tl.float32)
    g = tl.load(Gain + d, d < WIDTH, 0.0).to(tl.float32)
    inv = tl.rsqrt(tl.load(Mean + row) + Eps)
    tl.store(Y + lane, g * x * inv, d < WIDTH)


def retrieval_norm(x, weight, eps=1e-6):
    """Fuse the elementwise operations on each side of the reader's original FP32 mean."""
    if x.ndim != 2 or x.shape[1] not in (1024, 2560) or weight.shape != (x.shape[1],):
        raise ValueError("expected [tokens,2560] residuals or [heads,1024] retrieval queries")
    if not x.is_contiguous() or not weight.is_contiguous() or x.device != weight.device:
        raise ValueError("retrieval normalization requires contiguous inputs on one device")
    out = torch.empty_like(x)
    if len(x):
        sq = torch.empty_like(x, dtype=torch.float32)
        _square[(triton.cdiv(x.numel(), 1024),)](x, sq, x.numel(), 1024, num_warps=4)
        mean = sq.mean(-1, keepdim=True)
        _scale[(len(x),)](
            x, weight, mean, out, eps, x.shape[1], triton.next_power_of_2(x.shape[1]), num_warps=4
        )
    return out


@torch.inference_mode()
def verify_reduction(keys, values, rank):
    """Probe both TP2 shapes on this worker before graph capture using its own shard."""
    if (
        values.shape[1] != 1024
        or not values.is_contiguous()
        or torch.cuda.get_device_capability(values.device) != (9, 0)
        or torch.backends.cuda.matmul.fp32_precision == "tf32"
        or torch.backends.fp32_precision == "tf32"
    ):
        return ()
    verified = []
    for rows in (4, 512):
        # Match the post-all-gather stride and each rank's offset. Use two
        # different value orders to expose differences in the GEMV tree.
        ids = torch.arange(rows * 64, device=values.device).view(rows, 64) % len(values)
        scores = keys[ids[:, 0], :128].float()
        probs = scores.softmax(-1).narrow(-1, rank * 64, 64)
        for selection in (ids, ids.flip(-1)):
            reference = torch.einsum("qk,qkv->qv", probs, values[selection].float())
            candidate = ordered_sum64(values, selection, probs, verified_rows=(rows,))
            if not torch.equal(reference, candidate):
                break
        else:
            verified.append(rows)
    return tuple(verified)
