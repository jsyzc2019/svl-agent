"""Stream document chunks for native evaluation and joint training."""

import os
import numpy as np

from data.training.packing import chunk_text, make_attn_mask


class DocumentsDataset:
    def __init__(
        self,
        tokenizer,
        hf_name=None,
        split="train",
        column="text",
        batch_size=64,
        chunk_size=256,
        max_chunks_per_doc=4,
        records=None,
    ):
        if records is None:
            from datasets import load_dataset

            records = load_dataset(hf_name, split=split, streaming=True, token=os.getenv("HF_TOKEN"))
        self.records = records
        self.tokenizer = tokenizer
        self.column = column
        self.batch_size = batch_size
        self.chunk_size = chunk_size
        self.max_chunks_per_doc = max_chunks_per_doc

    def generator(self):
        """Yield tokens, padding masks and source document IDs in corpus order."""
        tok = self.tokenizer
        pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
        ids, masks, docs = [], [], []
        counter = 0
        for item in self.records:
            text = item.get(self.column)
            if not text:
                continue
            doc_id = int(item.get("id", counter))
            counter += 1
            for chunk in chunk_text(tok, text, self.chunk_size)[: self.max_chunks_per_doc]:
                ids.append(chunk)
                masks.append(make_attn_mask(chunk, pad_id))
                docs.append(doc_id)
                if len(ids) == self.batch_size:
                    yield (
                        np.stack(ids),
                        np.stack(masks),
                        np.asarray(docs, dtype=np.int64),
                    )
                    ids, masks, docs = [], [], []
        if ids:
            yield np.stack(ids), np.stack(masks), np.asarray(docs, dtype=np.int64)
