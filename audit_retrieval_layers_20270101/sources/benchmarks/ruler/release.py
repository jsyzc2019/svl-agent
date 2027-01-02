"""Restore the pretokenized, non-overlapping RULER banks from the release."""

import hashlib
import json

import numpy as np

from utils.artifacts.hub import RULER, evaluation_file

TASKS = tuple(f"niah_single_{i}" for i in (1, 2, 3))
LENGTHS = (*[2**i for i in range(13, 20)], 1_000_000, *[2**i for i in range(21, 26)])
CHUNK = 256


def plan_file(task, length):
    if task not in TASKS or length not in LENGTHS:
        raise ValueError("Unknown RULER task or context length")
    return evaluation_file(RULER, f"plans/{task}/{length}.jsonl")


def background(row):
    """Repeat the shared token sequence, then restore the two boundary tokens."""
    tag = row["background"]
    if tag not in ("noise", "essay"):
        raise ValueError("Unknown RULER background")
    unit = np.load(evaluation_file(RULER, f"backgrounds/{tag}.npy"), allow_pickle=False)
    n = row["background_tokens"]
    if unit.ndim != 1 or not len(unit) or not 2 <= n <= row["length"] <= max(LENGTHS):
        raise ValueError("Invalid RULER background size")
    tokens = np.empty(n, dtype="<i4")
    tokens[0], tokens[-1] = row["first"], row["last"]
    repeats, remainder = divmod(n - 2, len(unit))
    stop = 1 + repeats * len(unit)
    tokens[1:stop].reshape(repeats, len(unit))[:] = unit
    tokens[stop:-1] = unit[:remainder]
    if hashlib.sha256(tokens).hexdigest() != row["sha256"]:
        raise ValueError("RULER background checksum mismatch")
    return tokens


def plan_chunks(row, tokens, pad_token_id):
    """Insert a separately padded needle, including after a partial last chunk."""
    needle = row["needle_token_ids"]
    pos = row["insertion_chunk"]
    count = (len(tokens) + CHUNK - 1) // CHUNK
    if not (0 <= pos <= count and 0 < len(needle) <= CHUNK):
        raise ValueError("Invalid needle position or length")
    cut = min(pos * CHUNK, len(tokens))
    if cut != row["insertion_bank_slot"] or len(tokens) != row["background_tokens"]:
        raise ValueError("Mismatched RULER bank")
    ids = np.full((count + 1, CHUNK), pad_token_id, dtype=np.int32)
    valid = np.zeros(ids.shape, dtype=bool)
    for start, values in ((0, tokens[:cut]), (pos, needle), (pos + 1, tokens[cut:])):
        ids[start:].reshape(-1)[: len(values)] = values
        valid[start:].reshape(-1)[: len(values)] = True
    return ids, valid


def release_inputs(path, task, length, example, pad_token_id):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if len(rows) != (64 if length <= 1_000_000 else 32) or not 0 <= example < len(rows):
        raise ValueError("Unexpected RULER sample count or index")
    row = rows[example]
    if (row["task"], row["length"], row["example"]) != (task, length, example):
        raise ValueError("Mismatched RULER plan")
    chunks, valid = plan_chunks(row, background(row), pad_token_id)
    metadata = dict(
        context_tokens=int(valid.sum()),
        official_length=row["official_length"],
        answer_token_position=row["original_answer_token_position"],
        depth_fraction=row["actual_background_token_depth"],
        reader_user=row["reader_user"],
        references=row["references"],
        origin=row["origin"],
        plan_sha256=row["plan_sha256"],
    )
    return chunks, valid, metadata
