"""Serve a trained ReLay-LM using the local vLLM plugin with per-query timing.

    from inference import RelayVLLM
    eng = RelayVLLM.from_bank(export_dir, bank=(keys, values), retrieval="exact")
    r = eng.generate(prompt_token_ids, max_new_tokens=4096, temperature=0.6, seed=1)
    r["text"], r["token_ids"], r["timing"]

CAGRA (``retrieval="cagra"``): the bank must exist before the engine starts (the index is baked into captured CUDA
graphs): pass ``bank=(keys, values)`` to the constructor (capacity == number of slots); it cannot be refilled.
Exact retrieval with ``masked=True`` keeps a fixed-capacity buffer whose first n slots are valid and can be refilled
per query with ``set_bank`` (n <= capacity), in place and graph-safe.

Timing fields, in seconds unless noted:
  prefill_s (add_request -> first token), decode_s (first -> last token; vLLM stops at EOS, so this is already
  EOS-terminated), decode_s_effective (== decode_s), end_to_end_s (add_request -> last token), n_gen_tokens,
  eos_ratio (n_gen / (max_new_tokens - 1), the TPU convention), per_token_decode_s,
  decode_s_fixed_length_equiv (per_token_decode_s * (max_new_tokens - 1)), decode_tokens_per_s, finish_reason.
Callers add per_query_retrieval_s / encode_s / index_build_s from their own timers.
"""

import os
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from inference.serving.validation import validate_retrieval, validate_tp
from utils.artifacts.checkpoint_names import ARCHITECTURE, normalize_keys

GIB = 1 << 30


@contextmanager
def temporary_bank_path(keys, values):
    """Give local workers a memory-mappable host bank until they finish loading."""
    import torch

    with TemporaryDirectory(prefix="relay-bank-") as directory:
        path = Path(directory).resolve() / "bank.pt"
        torch.save({"keys": keys.detach().cpu(), "values": values.detach().cpu()}, path)
        yield path


def _configure_workers(tensor_parallel_size):
    """Prepare the local executor before vLLM imports its CUDA backends."""
    os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
    os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")
    if tensor_parallel_size > 1:
        # The encoder may have already initialized CUDA in the parent.
        os.environ["VLLM_WORKER_MULTIPROC_METHOD"] = "spawn"
        # Some H100 containers expose NVLink without NVSwitch multicast.
        # Let NCCL choose a regular transport unless the user opts into NVLS.
        os.environ.setdefault("NCCL_NVLS_ENABLE", "0")
        # Large CUDA graphs can take longer than vLLM's default five seconds to release.
        os.environ.setdefault("VLLM_WORKER_SHUTDOWN_TIMEOUT_SECONDS", "20")


def configure_retrieval(retrieval, retrieval_temperature, *, slots=None, tensor_parallel_size=1):
    """Select retrieval before the plugin is imported by vLLM and its workers."""
    validate_retrieval(retrieval, retrieval_temperature, slots, tensor_parallel_size=tensor_parallel_size)
    if retrieval == "cagra" and os.environ.get("RELAY_SEARCH") == "dense_exact":
        raise RuntimeError("Unset RELAY_SEARCH to use CAGRA")
    _configure_workers(tensor_parallel_size)
    # The unsharded exact op fixes the softmax temperature at 1. Both backends
    # use the temperature-aware read with distinct search adapters.
    os.environ.update(
        RELAY_RETRIEVAL_TEMPERATURE=str(retrieval_temperature),
        RELAY_BACKEND=retrieval,
        RELAY_CAGRA_PROFILE="multihop",
        RELAY_CAGRA_DIRECT_INT8="0",
        RELAY_CAGRA_DATASET_DTYPE="fp16",
        RELAY_CAGRA_NORM_DIMS="128",
    )


