"""Cold BEAM cells with a resident ReLay reader and a fresh sharded bank per query."""

import gc
import os
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

from inference.serving.validation import export_metadata
from utils.artifacts.checkpoint_names import ARCHITECTURE, source_keys
from utils.runtime.text import split_thinking

from .run import (
    GIB,
    SAMPLING,
    SEEDS,
    TP,
    VLLM_VERSION,
    BeamWorkerIdentity,
    Runner,
    atomic_write,
    guard,
    load_conversation,
)

SHARD_SETTINGS = {"top_k": 64, "itopk": 1024, "candidates": 512, "temperature": 0.75}
CHUNK_SIZE = 256


def shard_windows(mask, start, size):
    import numpy as np

    offsets = np.r_[0, np.cumsum(mask.sum(axis=1), dtype=np.int64)]
    assert start >= 0 and size > 0 and start + size <= offsets[-1]
    lo = int(np.searchsorted(offsets, start, side="right")) - 1
    hi = int(np.searchsorted(offsets, start + size, side="left"))
    return lo, hi, start - int(offsets[lo])


def ttft_parts(start, encoded, indexed, first_token):
    if not start <= encoded <= indexed <= first_token:
        raise ValueError("ReLay phase clocks are not ordered")
    return {
        "ttft_encoding_s": encoded - start,
        "ttft_cagra_build_s": indexed - encoded,
        "ttft_prefill_and_other_s": first_token - indexed,
    }


class BeamRelayWorker(BeamWorkerIdentity):
    def beam_load_encoder(self, export):
        import numpy as np

        from inference.serving.bank_builder import TrainedBankEncoder

        self.beam_encoder = TrainedBankEncoder(export, doc_len=CHUNK_SIZE, device=self.device)
        ids = np.full((64, CHUNK_SIZE), 1000, dtype=np.int32)
        self.beam_encoder.encode_docs(ids, np.ones_like(ids, dtype=bool))
        blocks = list(self.get_model().retrieval_blocks())
        assert blocks and self.get_model().retrieval_weights_loaded
        assert all(not b.bank_int8 and b.bank_group is not None for b in blocks)
        assert all((b.bank_start, b.capacity) == (blocks[0].bank_start, blocks[0].capacity) for b in blocks)
        return {"rank": self.rank, "start": blocks[0].bank_start, "slots": blocks[0].capacity}

    def beam_encode_and_install(self, chunk_path):
        import numpy as np
        import torch

        blocks = list(self.get_model().retrieval_blocks())
        start, size = blocks[0].bank_start, blocks[0].capacity
        with np.load(chunk_path, allow_pickle=False) as chunks:
            ids, mask = chunks["ids"], chunks["mask"]
        lo, hi, trim = shard_windows(mask, start, size)
        keys, values = self.beam_encoder.encode_docs(ids[lo:hi], mask[lo:hi])
        keys, values = keys[trim : trim + size], values[trim : trim + size]
        assert keys.shape == values.shape == (size, blocks[0].k_dim)
        for block in blocks:
            block.bank_k.copy_(keys)
            block.bank_v.copy_(values)
        torch.cuda.synchronize(self.device)
        return {"rank": self.rank, "start": start, "slots": size}

    def beam_rebuild_index(self):
        import torch
        from inference.vllm.cagra import _BANKS

        records = []
        for block in self.get_model().retrieval_blocks():
            # Eager execution allows the index's device buffers to be replaced.
            assert block.cagra is not None
            previous = block.cagra_handle
            _BANKS[previous] = None
            block.cagra = None
            gc.collect()
            block.build_cagra()
            new_handle = block.cagra_handle
            if new_handle != previous:
                _BANKS[previous] = _BANKS.pop(new_handle)
                block.cagra.handle = block.cagra_handle = previous
            assert block.cagra.n == block.capacity
            assert block.cagra.softmax_temperature == SHARD_SETTINGS["temperature"]
            records.append(block.cagra.n)
        torch.cuda.synchronize(self.device)
        return {"rank": self.rank, "index_rows_per_layer": records}


