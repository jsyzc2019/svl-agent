"""A vLLM reader whose retrieval index can change between turns."""

from pathlib import Path

from data.corpus.chunks import chunk_docs
from inference.serving.runtime import configure_retrieval, temporary_bank_path
from inference.serving.validation import check_export, validate_tp
from utils.artifacts.checkpoint_names import ARCHITECTURE

TOP_K = 64
CANDIDATES = 256
RETRIEVAL_TEMPERATURE = 0.75


def _partition(rows, rank, world):
    """Split each new window once. Earlier shards never move between devices."""
    return slice(rows * rank // world, rows * (rank + 1) // world)


def _install(worker, previous, source):
    """Run on every vLLM worker, outside generation and CUDA graph capture."""
    import torch

    from inference.vllm.cagra import _BANKS

    world = len(previous)
    group, rank = None, 0
    if world > 1:
        from vllm.distributed import get_tp_group

        group = get_tp_group()
        if group.world_size != world:
            raise RuntimeError("Reader and retrieval bank have different tensor parallel sizes")
        rank = group.rank_in_group

    (block,) = worker.get_model().retrieval_blocks()
    with torch.inference_mode():
        torch.cuda.synchronize()
        if block.cagra is not None:
            # The plugin keeps each index alive in a process-wide registry.
            _BANKS.pop(block.cagra_handle)
            block.cagra = None
            block.cagra_handle = -1

        if source is None:
            # The empty bank writes zero on every rank before the first update.
            block.bank_k = block.bank_k.new_zeros((TOP_K, block.k_dim))
            block.bank_v = block.bank_v.new_zeros((TOP_K, block.v_dim))
            block.retrieval = "exact"
            block.bank_group = None
            block.bank_start = 0
            block.global_capacity = block.capacity = TOP_K
            return rank, 0

        if world > 1:
            data = torch.load(source, map_location="cpu", mmap=True, weights_only=True)
            keys, values = data["keys"], data["values"]
        else:
            keys, values = source
        shard = _partition(len(keys), rank, world)
        k = keys[shard].to(block.bank_k.device)
        v = values[shard].to(block.bank_v.device)
        block.bank_k = torch.cat((block.bank_k, k)) if previous[rank] else k
        block.bank_v = torch.cat((block.bank_v, v)) if previous[rank] else v
        block.capacity = len(block.bank_k)
        block.global_capacity = sum(previous) + len(keys)
        block.bank_start = sum(previous[:rank]) + shard.start
        block.retrieval = "cagra"
        # The retrieval op gathers local scores, picks the global top 64,
        # then reduces the weighted reads so all ranks get the same residual.
        block.bank_group = group
        torch.cuda.empty_cache()
        block.build_cagra()
        torch.cuda.synchronize()
        index = block.cagra
        if (
            index.backend != "cagra"
            or index.n != block.capacity
            or index.group is not group
            or index.softmax_temperature != RETRIEVAL_TEMPERATURE
        ):
            raise RuntimeError(f"Unexpected CAGRA index on rank {rank}")
        return rank, index.n


class LiveReader:
    """Own one eager vLLM reader, its growing bank and the trained encoder."""

    max_model_len = 40960

    @classmethod
    def validate_window(cls, window_tokens, tensor_parallel_size):
        validate_tp(tensor_parallel_size)
        minimum = CANDIDATES * tensor_parallel_size
        if not minimum <= window_tokens <= cls.max_model_len:
            raise ValueError(
                f"window_tokens must be between {minimum} and {cls.max_model_len} "
                f"for {tensor_parallel_size} GPU(s)"
            )

    def __init__(self, export_dir, *, tensor_parallel_size=1):
        export = Path(export_dir).expanduser()
        check_export(export)

        # Select the retrieval implementation before importing vLLM.
        configure_retrieval("cagra", RETRIEVAL_TEMPERATURE, tensor_parallel_size=tensor_parallel_size)
        from vllm import LLM

        from inference.serving.bank_builder import TrainedBankEncoder

        self.min_bank_slots = CANDIDATES * tensor_parallel_size
        self._rank_slots = [0] * tensor_parallel_size
        # CUDA graphs would capture a stale index handle after a bank change.
        self.llm = LLM(
            model=str(export / "model"),
            tensor_parallel_size=tensor_parallel_size,
            distributed_executor_backend="mp" if tensor_parallel_size > 1 else "uni",
            dtype="bfloat16",
            max_model_len=self.max_model_len,
            kv_cache_memory_bytes=8 * 2**30,
            max_num_seqs=1,
            max_num_batched_tokens=8192,
            enable_chunked_prefill=True,
            enable_prefix_caching=True,
            enforce_eager=True,
            disable_log_stats=True,
            hf_overrides={
                "architectures": [ARCHITECTURE],
                "retrieval_capacity": TOP_K,
                "retrieval_backend": "exact",
                "retrieval_masked_bank": False,
                "retrieval_top_k": TOP_K,
                "retrieval_cagra_itopk": CANDIDATES,
                "retrieval_cagra_candidates": CANDIDATES,
            },
        )
        trained = self.llm.collective_rpc(
            lambda w: (
                w.get_model().retrieval_weights_loaded,
                [b.layer_idx for b in w.get_model().retrieval_blocks()],
            )
        )
        if trained != [(True, [34])] * tensor_parallel_size:
            raise RuntimeError(f"Expected trained retrieval layer 34 on every worker, got {trained}")
        self.tokenizer = self.llm.get_tokenizer()
        self.encoder = TrainedBankEncoder(export, compile=False)

    def generate(self, prompt_ids, *, cache_salt, **sampling):
        from vllm import SamplingParams

        prompt = {"prompt_token_ids": prompt_ids, "cache_salt": cache_salt}
        params = SamplingParams(top_p=0.95, top_k=20, detokenize=False, **sampling)
        (result,) = self.llm.generate([prompt], params, use_tqdm=False)
        return list(result.outputs[0].token_ids)

    def close(self):
        self.encoder.close()
        self.llm.llm_engine.engine_core.shutdown()

    def clear(self):
        self._update_bank(None, 0)

    def append(self, documents):
        ids, valid, _, _ = chunk_docs(self.tokenizer, documents, chunk=256, max_chunks=None)
        keys, values = self.encoder.encode_docs(ids, valid)
        if keys.device.type != "cpu" or values.device.type != "cpu":
            raise ValueError("Expected host tensors from the bank encoder")
        if keys.shape != values.shape or sum(self._rank_slots) + len(keys) < self.min_bank_slots:
            raise ValueError(f"CAGRA needs matching keys and values and at least {CANDIDATES} slots per GPU")
        if len(self._rank_slots) == 1:
            return self._update_bank((keys, values), len(keys))
        # RPC carries only a file path and counts. Each worker copies its
        # part of the new window before the temporary file is released.
        with temporary_bank_path(keys, values) as path:
            return self._update_bank(str(path), len(keys))

    def _update_bank(self, source, rows):
        if self.llm.llm_engine.has_unfinished_requests():
            raise RuntimeError("Cannot replace the bank during generation")
        world = len(self._rank_slots)
        expected = [0] * world
        if source is not None:
            for rank, old in enumerate(self._rank_slots):
                shard = _partition(rows, rank, world)
                expected[rank] = old + shard.stop - shard.start
        results = self.llm.collective_rpc(_install, args=(self._rank_slots, source))
        if sorted(results) != list(enumerate(expected)):
            raise RuntimeError(f"Unexpected bank sizes across workers: {results}, expected {expected}")
        self._rank_slots = expected
        return sum(expected)
