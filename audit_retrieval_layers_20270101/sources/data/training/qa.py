"""Stream, shard and resume QA examples with Grain for JAX training."""

import glob
import os
import random
import time
from typing import Dict, Optional

import grain.python as grain
import jax.numpy as jnp
from datasets import interleave_datasets, load_dataset
from grain._src.python.dataset.dataset import DatasetIterator

from utils.artifacts.hub import REVISIONS

from .packing import (
    make_normalizer,
    qa_filter_predicate,
    qa_transform_item,
    read_prompt,
)


class _StreamingIterator(DatasetIterator):
    """Raw-item iterator over the (shuffled, interleaved) HF stream for ONE grain worker.

    Each worker walks the full stream and keeps positions `start, start+step, ...` of its
    slice. With N interleaved sources and `num_workers` a multiple of N, every worker sees a
    single source, and each worker consumes raw positions at its own source's filter-reject
    rate, so workers reach the end of the stream at different steps.

    wrap=False (eval / single pass): StopIteration ends this worker; grain keeps serving the
    other workers until all are done.
    wrap=True (training): the worker restarts the stream on its own when it hits the end. The
    previous behaviour left a finished worker idle until the slowest worker finished, which
    silently dropped its source from subsequent batches.

    `count` is the total number of raw positions consumed across all passes. Slicing uses the
    position within the current pass, so a worker keeps the same positions on every pass.
    """

    def __init__(self, iterable, sl=None, wrap=False):
        super().__init__()
        self._iterable = iterable
        self._iter = None
        self._sl = sl
        self._wrap = wrap
        self._count = 0  # raw positions consumed, all passes
        self._pos = 0  # raw position within the current pass
        self._target_count = 0

    def _next_raw(self):
        """Next raw item, restarting the stream at its end when wrapping."""
        if self._iter is None:
            self._iter = iter(self._iterable)
        try:
            item = next(self._iter)
        except StopIteration:
            if not self._wrap or self._pos == 0:
                raise  # single pass, or an empty stream (wrapping would spin forever)
            self._iter = iter(self._iterable)
            self._pos = 0
            item = next(self._iter)
        self._count += 1
        self._pos += 1
        return item

    def __next__(self):
        # Fast-forward after set_state: the underlying HF stream is deterministic
        # (fixed shuffle/interleave seeds), so consuming `count` raw items replays
        # the pipeline to the exact position of the saved iterator (wraps included).
        if self._count < self._target_count:
            print(
                f"Dataloader fast-forward: skipping {self._target_count - self._count} consumed source items..."
            )
            while self._count < self._target_count:
                self._next_raw()
            print("Dataloader fast-forward done.")
        while True:
            item = self._next_raw()
            pos = self._pos - 1  # this item's position within the current pass
            if self._sl is not None:
                start = self._sl.start or 0
                step = self._sl.step or 1
                if pos % step != start % step:
                    continue
            return item

    def get_state(self):
        return {"count": self._count}

    def set_state(self, state):
        # Don't touch self._count: the fresh HF stream is at position 0, so we
        # record a target and fast-forward lazily on first __next__.
        self._target_count = state.get("count", 0)


class _StreamingSource(grain.IterDataset):
    def __init__(self, iterable, wrap=False):
        super().__init__()
        self._iterable = iterable
        self._slice = None
        self._wrap = wrap

    def set_slice(self, sl, sequential_slice=False):
        # Grain mp_prefetch uses this hook to partition the stream across workers.
        self._slice = sl

    def __iter__(self):
        return _StreamingIterator(self._iterable, self._slice, wrap=self._wrap)


class _StreamingQAFilter(grain.FilterTransform):
    """Thin Grain-transform wrapper around qa_filter_predicate. Preserves the
    streaming pipeline (QADataset) — new preprocessing calls the function directly."""

    def __init__(
        self,
        tokenizer,
        seq_len,
        chat_template,
        doc_length,
        force_thinking=False,
        min_doc_length=64,
        filter_doc_length=True,
    ):
        self.tokenizer = tokenizer
        self.seq_len = seq_len
        self.chat_template = chat_template
        self.doc_length = doc_length
        self.force_thinking = force_thinking
        self.min_doc_length = min_doc_length
        self.filter_doc_length = filter_doc_length

    def filter(self, raw_item):
        return qa_filter_predicate(
            raw_item,
            self.tokenizer,
            self.seq_len,
            self.chat_template,
            self.doc_length,
            force_thinking=self.force_thinking,
            min_doc_length=self.min_doc_length,
            filter_doc_length=self.filter_doc_length,
        )