def check_shards(shards, count):
    total = 0
    for rank, part in enumerate(sorted(shards, key=lambda p: p["rank"])):
        assert part["rank"] == rank and part["start"] == total and part["slots"] > 0
        total += part["slots"]
    assert len(shards) == TP and total == count


def read_chunks(tokenizer, docs):
    import numpy as np

    from data.corpus.chunks import chunk_text_ids

    pairs = [chunk_text_ids(tokenizer, doc["text"], chunk=CHUNK_SIZE, max_chunks=10**9) for doc in docs]
    ids, mask = zip(*pairs, strict=True)
    return np.concatenate(ids), np.concatenate(mask)


def relay_prompt(tokenizer, text):
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": text}],
        tokenize=False,
        add_generation_prompt=True,
    )
    return tokenizer(prompt, add_special_tokens=False)["input_ids"]


def run(args):
    import numpy as np
    import torch
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    guard(args.output)
    assert version("vllm") == VLLM_VERSION and torch.cuda.device_count() == TP
    os.environ.update(
        VLLM_USE_FLASHINFER_SAMPLER="0",
        RELAY_RETRIEVAL_TEMPERATURE="0.75",
        RELAY_CAGRA_DATASET_DTYPE="fp16",
        RELAY_CAGRA_NORM_DIMS="128",
    )
    export = args.export.resolve()
    provenance = export_metadata(export, rl300=args.arm == "relay_rl300")
    (args.stage / "tmp").mkdir(exist_ok=True)
    conversation = load_conversation(args.stage, args.conversation)
    tokenizer = AutoTokenizer.from_pretrained(export / "model", local_files_only=True)
    # Size the resident bank with the same tokenizer. Each timed request
    # repeats tokenization and encoding from the conversation's raw turns.
    _, mask = read_chunks(tokenizer, conversation["docs"])
    capacity = int(mask.sum())
    from safetensors import safe_open

    with safe_open(export / "encoder.safetensors", framework="pt", device="cpu") as tensors:
        names = source_keys(tensors.keys())
        width = tensors.get_slice(names["retrieval_k_proj"]).get_shape()[-1]
        assert width == tensors.get_slice(names["retrieval_v_proj"]).get_shape()[-1]
    assert capacity // TP > SHARD_SETTINGS["itopk"] and width == 1024

    with tempfile.TemporaryDirectory(prefix="beam-relay-", dir=args.stage / "tmp") as scratch:
        warm_bank = Path(scratch) / "warm-bank.pt"
        warm_keys = torch.randn(
            (capacity, width), generator=torch.Generator().manual_seed(0), dtype=torch.bfloat16
        )
        torch.save({"keys": warm_keys, "values": warm_keys}, warm_bank)
        del warm_keys
        engine_config = dict(
            tensor_parallel_size=TP,
            dtype="bfloat16",
            kv_cache_dtype="auto",
            max_model_len=8192,
            max_num_batched_tokens=8192,
            max_num_seqs=1,
            kv_cache_memory_bytes=4 * GIB,
            disable_custom_all_reduce=True,
            disable_log_stats=False,
            enable_prefix_caching=False,
            enforce_eager=True,
            worker_extension_cls="benchmarks.beam.relay.BeamRelayWorker",
            hf_overrides=dict(
                architectures=[ARCHITECTURE],
                retrieval_capacity=capacity,
                retrieval_backend="cagra",
                retrieval_masked_bank=False,
                retrieval_top_k=SHARD_SETTINGS["top_k"],
                retrieval_bank_path=str(warm_bank),
                retrieval_bank_shard=True,
                retrieval_bank_int8=False,
                retrieval_cagra_itopk=SHARD_SETTINGS["itopk"],
                retrieval_cagra_candidates=SHARD_SETTINGS["candidates"],
            ),
        )
        llm = LLM(model=str(export / "model"), **engine_config)
        warm_bank.unlink()
        devices = llm.collective_rpc("beam_worker_identity")
        assert sorted(rank for rank, _ in devices) == list(range(TP))
        assert len({device for _, device in devices}) == TP
        check_shards(llm.collective_rpc("beam_load_encoder", args=(str(export),)), capacity)
        engine = Runner(llm, tokenizer)
        engine.warmup()
        rows = []
        chunks = Path(scratch) / "chunks.npz"
        for seed in SEEDS[:1] if args.smoke else SEEDS:
            for question in conversation["qa"][:1] if args.smoke else conversation["qa"]:
                guard(args.output)
                start = time.monotonic()
                ids, mask = read_chunks(tokenizer, conversation["docs"])
                assert int(mask.sum()) == capacity
                np.savez(chunks, ids=ids, mask=mask)
                check_shards(llm.collective_rpc("beam_encode_and_install", args=(str(chunks),)), capacity)
                encoded = time.monotonic()
                indices = llm.collective_rpc("beam_rebuild_index")
                indexed = time.monotonic()
                assert all(entry["index_rows_per_layer"] for entry in indices)
                layer_counts = {len(entry["index_rows_per_layer"]) for entry in indices}
                assert len(layer_counts) == 1 and len(indices) == TP
                assert all(
                    sum(shards) == capacity
                    for shards in zip(*(entry["index_rows_per_layer"] for entry in indices), strict=True)
                )
                prompt = relay_prompt(tokenizer, question["question"])
                sampling = dict(SAMPLING, max_tokens=8) if args.smoke else SAMPLING
                step_seed = seed * 100003 + question["idx"]
                request_id = f"{seed}-{question['idx']}"
                engine.add(request_id, prompt, SamplingParams(seed=step_seed, stream_interval=1, **sampling))
                engine.drain([request_id])
                result = engine.t.pop(request_id)
                first, last = result["engine_first"], result["engine_last"]
                assert first <= last <= time.monotonic() and result["cached"] == 0
                assert 1 <= result["n"] <= sampling["max_tokens"]
                assert result["n"] == 1 or last > first
                phases = ttft_parts(start, encoded, indexed, first)
                text = tokenizer.decode(result["ids"], skip_special_tokens=True)
                rows.append(
                    dict(
                        qi=question["idx"],
                        seed=seed,
                        seed_i=step_seed,
                        question=question["question"],
                        ground_truth=question["ground_truth"],
                        conversation_id=args.conversation,
                        raw_output=text,
                        generated_answer=split_thinking(text)[1] or text.strip(),
                        answer_extraction="historical_beam",
                        prompt_tokens=len(prompt),
                        finish_reason=result["reason"],
                        ttft_s=first - start,
                        decode_s=last - first,
                        n_gen_tokens=result["n"],
                        end_to_end_s=last - start,
                        online_total_s=last - start,
                        prefix_cached_tokens=0,
                        bank_slots=capacity,
                        **phases,
                    )
                )
                print(f"{args.arm} {request_id} TTFT {first - start:.3f}s {phases}", flush=True)

    atomic_write(
        args.output,
        dict(
            rows=rows,
            meta=dict(
                arm=args.arm,
                model=str(export),
                model_provenance=provenance,
                dataset_revision=conversation["dataset_revision"],
                split=conversation["split"],
                conversation_id=args.conversation,
                context_sha256=conversation["context_sha256"],
                vllm=version("vllm"),
                torch=version("torch"),
                active_ranks=devices,
                hardware=dict(
                    name=torch.cuda.get_device_name(0),
                    devices=os.environ.get("CUDA_VISIBLE_DEVICES", "0,1,2,3").split(","),
                ),
                engine=engine_config,
                sampling=SAMPLING,
                cagra=SHARD_SETTINGS,
                cold_conversation=True,
                smoke=args.smoke,
                timing_source="vllm_engine_monotonic_token_timestamps",
            ),
        ),
    )
