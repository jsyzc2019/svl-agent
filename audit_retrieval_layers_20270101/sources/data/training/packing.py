"""Normalize, filter and tokenize examples shared by ReLay and RAG."""

import re
from pathlib import Path

import numpy as np

# PoSE-style position augmentation for pack_docs. Sample each doc's starting
# chunk_position uniformly from [0, POS_AUG_MAX_OFFSET) — chunks within a doc
# keep their contiguity (differ by 1) but the doc's start is scattered across
# the wider range so training exposes the model to positions it will see at
# long-context eval (RULER etc). Set to 0 to disable (contiguous 0..N-1 per doc).
POS_AUG_MAX_OFFSET = 600


def read_prompt(path):
    return Path(path).read_text() if path else "{question}\n"


def chunk_text(tokenizer, text, doc_chunk_seq_len):
    """Append EOS, split into fixed-width chunks and pad the final one."""
    if not text:
        return [np.full((doc_chunk_seq_len,), tokenizer.pad_token_id or 0, dtype=np.int32)]
    full_text = text + (tokenizer.eos_token or "<|im_end|>")
    tokens = tokenizer(full_text, truncation=False, return_tensors="np")["input_ids"][0]
    chunks = []
    for i in range(0, len(tokens), doc_chunk_seq_len):
        chunk = tokens[i : i + doc_chunk_seq_len]
        if len(chunk) < doc_chunk_seq_len:
            chunk = np.pad(
                chunk,
                (0, doc_chunk_seq_len - len(chunk)),
                constant_values=tokenizer.pad_token_id or 0,
            )
        chunks.append(chunk)
    return chunks or [np.full((doc_chunk_seq_len,), tokenizer.pad_token_id or 0, dtype=np.int32)]


def pack_docs(
    tokenizer,
    pos_docs_raw,
    neg_docs_raw,
    num_chunks_per_doc,
    doc_chunk_seq_len,
    pos_aug_max_offset=None,
):
    """Pack positives first, retaining per-document IDs and positions for each chunk."""
    aug_max_offset = POS_AUG_MAX_OFFSET if pos_aug_max_offset is None else pos_aug_max_offset
    doc_chunks, pos_mask, chunk_doc_ids, chunk_positions = [], [], [], []
    local_doc_idx = 0
    for positive, documents in ((1, pos_docs_raw), (0, neg_docs_raw)):
        for doc in documents:
            if not doc:
                continue
            pos_offset = int(np.random.randint(0, aug_max_offset)) if aug_max_offset > 0 else 0
            for i, chunk in enumerate(chunk_text(tokenizer, doc, doc_chunk_seq_len)):
                doc_chunks.append(chunk)
                pos_mask.append(positive)
                chunk_doc_ids.append(local_doc_idx)
                chunk_positions.append(i + pos_offset)
            local_doc_idx += 1

    doc_chunks = doc_chunks[:num_chunks_per_doc]
    pos_mask = pos_mask[:num_chunks_per_doc]
    chunk_doc_ids = chunk_doc_ids[:num_chunks_per_doc]
    chunk_positions = chunk_positions[:num_chunks_per_doc]

    pad_val = tokenizer.pad_token_id or 0
    final_doc_chunks = np.full((num_chunks_per_doc, doc_chunk_seq_len), pad_val, dtype=np.int32)
    final_doc_masks = np.zeros((num_chunks_per_doc, doc_chunk_seq_len), dtype=np.float32)
    final_pos_mask = np.zeros((num_chunks_per_doc,), dtype=np.int32)
    final_chunk_doc_ids = np.full((num_chunks_per_doc,), -1, dtype=np.int32)  # -1 marks pad
    final_chunk_positions = np.zeros((num_chunks_per_doc,), dtype=np.int32)

    for i, chunk in enumerate(doc_chunks):
        final_doc_chunks[i] = chunk
        final_doc_masks[i] = make_attn_mask(chunk, tokenizer.pad_token_id)
        final_pos_mask[i] = pos_mask[i]
        final_chunk_doc_ids[i] = chunk_doc_ids[i]
        final_chunk_positions[i] = chunk_positions[i]

    return (
        final_doc_chunks,
        final_doc_masks,
        final_pos_mask,
        final_chunk_doc_ids,
        final_chunk_positions,
    )