class RelayVLLM:
    @classmethod
    def from_bank(
        cls,
        export_dir,
        *,
        bank,
        retrieval="exact",
        retrieval_temperature=0.75,
        enforce_eager=False,
        tensor_parallel_size=1,
    ):
        """Start a reader with a static, encoded corpus sharded across TP ranks.

        The plugin selects the search adapter on import. Use a fresh process
        for each bank, and call this before importing vLLM.
        """
        keys, values = bank
        if keys.shape != values.shape or keys.ndim != 2 or keys.shape[1] != 1024:
            raise ValueError("Expected matching [slots, 1024] keys and values")
        slots = len(keys)
        configure_retrieval(
            retrieval, retrieval_temperature, slots=slots, tensor_parallel_size=tensor_parallel_size
        )
        staging = temporary_bank_path(keys, values) if tensor_parallel_size > 1 else nullcontext()
        with staging as path:
            engine = cls(
                Path(export_dir) / "model",
                capacity=slots,
                enforce_eager=enforce_eager,
                bank=bank if path is None else None,
                bank_path=path,
                tensor_parallel_size=tensor_parallel_size,
                retrieval="cagra",
                cagra_itopk=256,
                cagra_candidates=256,
            )
        if len(engine.blocks_by_rank) != tensor_parallel_size:
            raise RuntimeError(f"Expected {tensor_parallel_size} tensor-parallel ranks")
        expected = "dense_exact" if retrieval == "exact" else "cagra"
        for rank, blocks in enumerate(engine.blocks_by_rank):
            if len(blocks) != 1 or not blocks[0]["trained"]:
                raise RuntimeError(f"Expected one block with trained retrieval weights on rank {rank}")
            block = blocks[0]
            start = slots * rank // tensor_parallel_size
            end = slots * (rank + 1) // tensor_parallel_size
            if block["bank_start"] != start or block["bank_slots"] != end - start:
                raise RuntimeError(f"Incorrect document bank shard on rank {rank}")
            if (
                block["search_backend"] != expected
                or block["bank_key_dtype"] != "torch.bfloat16"
                or block["bank_value_dtype"] != "torch.bfloat16"
            ):
                raise RuntimeError(f"Unexpected retrieval backend or bank precision on rank {rank}")
            if block["retrieval_temperature"] != retrieval_temperature:
                raise RuntimeError(f"Unexpected retrieval temperature on rank {rank}")
        return engine

    @classmethod
    def from_rl300_tp2(cls, export_dir, bank_path, *, backend="exact", audit=False):
        """Open a trained, static, sharded bank. Use one reader per fresh process."""
        import json

        from inference.serving.validation import check_export, digest, reader_hashes

        if backend not in ("exact", "exact-direct", "exact-tiled-direct"):
            raise ValueError("Expected an exact TP2 reader")
        export, bank = Path(export_dir), Path(bank_path)
        meta = check_export(export)
        info = json.loads(bank.with_suffix(".json").read_text())
        source = info["source"]
        hashes = normalize_keys(source.get("reader_sha256") or {})
        if (
            info.get("data_kind") != "cohort"
            or info.get("slots", 0) < 128
            or source.get("rl_sha256") != meta["rl_sha256"]
            or hashes != reader_hashes(export)
            or source.get("encoder_sha256") != digest(export / "encoder.safetensors")
            or info.get("bank_sha256") != digest(bank)
        ):
            raise ValueError("Expected a matching, unmodified RL300 corpus bank")

        # The plugin exposes its TP score exchange only through the sharded
        # CagraBank interface. Select the exhaustive adapter before importing vLLM.
        os.environ.update(
            RELAY_BACKEND=backend,
            RELAY_CAGRA_PROFILE="selected",
            RELAY_AUDIT="1" if audit else "0",
            RELAY_VERIFY="1",
            RELAY_TIME_BANK_SETUP="1",
            RELAY_RETRIEVAL_TEMPERATURE="1.0",
            VLLM_WORKER_MULTIPROC_METHOD="spawn",
            VLLM_USE_FLASHINFER_SAMPLER="0",
            NCCL_NVLS_ENABLE="0",
            TOKENIZERS_PARALLELISM="false",
        )
        engine = cls(
            export / "model",
            capacity=info["slots"],
            tensor_parallel_size=2,
            retrieval="cagra",
            bank_path=bank,
            cagra_candidates=64,
            max_model_len=512,
            max_num_batched_tokens=256,
            kv_cache_gib=1.0,
            gpu_memory_utilization=0.85,
            tp2_decode_graph=True,
        )
        from inference.vllm.profiling import inspect_worker

        workers = engine.llm.collective_rpc(inspect_worker)
        expected = "dense_exact" if backend == "exact" else backend
        slots = info["slots"]
        if len(workers) != 2 or any(len(w["blocks"]) != 1 for w in workers):
            raise RuntimeError("Expected one retrieval block on each of two TP ranks")
        for rank, worker in enumerate(workers):
            block = worker["blocks"][0]
            start, end = slots * rank // 2, slots * (rank + 1) // 2
            if (
                not block["trained"]
                or block["layer"] != 34
                or block["backend"] != expected
                or block.get("reader_sha256") != hashes
                or block["start"] != start
                or block["slots"] != end - start
                or block["bank_key_dtype"] != "torch.bfloat16"
                or block["bank_value_dtype"] != "torch.bfloat16"
            ):
                raise RuntimeError(f"Unexpected RL300 retrieval reader or bank on rank {rank}")
        engine.tp2_workers = workers
        return engine

    def __init__(
        self,
        model_dir,
        capacity,
        retrieval="exact",
        masked=False,
        bank=None,
        max_model_len=8192,
        kv_cache_gib=4.0,
        gpu_memory_utilization=0.9,
        top_k=64,
        cagra_itopk=1024,
        cagra_candidates=512,
        bank_int8=False,
        max_num_batched_tokens=2048,
        seed=0,
        enforce_eager=False,
        tensor_parallel_size=1,
        bank_path=None,
        tp2_decode_graph=False,
    ):
        validate_tp(tensor_parallel_size)
        _configure_workers(tensor_parallel_size)
        from vllm import LLM

        assert retrieval in ("exact", "cagra")
        if tensor_parallel_size > 1 and (retrieval != "cagra" or masked):
            raise ValueError("TP bank sharding requires unmasked CAGRA retrieval")
        if tensor_parallel_size > 1 and (bank_path is None or bank is not None):
            raise ValueError("TP bank sharding requires bank_path (torch.save keys/values), not bank tensors")
        if retrieval == "cagra":
            assert bank_path is not None or (bank is not None and bank[0].shape[0] == capacity), (
                "CAGRA needs the full bank before engine start"
            )
            assert not masked
        if bank is not None:
            from inference.vllm.model import set_pending_retrieval_bank

            set_pending_retrieval_bank(*bank)
        t0 = time.perf_counter()
        compilation = {}
        if tensor_parallel_size > 1:
            # Use vLLM collectives without a separate FlashInfer JIT build for NVSwitch.
            compilation["pass_config"] = {"fuse_allreduce_rms": False}
        if tp2_decode_graph:
            compilation["cudagraph_capture_sizes"] = [1]
        self.llm = LLM(
            model=str(model_dir),
            distributed_executor_backend="mp" if tensor_parallel_size > 1 else "uni",
            **({"compilation_config": compilation} if compilation else {}),
            tensor_parallel_size=tensor_parallel_size,
            dtype="bfloat16",
            max_model_len=max_model_len,
            gpu_memory_utilization=gpu_memory_utilization,
            kv_cache_memory_bytes=int(kv_cache_gib * GIB),
            enable_prefix_caching=False,
            seed=seed,
            max_num_seqs=1,
            max_num_batched_tokens=max_num_batched_tokens,
            enforce_eager=enforce_eager,
            hf_overrides=dict(
                architectures=[ARCHITECTURE],
                retrieval_capacity=capacity,
                retrieval_backend=retrieval,
                retrieval_masked_bank=masked,
                retrieval_top_k=top_k,
                retrieval_bank_path=str(os.path.abspath(bank_path)) if bank_path else None,
                retrieval_bank_shard=tensor_parallel_size > 1,
                retrieval_bank_int8=bank_int8,
                retrieval_cagra_itopk=cagra_itopk,
                retrieval_cagra_candidates=cagra_candidates,
            ),
        )
        self.start_s = time.perf_counter() - t0
        self.tokenizer = self.llm.get_tokenizer()
        self.max_model_len = max_model_len
        self.tensor_parallel_size = tensor_parallel_size
        self.retrieval, self.capacity = retrieval, capacity
        self.refresh_block_info()

    def close(self):
        """Stop the local engine and its workers before interpreter shutdown."""
        self.llm.llm_engine.engine_core.shutdown()

    def refresh_block_info(self):
        info = self.llm.collective_rpc(
            lambda w: [
                dict(
                    retrieval_temperature=getattr(getattr(b, "cagra", None), "softmax_temperature", 1.0),
                    layer=b.layer_idx,
                    trained=bool(getattr(w.get_model(), "retrieval_weights_loaded", False)),
                    bank_key_dtype=str(b.bank_k.dtype),
                    bank_value_dtype=str(b.bank_v.dtype),
                    cagra_norm_dims=getattr(getattr(b, "cagra", None), "norm_dims", None),
                    profile=getattr(getattr(b, "cagra", None), "relay_profile", None),
                    search_backend=getattr(getattr(b, "cagra", None), "backend", "cagra"),
                    cagra_quantized=getattr(getattr(b, "cagra", None), "quantized", None),
                    cagra_search_scale=float(b.cagra.search_scale.item())
                    if b.cagra and getattr(b.cagra, "backend", "cagra") == "cagra"
                    else None,
                    bank_slots=getattr(b, "bank_active_slots", b.capacity),
                    bank_capacity_slots=b.capacity,
                    bank_start=getattr(b, "bank_start", 0),
                    bank_bytes=sum(
                        t.numel() * t.element_size()
                        for n, t in b.named_buffers()
                        if n in ("bank_k", "bank_v", "bank_k_scale", "bank_v_scale")
                    ),
                    cagra_dataset_bytes=(b.cagra.dataset.numel() * b.cagra.dataset.element_size())
                    if b.cagra
                    else 0,
                    cagra_build_s=getattr(getattr(b, "cagra", None), "build_s", None),
                    build_key_offload=getattr(b.cagra, "build_key_offload", False),
                    key_offload_s=getattr(b.cagra, "key_offload_s", None),
                    key_restore_s=getattr(b.cagra, "key_restore_s", None),
                    keys_roundtrip_exact=getattr(b.cagra, "keys_roundtrip_exact", None),
                    build_memory_stages=getattr(b.cagra, "build_memory_stages", []),
                )
                for b in w.get_model().retrieval_blocks()
            ]
        )
        if os.getenv("RELAY_BACKEND"):
            expected = (os.environ["RELAY_BACKEND"], os.environ["RELAY_CAGRA_PROFILE"])
            if any(tuple(b["profile"] or ()) != expected for rank in info for b in rank):
                raise RuntimeError("Unexpected ReLay vLLM plugin search profile")
        if not info or any(not blocks for blocks in info):
            raise RuntimeError("The reader requires retrieval blocks on every TP rank")
        self.blocks_by_rank = info
        self.blocks = info[0]
        if self.retrieval == "cagra" and any(
            b["cagra_dataset_bytes"] == 0 and b["search_backend"] == "cagra"
            for blocks in info
            for b in blocks
        ):
            raise RuntimeError("CAGRA retrieval bank dataset was not loaded")

    @property
    def trained_weights_loaded(self):
        return all(b["trained"] for rank in self.blocks_by_rank for b in rank)

    def set_bank(self, keys, values):
        """Refill the (masked, exact) bank in place. keys already normalised with retrieval_k_norm."""
        import torch

        assert self.retrieval == "exact"
        torch.cuda.synchronize()
        self.llm.collective_rpc(lambda w: w.get_model().set_retrieval_bank(keys, values))

    def chat_prompt_ids(self, user_text, enable_thinking=True):
        text = self.tokenizer.apply_chat_template(
            [{"role": "user", "content": user_text}],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=enable_thinking,
        )
        return self.tokenizer(text)["input_ids"]

    def generate(
        self,
        prompt_token_ids,
        max_new_tokens=4096,
        temperature=0.6,
        top_p=0.95,
        top_k=20,
        seed=None,
        logprobs=None,
        request_id=None,
        ignore_eos=False,
    ):
        import torch
        from vllm import SamplingParams

        engine = self.llm.llm_engine
        sp = SamplingParams(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k if temperature > 0 else -1,
            max_tokens=max_new_tokens,
            seed=seed,
            logprobs=logprobs,
            ignore_eos=ignore_eos,
        )
        rid = request_id or f"q{time.perf_counter_ns()}"
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        engine.add_request(rid, {"prompt_token_ids": list(prompt_token_ids)}, sp)
        t_first = t_last = None
        out = None
        while engine.has_unfinished_requests():
            for o in engine.step():
                if o.request_id != rid:
                    continue
                n = len(o.outputs[0].token_ids)
                now = time.perf_counter()
                if t_first is None and n >= 1:
                    t_first = now
                out = o
                if o.finished:
                    t_last = now
        assert out is not None and t_first is not None and t_last is not None
        c = out.outputs[0]
        n = len(c.token_ids)
        decode_s = t_last - t_first
        per_tok = decode_s / (n - 1) if n > 1 else 0.0
        timing = dict(
            prefill_s=t_first - t0,
            decode_s=decode_s,
            decode_s_effective=decode_s,
            end_to_end_s=t_last - t0,
            n_gen_tokens=n,
            n_prompt_tokens=len(prompt_token_ids),
            eos_ratio=n / max(max_new_tokens - 1, 1),
            per_token_decode_s=per_tok,
            decode_s_fixed_length_equiv=per_tok * (max_new_tokens - 1),
            decode_tokens_per_s=((n - 1) / decode_s) if decode_s > 0 else None,
            finish_reason=c.finish_reason,
            max_new_tokens=max_new_tokens,
        )
        return dict(text=c.text, token_ids=list(c.token_ids), logprobs=c.logprobs, timing=timing)
