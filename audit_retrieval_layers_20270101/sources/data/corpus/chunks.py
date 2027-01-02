def chunk_docs(tokenizer, texts, chunk=256, max_chunks=1, append_eos=True):
    """Tokenise documents into <=max_chunks rows of `chunk` tokens (right-padded, mask False on padding).

    max_chunks=None keeps the entire document. max_chunks=1 reproduces the hybrid exporter (first 256 tokens of each doc, eos appended before truncation);
    max_chunks=4 is the full-corpus setting (up to four 256-token chunks per source document).
    Returns (tok_ids int32 [rows, chunk], tok_masks bool [rows, chunk], doc_index int32 [rows], chunk_pos int32 [rows]).
    """
    import numpy as np

    eos = (tokenizer.eos_token or "<|im_end|>") if append_eos else ""
    pad = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else 0
    ids_rows, doc_index, chunk_pos = [], [], []
    for di, text in enumerate(texts):
        ids = tokenizer(text + eos, truncation=False)["input_ids"]
        if max_chunks is not None:
            ids = ids[: chunk * max_chunks]
        for c in range(-(-len(ids) // chunk)):
            ids_rows.append(ids[c * chunk : (c + 1) * chunk])
            doc_index.append(di)
            chunk_pos.append(c)
    tok_ids = np.full((len(ids_rows), chunk), pad, dtype=np.int32)
    tok_masks = np.zeros((len(ids_rows), chunk), dtype=bool)
    for r, row in enumerate(ids_rows):
        tok_ids[r, : len(row)] = row
        tok_masks[r, : len(row)] = True
    return tok_ids, tok_masks, np.asarray(doc_index, np.int32), np.asarray(chunk_pos, np.int32)


def chunk_text_ids(tok, text, chunk=256, max_chunks=16):
    """data/training/packing.py::chunk_text without prefix (+ per_row_corpus.chunk_row_docs cap): tokens of text+eos in `chunk`-token
    rows right-padded with the pad id. Returns int32 [n,chunk] and bool mask (pad id => masked, like make_attn_mask)."""
    import numpy as np

    pad = tok.pad_token_id or 0
    ids = tok(text + (tok.eos_token or "<|im_end|>"), truncation=False)["input_ids"]
    rows = []
    for i in range(0, len(ids), chunk):
        rows.append(ids[i : i + chunk])
    rows = rows[:max_chunks]
    arr = np.full((len(rows), chunk), pad, dtype=np.int32)
    for r, row in enumerate(rows):
        arr[r, : len(row)] = row
    return arr, arr != pad