def build_prefix_text(tokenizer, question, prompt_tmpl, chat_template, has_thinking):
    """Build the (unmasked) prefix string for a QA item.

    Handles three modes in priority order:
      1. chat_template  — apply_chat_template with enable_thinking
      2. prompt_tmpl    — format the template string (document="")
      3. plain          — bare "Question: … Answer: " fallback
    """
    if chat_template:
        content = prompt_tmpl.format(document="", question=question).rstrip("\n") if prompt_tmpl else question
        messages = [{"role": "user", "content": content}]
        return tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=has_thinking,
        )
    elif prompt_tmpl:
        return prompt_tmpl.format(document="", question=question)
    else:
        return f"Question: {question}\nAnswer: "


def make_attn_mask(tokens, pad_token_id):
    """Float32 mask: 1 for real tokens, 0 for pad."""
    mask = np.ones_like(tokens, dtype=np.float32)
    if pad_token_id is not None:
        mask[tokens == pad_token_id] = 0.0
    return mask


def make_normalizer(
    field_map,
    think_field,
    doc_separator=None,
    neg_score_threshold=None,
    min_neg_docs=0,
):
    """Normalize text-backed QA rows and filter hard negatives by score."""

    def normalize(item):
        fm = field_map or {}

        # pos_doc: split on doc_separator if str, else pass list, else wrap scalar
        raw_pos_doc = item.get(fm.get("pos_doc", "pos_doc"), "")
        if doc_separator and isinstance(raw_pos_doc, str):
            pos_doc = [d.strip() for d in raw_pos_doc.split(doc_separator) if d.strip()]
        elif isinstance(raw_pos_doc, list):
            pos_doc = raw_pos_doc
        else:
            pos_doc = [raw_pos_doc] if raw_pos_doc else []

        # neg_doc: same treatment (pipe-separated in hard-neg sources, list elsewhere)
        raw_neg_doc = item.get(fm.get("neg_doc", "neg_doc"), [])
        if doc_separator and isinstance(raw_neg_doc, str):
            neg_doc = [d.strip() for d in raw_neg_doc.split(doc_separator) if d.strip()]
        elif isinstance(raw_neg_doc, list):
            neg_doc = raw_neg_doc
        else:
            neg_doc = [raw_neg_doc] if raw_neg_doc else []

        # neg_scores + threshold filter: only when threshold is set (hard-neg sources)
        if neg_score_threshold is not None:
            raw_scores = item.get("neg_scores", [])
            if doc_separator and isinstance(raw_scores, str):
                neg_scores = [float(s) for s in raw_scores.split(doc_separator) if s.strip()]
            elif isinstance(raw_scores, list):
                neg_scores = [float(s) for s in raw_scores]
            else:
                neg_scores = []
            neg_doc = [d for d, s in zip(neg_doc, neg_scores) if s <= neg_score_threshold]

        result = {
            "question": item.get(fm.get("question", "question"), ""),
            "answer": item.get(fm.get("answer", "answer"), ""),
            "pos_doc": pos_doc,
            "neg_doc": neg_doc,
            "_min_neg_docs": min_neg_docs,  # per-source, read by _StreamingQAFilter
        }
        if think_field and item.get(think_field):
            result["answer"] = f"<think>\n\n{item[think_field]}</think>\n\n{result['answer']}"
        if "pos_doc_ids" in item:
            result["pos_doc_ids"] = item["pos_doc_ids"]
        return result

    return normalize


def qa_filter_predicate(
    raw_item,
    tokenizer,
    seq_len,
    chat_template,
    doc_length,
    force_thinking=False,
    min_doc_length=64,
    filter_doc_length=True,
):
    """Returns True if the raw item survives all training-sample filters.

    Kept a pure function so preprocessing can compute post-filter N deterministically.
    Any change to the filter logic invalidates preprocessed shards (config-hash gate).
    """
    # Filter: drop rows where pos_doc is < min_doc_length or > doc_length tokens
    # (skip upper-bound check when filter_doc_length=False)
    pos_doc = raw_item.get("pos_doc", "")
    if isinstance(pos_doc, list):
        pos_doc = pos_doc[0] if pos_doc else ""
    if pos_doc:
        doc_tok_len = len(tokenizer(pos_doc, truncation=False, return_tensors="np")["input_ids"][0])
        if doc_tok_len < min_doc_length:
            return False
        if filter_doc_length and doc_tok_len > doc_length:
            return False

    # Per-source min_neg_docs filter (attached to row by make_normalizer).
    min_neg_docs = raw_item.get("_min_neg_docs", 0)
    if min_neg_docs > 0:
        neg_doc = raw_item.get("neg_doc", [])
        if not isinstance(neg_doc, list):
            neg_doc = [neg_doc] if neg_doc else []
        if len(neg_doc) > 0 and len(neg_doc) < min_neg_docs:
            return False

    # Filter: drop rows where formatted question+answer exceeds seq_len
    question = raw_item.get("question", "")
    answer = raw_item.get("answer", "")
    if (
        answer
        and question
        and answer.lower() in question.lower()
        and not raw_item.get("_allow_answer_in_question", False)
    ):
        # Multiple-choice carve-out: the answer is EXPECTED to be a substring of the question
        # (MC questions list every option, including the correct one) -- that's not leakage.
        # Was hardcoded to A)-D), silently dropping every 5-way (A-E) MC row whose answer is
        # "E) ..." (e.g. LongHealth: 45/400 rows, ~11%). Generalized to any single-letter option.
        if not re.match(r"^[A-Z]\)", answer.strip()):
            return False
    if question and chat_template:
        has_thinking = force_thinking or answer.startswith("<think>")
        prefix_text = build_prefix_text(
            tokenizer,
            question,
            raw_item.get("prompt_template"),
            chat_template,
            has_thinking,
        )
        full_text = prefix_text + answer + (tokenizer.eos_token or "<|im_end|>")
    else:
        full_text = (
            f"Question: {question}\nAnswer: {answer}" + (tokenizer.eos_token or "<|im_end|>")
            if question
            else ""
        )
    if full_text:
        full_tok_len = len(tokenizer(full_text, truncation=False, return_tensors="np")["input_ids"][0])
        if full_tok_len > seq_len:
            return False
    return True