class _StreamingQATransform(grain.MapTransform):
    """Thin Grain-transform wrapper around qa_transform_item."""

    def __init__(
        self,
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

        self.tokenizer = tokenizer
        self.seq_len = seq_len
        self.doc_chunk_seq_len = doc_chunk_seq_len
        self.num_chunks_per_doc = num_chunks_per_doc
        self.mask_prefix = mask_prefix
        self.chat_template = chat_template
        self.force_thinking = force_thinking
        self.pos_aug_max_offset = pos_aug_max_offset
        self.max_pos_doc_ids = max_pos_doc_ids

    def map(self, item):
        return qa_transform_item(
            item,
            self.tokenizer,
            self.seq_len,
            self.doc_chunk_seq_len,
            self.num_chunks_per_doc,
            self.mask_prefix,
            self.chat_template,
            force_thinking=self.force_thinking,
            pos_aug_max_offset=self.pos_aug_max_offset,
            max_pos_doc_ids=self.max_pos_doc_ids,
        )


def _hf_retry(what, fn, max_attempts=12):
    """Run fn() with exponential backoff on HF 429 rate limits.

    Many streaming sources resolved concurrently (multiple VMs × grain workers)
    can exceed the HF API quota (1000 req / 5 min). Any dataset-building step can
    trip it (load_dataset, .map feature resolution, interleave_datasets); waiting
    out the window succeeds, so a hard crash would needlessly kill training.
    """
    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as e:
            if "429" not in str(e) or attempt == max_attempts - 1:
                raise
            delay = min(60 * (attempt + 1), 330) + random.uniform(0, 30)
            print(
                f"HF 429 during {what}; retrying in {delay:.0f}s (attempt {attempt + 1}/{max_attempts})",
                flush=True,
            )
            time.sleep(delay)


def _load_dataset_with_backoff(name, hf_config, split, token, data_files=None):
    # Offline mode (HF_HUB_OFFLINE=1, datasets pre-cached into e.g. /dev/shm/hf): streaming=True
    # can't be served from a local snapshot, so build the dataset from the cached files
    # (streaming=False, no network) and re-expose the SAME IterableDataset streaming interface via
    # to_iterable_dataset — downstream .shuffle(buffer_size=...)/interleave_datasets are unchanged.
    # This makes the RAM-cache route work end-to-end and issues zero HF API calls (no 429).
    if os.environ.get("HF_HUB_OFFLINE") == "1":
        base = os.environ.get("GROUND_HF_PARQUET", os.path.expanduser("~/hf_parquet"))
        d = os.path.join(base, name.replace("/", "__"))
        if os.path.isdir(d):
            files = sorted(glob.glob(os.path.join(d, "**", "*.parquet"), recursive=True))
            from .download import parquet_split

            want = str(split).split("[")[0]
            dropped = [p for p in files if parquet_split(os.path.relpath(p, d)) not in (want, None)]
            if dropped:
                print(
                    f"[offline parquet] {name}: skipping {len(dropped)} non-'{want}' file(s): "
                    f"{[os.path.relpath(p, d) for p in dropped]}",
                    flush=True,
                )
                files = [p for p in files if p not in dropped]
            if data_files:
                requested = [data_files] if isinstance(data_files, str) else list(data_files)
                requested = {str(p).lstrip("./") for p in requested}
                files = [
                    p for p in files if os.path.relpath(p, d) in requested or os.path.basename(p) in requested
                ]
            if files:
                return _hf_retry(
                    f"load {name} (local parquet x{len(files)})",
                    lambda: load_dataset("parquet", data_files=files, split=split, streaming=True),
                )
    return _hf_retry(
        f"load {name}",
        lambda: load_dataset(
            name,
            hf_config,
            revision=REVISIONS.get(name),
            split=split,
            token=token,
            streaming=True,
            **({"data_files": data_files} if data_files else {}),
        ),
    )


# ── Main dataset class ──────────────────────────────────────────────


class QADataset:
    def __init__(
        self,
        tokenizer=None,
        provide_docs: bool = True,
        chat_template: bool = True,
        num_chunks_per_doc: int = 16,
        split: str = "train",
        seq_len: int = 256,
        doc_chunk_seq_len: Optional[int] = None,
        batch_size: int = 64,
        shuffle: bool = True,
        num_workers: int = 0,
        mask_prefix: bool = True,
        min_doc_length: int = 64,
        filter_doc_length: Optional[bool] = None,
        force_thinking: bool = False,  # supported in all modes
        sources: Optional[Dict] = None,
        shuffle_seed: int = 42,  # shuffle/interleave seed (override on preemption-relaunch)
        pos_aug_max_offset: Optional[
            int
        ] = None,  # PoSE-style pack_docs start-offset override; None = module default (data/training/packing.py::POS_AUG_MAX_OFFSET), 0 disables it
        max_pos_doc_ids: Optional[
            int
        ] = None,  # width of the pos_doc_ids array; None = num_chunks_per_doc (historical). Eval-only: a corpus eval with num_chunks_per_doc=1 otherwise keeps only the FIRST gold id of a multi-gold (e.g. 2-hop HotpotQA) row
        **kwargs,
    ):
        self.tokenizer = tokenizer
        self.split = split
        self.limit = kwargs.pop("limit", None)
        self.seq_len = seq_len
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.num_workers = num_workers
        self.mask_prefix = mask_prefix
        self.kwargs = kwargs

        self.hf_token = os.environ.get("HF_TOKEN")
        self.provide_docs = provide_docs
        self.chat_template = chat_template
        self.force_thinking = force_thinking
        self.num_chunks_per_doc = num_chunks_per_doc
        self.min_doc_length = min_doc_length
        self.pos_aug_max_offset = pos_aug_max_offset
        self.max_pos_doc_ids = max_pos_doc_ids
        # Historically the upper-length filter followed provide_docs: passing docs
        # implied dropping a row whose first positive was longer than the fixed
        # packed-doc budget. Large-corpus evals may need the packed docs for result
        # serialization while still retaining those rows, so permit an explicit
        # override. None preserves the historical coupling for every existing task.
        self.filter_doc_length = self.provide_docs if filter_doc_length is None else bool(filter_doc_length)
        self.doc_chunk_seq_len = doc_chunk_seq_len if doc_chunk_seq_len is not None else seq_len
        self.doc_length = self.doc_chunk_seq_len * self.num_chunks_per_doc
        self.shuffle_seed = int(shuffle_seed)
        if not sources:
            raise ValueError("Training requires QA sources")
        datasets = []
        weights = []
        for source in sources.values():
            if source.get("normalizer_type") or source.get("mask_ce"):
                raise ValueError("Expected text-backed QA with answer supervision")
            name = source["hf_name"]
            hf_config = source.get("hf_config")
            hf_data_files = source.get("hf_data_files")
            field_map_s = source.get("field_map")
            think_field_s = source.get("think_field")
            doc_separator_s = source.get("doc_separator")
            neg_score_threshold_s = source.get("neg_score_threshold")
            min_neg_docs_s = source.get("min_neg_docs", 0)
            weights.append(float(source.get("weight", 1.0)))
            ds = _load_dataset_with_backoff(name, hf_config, split, self.hf_token, hf_data_files)
            if self.shuffle:
                ds = ds.shuffle(seed=self.shuffle_seed, buffer_size=100000)
            normalizer = make_normalizer(
                field_map_s,
                think_field_s,
                doc_separator_s,
                neg_score_threshold=neg_score_threshold_s,
                min_neg_docs=min_neg_docs_s,
            )
            ds = _hf_retry(
                f"map {name}",
                lambda ds=ds, n=normalizer: ds.map(n, remove_columns=ds.column_names),
            )
            prompt_path_s = source.get("prompt_path")
            tmpl = read_prompt(prompt_path_s)

            def add_template(item, _s=tmpl):
                item["prompt_template"] = _s
                return item

            ds = ds.map(add_template)
            datasets.append(ds)
        # Per-source sampling weights: uniform unless any source sets `weight`.
        if any(w != 1.0 for w in weights):
            total = sum(weights)
            probabilities = [w / total for w in weights]
            print(f"Interleaving {len(datasets)} sources with probabilities {probabilities}")
            self.dataset = _hf_retry(
                "interleave",
                lambda: interleave_datasets(
                    datasets,
                    probabilities=probabilities,
                    seed=self.shuffle_seed,
                    stopping_strategy="all_exhausted",
                ),
            )
        else:
            self.dataset = _hf_retry(
                "interleave",
                lambda: interleave_datasets(
                    datasets, seed=self.shuffle_seed, stopping_strategy="all_exhausted"
                ),
            )

    def _build_pipeline(self):
        """Build the grain IterDataset pipeline with filter → map → mp_prefetch → batch."""
        pipeline = _StreamingSource(self.dataset, wrap=getattr(self, "_wrap_stream", False))
        pipeline = pipeline.filter(
            _StreamingQAFilter(
                self.tokenizer,
                self.seq_len,
                self.chat_template,
                self.doc_length,
                self.force_thinking,
                min_doc_length=self.min_doc_length,
                filter_doc_length=self.filter_doc_length,
            )
        )
        pipeline = pipeline.map(
            _StreamingQATransform(
                tokenizer=self.tokenizer,
                seq_len=self.seq_len,
                doc_chunk_seq_len=self.doc_chunk_seq_len,
                num_chunks_per_doc=self.num_chunks_per_doc,
                mask_prefix=self.mask_prefix,
                chat_template=self.chat_template,
                force_thinking=self.force_thinking,
                pos_aug_max_offset=self.pos_aug_max_offset,
                max_pos_doc_ids=self.max_pos_doc_ids,
            )
        )
        if self.num_workers > 0:
            pipeline = pipeline.mp_prefetch(
                grain.MultiprocessingOptions(
                    num_workers=self.num_workers,
                    per_worker_buffer_size=4,
                )
            )
        pipeline = pipeline.batch(self.batch_size, drop_remainder=True)
        return pipeline

    def get_loader_state(self):
        """Serializable state of the live training iterator (None if unavailable)."""
        it = getattr(self, "current_iterator", None)
        if it is None:
            return None
        try:
            return it.get_state()
        except Exception as e:
            import warnings

            warnings.warn(f"Could not capture dataloader state: {e}")
            return None

    def set_loader_state(self, state):
        """Request that the next generator() pipeline resumes from `state`.

        Exactness requires the same dataset config AND the same shuffle_seed as the
        run that saved the state (the stream position is a raw-item count into the
        deterministic shuffled/interleaved stream).
        """
        self._pending_loader_state = state

    def generator(self, num_epochs=None):
        if self.tokenizer is None:
            raise ValueError("Tokenizer is required for training generator")

        epochs = num_epochs if num_epochs is not None else 1000000
        self._wrap_stream = num_epochs is None and os.environ.get("QA_STREAM_WORKER_RESTART", "1") != "0"

        for _ in range(epochs):
            pipeline = self._build_pipeline()
            iterator = iter(pipeline)
            pending = getattr(self, "_pending_loader_state", None)
            if pending is not None:
                try:
                    iterator.set_state(pending)
                    print("Dataloader state restored; stream will fast-forward on first batch.")
                except Exception as e:
                    import warnings

                    warnings.warn(f"Could not restore dataloader state ({e}); starting stream from 0.")
                self._pending_loader_state = None
            self.current_iterator = iterator

            while True:
                try:
                    batch = next(iterator)
                except StopIteration:
                    break
                except Exception as e:
                    import warnings

                    warnings.warn(
                        f"Dataset iterator crashed (likely due to worker timeout/OOM during JIT compilation). "
                        f"Rebuilding pipeline automatically. Error: {e}"
                    )
                    if "429" in str(e):
                        # Rebuilding re-resolves every source across all workers; without a
                        # pause this tight-loops against the HF rate limit.
                        delay = 60 + random.uniform(0, 120)
                        print(
                            f"429 during pipeline build; sleeping {delay:.0f}s before rebuild",
                            flush=True,
                        )
                        time.sleep(delay)
                    del iterator
                    del pipeline
                    pipeline = self._build_pipeline()
                    iterator = iter(pipeline)
                    self.current_iterator = iterator
                    continue

                inputs = jnp.array(batch["inputs"])
                attn_mask = jnp.array(batch["attn_mask"])
                loss_mask = jnp.array(batch["loss_mask"])

                docs = jnp.array(batch["docs"])
                docs_masks = jnp.array(batch["docs_masks"])
                pos_doc_mask = jnp.array(batch["pos_doc_mask"])
                pos_doc_ids = jnp.array(batch["pos_doc_ids"])  # (B, num_chunks_per_doc)
                chunk_doc_ids = jnp.array(batch["chunk_doc_ids"]) if "chunk_doc_ids" in batch else None
                chunk_positions = jnp.array(batch["chunk_positions"]) if "chunk_positions" in batch else None
                B, M, d_seq_len = docs.shape
                flat_docs = docs.reshape(B * M, d_seq_len)
                flat_docs_masks = docs_masks.reshape(B * M, d_seq_len)
                # Flatten per-chunk grouping to match the flat docs layout [B*M].
                flat_chunk_doc_ids = chunk_doc_ids.reshape(B * M) if chunk_doc_ids is not None else None
                flat_chunk_positions = chunk_positions.reshape(B * M) if chunk_positions is not None else None
                # Extra fields for x-dict / pad_mask when phase-1b metadata is present.
                x_extras = {}
                if flat_chunk_doc_ids is not None:
                    x_extras["chunk_doc_ids"] = flat_chunk_doc_ids
                    x_extras["chunk_positions"] = flat_chunk_positions

                yield (
                    {"batch": inputs, "docs": flat_docs, **x_extras},
                    {
                        "batch_mask": attn_mask,
                        "docs_mask": flat_docs_masks,
                        "loss_mask": loss_mask,
                        "pos_doc_mask": pos_doc_mask,
                        "pos_doc_ids": pos_doc_ids,
                    },
                )

            # Explicit cleanup to avoid shared memory file leaks
            del iterator
            del pipeline