def qa_transform_item(
    item,
    tokenizer,
    seq_len,
    doc_chunk_seq_len,
    num_chunks_per_doc,
    mask_prefix,
    chat_template,
    force_thinking=False,
    pos_aug_max_offset=None,
    max_pos_doc_ids=None,
):
    """Tokenize + build masks + pack_docs. Returns the training-sample dict."""
    question = item.get("question", "")
    answer = item.get("answer", "")
    pos_docs_raw = item.get("pos_doc", [])
    neg_docs_raw = item.get("neg_doc", [])
    if isinstance(pos_docs_raw, str):
        pos_docs_raw = [pos_docs_raw]
    if isinstance(neg_docs_raw, str):
        neg_docs_raw = [neg_docs_raw]

    cot_doc = item.get("cot_doc")
    if cot_doc:
        pos_docs_raw = list(pos_docs_raw) + [cot_doc]

    has_thinking = force_thinking or answer.startswith("<think>")
    prefix_text = build_prefix_text(
        tokenizer, question, item.get("prompt_template"), chat_template, has_thinking
    )
    text = prefix_text + answer + (tokenizer.eos_token or "<|im_end|>")

    tokens = tokenizer(
        text,
        truncation=True,
        max_length=seq_len,
        padding="max_length",
        return_tensors="np",
    )["input_ids"][0]

    attention_mask = make_attn_mask(tokens, tokenizer.pad_token_id)
    loss_mask = attention_mask.copy()

    if mask_prefix:
        prefix_tokens = tokenizer(prefix_text, truncation=True, max_length=seq_len, return_tensors="np")[
            "input_ids"
        ][0]
        loss_mask[: min(len(prefix_tokens), len(tokens))] = 0.0

    pack_n = num_chunks_per_doc
    (
        final_doc_chunks,
        final_doc_masks,
        final_pos_mask,
        final_chunk_doc_ids,
        final_chunk_positions,
    ) = pack_docs(
        tokenizer,
        pos_docs_raw,
        neg_docs_raw,
        pack_n,
        doc_chunk_seq_len,
        pos_aug_max_offset=pos_aug_max_offset,
    )
    # pos_doc_ids: corpus-level integer IDs for each positive document, padded
    # to num_chunks_per_doc with -1.  Present only when the dataset was augmented
    # by a prepare_*_with_ids.py script; otherwise all -1s (acc not computed).
    # max_pos_doc_ids widens ONLY this id array (default: num_chunks_per_doc, the historical
    # width); doc packing and pos_doc_mask are unaffected.
    raw_ids = item.get("pos_doc_ids") or []
    n_ids = int(max_pos_doc_ids) if max_pos_doc_ids else num_chunks_per_doc
    pos_doc_ids = np.full(n_ids, -1, dtype=np.int64)
    for j, doc_id in enumerate(raw_ids[:n_ids]):
        pos_doc_ids[j] = int(doc_id)

    return {
        "inputs": tokens,
        "attn_mask": attention_mask,
        "loss_mask": loss_mask,
        "docs": final_doc_chunks,
        "docs_masks": final_doc_masks,
        "pos_doc_mask": final_pos_mask,
        "pos_doc_ids": pos_doc_ids,
        "chunk_doc_ids": final_chunk_doc_ids,
        "chunk_positions": final_chunk_positions,
    }
