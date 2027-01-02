"""Exercise the public custom vLLM interface without a CUDA runtime or model downloads."""

import sys
from types import SimpleNamespace

import numpy as np
import pytest

from inference import ReLayLM
from inference.__main__ import main, read_documents


class Tokenizer:
    eos_token = "!"
    pad_token_id = 0

    def __call__(self, text, *, truncation):
        assert not truncation and text.endswith(self.eos_token)
        return {"input_ids": list(range(1, len(text) + 1))}


@pytest.fixture
def runner(monkeypatch, tmp_path):
    from inference.serving import model

    def expect_export(path):
        assert path == tmp_path

    def load_tokenizer(path):
        assert path == tmp_path / "model"
        return Tokenizer()

    monkeypatch.setattr(model, "check_export", expect_export)
    auto = SimpleNamespace(from_pretrained=load_tokenizer)
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(AutoTokenizer=auto))

    events = []

    class Encoder:
        def __init__(self, path, **kwargs):
            assert path == tmp_path

        def encode_docs(self, ids, masks):
            assert ids.shape == masks.shape and ids.shape[1] == 256
            events.append(("encode", masks.sum(axis=1).tolist()))
            return ("keys", "values")

        def close(self):
            events.append("close")

    class Reader:
        max_model_len = 8192

        def close(self):
            events.append("shutdown")

        @classmethod
        def from_bank(cls, path, *, bank, retrieval, retrieval_temperature, tensor_parallel_size):
            assert path == tmp_path and bank == ("keys", "values")
            events.append(("start", retrieval, retrieval_temperature, tensor_parallel_size))
            return cls()

        def chat_prompt_ids(self, question, *, enable_thinking):
            events.append(("ask", question, enable_thinking))
            return [1, 2]

        def generate(self, ids, **kwargs):
            assert ids == [1, 2]
            events.append(kwargs)
            return {"text": "<think>thinking</think>answer"}

    monkeypatch.setitem(sys.modules, "inference.serving.bank_builder", SimpleNamespace(TrainedBankEncoder=Encoder))
    monkeypatch.setitem(sys.modules, "inference.serving.runtime", SimpleNamespace(RelayVLLM=Reader))
    return events


def test_index_entire_document_and_reuse_reader(tmp_path, runner):
    model = ReLayLM.from_pretrained(tmp_path, retrieval="cagra", retrieval_temperature=0.5)
    with pytest.raises(RuntimeError, match="index"):
        model.generate("Who?")
    model.index(["a" * 1024, "b"])
    assert runner == [("encode", [256, 256, 256, 256, 1, 2]), "close", ("start", "cagra", 0.5, 1)]
    assert model.generate("Who?", seed=5) == "<think>thinking</think>answer"
    model.generate("When?", max_new_tokens=32)
    assert runner[3:] == [
        ("ask", "Who?", True),
        {"max_new_tokens": 4096, "temperature": 0.6, "seed": 5},
        ("ask", "When?", True),
        {"max_new_tokens": 32, "temperature": 0.6, "seed": None},
    ]
    with pytest.raises(RuntimeError, match="fresh process"):
        model.index(["other documents"])
    with pytest.raises(ValueError, match="8192"):
        model.generate("When?", max_new_tokens=8191)


@pytest.mark.parametrize("backend,minimum", [("exact", 64), ("cagra", 256)])
@pytest.mark.parametrize("tp", [1, 2, 4])
def test_validate_documents_before_loading_gpu(tmp_path, runner, backend, minimum, tp):
    minimum *= tp
    model = ReLayLM.from_pretrained(tmp_path, retrieval=backend, tensor_parallel_size=tp)
    with pytest.raises(TypeError, match="iterable"):
        model.index("a single document")
    with pytest.raises(ValueError, match="nonempty"):
        model.index([" "])
    with pytest.raises(ValueError, match=str(minimum)):
        model.index(["x" * (minimum - 2)])
    assert not runner
    model.index(["x" * (minimum - 1)])
    assert runner[-1] == ("start", backend, 0.75, tp)


@pytest.mark.parametrize("tp_arg", ["--tp", "--tensor-parallel-size"])
def test_cli(tmp_path, runner, monkeypatch, capsys, tp_arg):
    data = tmp_path / "docs.jsonl"
    data.write_text('{"text":"' + "x" * 127 + '"}\n')
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "inference",
            "--export",
            str(tmp_path),
            "--documents",
            str(data),
            tp_arg,
            "2",
            "--question",
            "Who?",
            "--question",
            "When?",
            "--temperature",
            "0",
            "--seed",
            "1",
        ],
    )
    main()
    assert runner[2] == ("start", "exact", 0.75, 2)
    assert runner[3] == ("ask", "Who?", True)
    assert runner[5] == ("ask", "When?", True)
    assert runner[-1] == "shutdown"
    assert runner[6] == {"max_new_tokens": 4096, "temperature": 0, "seed": 1}
    assert capsys.readouterr().out.splitlines() == ["<think>thinking</think>answer"] * 2


@pytest.mark.parametrize("bad", ["bad JSON", "{}", '{"text": " "}', "null"])
def test_invalid_jsonl_reports_location(tmp_path, bad):
    path = tmp_path / "documents"
    path.write_text('{"text": "ok"}\n\n' + bad)
    with pytest.raises(ValueError, match="documents:3:"):
        list(read_documents(path))


@pytest.mark.parametrize("backend,expected", [("exact", "dense_exact"), ("cagra", "cagra")])
def test_static_bank_adapter(monkeypatch, tmp_path, backend, expected):
    # Use the real factory while keeping all vLLM setup in-process and mocked.
    from inference.serving import runtime

    env = {}
    monkeypatch.setattr(runtime, "os", SimpleNamespace(environ=env))
    block = {
        "trained": True,
        "search_backend": expected,
        "bank_start": 0,
        "bank_slots": 256,
        "retrieval_temperature": 0.75,
        "bank_key_dtype": "torch.bfloat16",
        "bank_value_dtype": "torch.bfloat16",
    }

    class Stub(runtime.RelayVLLM):
        def __init__(self, model, **options):
            assert model == tmp_path / "model"
            assert options["capacity"] == 256 and options["bank"][0] is keys
            assert options["retrieval"] == "cagra"
            assert options["cagra_candidates"] == options["cagra_itopk"] == 256
            assert env["RELAY_RETRIEVAL_TEMPERATURE"] == "0.75"
            assert env["RELAY_BACKEND"] == backend
            assert env["RELAY_CAGRA_PROFILE"] == "multihop"
            self.blocks_by_rank = [[block]]

    keys, values = np.zeros((2, 256, 1024), dtype=np.int8)
    bank = (keys, values)
    assert Stub.from_bank(tmp_path, bank=bank, retrieval=backend).trained_weights_loaded
    block["retrieval_temperature"] = 1.0
    with pytest.raises(RuntimeError, match="temperature"):
        Stub.from_bank(tmp_path, bank=bank, retrieval=backend)
    block["trained"] = False
    with pytest.raises(RuntimeError, match="weights"):
        Stub.from_bank(tmp_path, bank=bank, retrieval=backend)


@pytest.mark.parametrize("bundled", [True, False])
def test_trained_encoder_offline(tmp_path, bundled):
    """Load a real tiny Qwen3 tower from bundled or legacy configuration."""
    import json

    torch = pytest.importorskip("torch")
    from safetensors.torch import save_file
    from transformers import AutoModel, Qwen3Config

    from inference import TrainedBankEncoder

    config = Qwen3Config(
        hidden_size=8,
        head_dim=4,
        num_hidden_layers=1,
        num_attention_heads=2,
        num_key_value_heads=1,
        intermediate_size=16,
        vocab_size=16,
    )
    source = AutoModel.from_config(config, dtype=torch.bfloat16, attn_implementation="sdpa").eval()
    tensors = source.state_dict()
    tensors["retrieval_k_proj"] = torch.eye(8, dtype=torch.bfloat16)
    tensors["retrieval_v_proj"] = torch.eye(8, dtype=torch.bfloat16)
    tensors["retrieval_k_norm"] = torch.ones(8, dtype=torch.bfloat16)
    if not bundled:
        # The original export also used an older prefix for the encoder projections.
        tensors = {name.replace("retrieval_", "mem_"): value for name, value in tensors.items()}
    save_file(tensors, tmp_path / "encoder.safetensors")
    config_dir = tmp_path / "config-only"
    meta = {"embed_model_id": str(config_dir)}
    if bundled:
        meta["encoder_config"] = config.to_dict()
    else:
        config.save_pretrained(config_dir)
    (tmp_path / "meta.json").write_text(json.dumps(meta))

    encoder = TrainedBankEncoder(tmp_path, device="cpu", doc_len=4, docs_per_batch=1)
    try:
        ids = torch.tensor([[1, 2, 3, 0]])
        valid = ids != 0
        keys, values = encoder.encode_docs(ids, valid)
        with torch.inference_mode():
            expected = source(
                input_ids=ids,
                attention_mask=valid[:, None, None, :].expand(1, 1, 4, 4),
                use_cache=False,
            ).last_hidden_state[valid]
        assert keys.shape == values.shape == (3, 8)
        torch.testing.assert_close(values, expected, rtol=0, atol=0)
    finally:
        encoder.close()


@pytest.mark.parametrize("tp", [0, -1, 1.5, True])
def test_invalid_tensor_parallelism(tmp_path, tp):
    with pytest.raises(ValueError, match="positive integer"):
        ReLayLM.from_pretrained(tmp_path, tensor_parallel_size=tp)


@pytest.mark.parametrize("backend,expected", [("exact", "dense_exact"), ("cagra", "cagra")])
def test_tensor_parallel_bank(tmp_path, monkeypatch, backend, expected):
    """Exercise the real bank handoff with CPU tensors and a stand-in vLLM executor."""
    import os
    from pathlib import Path

    torch = pytest.importorskip("torch")
    from inference.serving import runtime

    env = {}
    monkeypatch.setattr(runtime, "os", SimpleNamespace(environ=env, getenv=env.get, path=os.path))
    keys = torch.zeros((513, 1024), dtype=torch.bfloat16)
    values = torch.ones_like(keys)
    staged = []
    ranks = [
        [
            {
                "trained": True,
                "profile": (backend, "multihop"),
                "search_backend": expected,
                "bank_start": rank * 256,
                "bank_slots": 256 + rank,
                "bank_key_dtype": "torch.bfloat16",
                "bank_value_dtype": "torch.bfloat16",
                "retrieval_temperature": 0.75,
                "cagra_dataset_bytes": 1024,
            }
        ]
        for rank in range(2)
    ]

    class Executor:
        def __init__(self, **options):
            assert options["tensor_parallel_size"] == 2
            assert options["distributed_executor_backend"] == "mp"
            assert runtime.os.environ["VLLM_WORKER_MULTIPROC_METHOD"] == "spawn"
            assert runtime.os.environ["NCCL_NVLS_ENABLE"] == "0"
            overrides = options["hf_overrides"]
            assert overrides["retrieval_bank_shard"] and overrides["retrieval_capacity"] == 513
            path = Path(overrides["retrieval_bank_path"])
            assert path.is_absolute()
            staged.append(path)
            payload = torch.load(path, mmap=True, map_location="cpu", weights_only=True)
            assert torch.equal(payload["keys"], keys) and torch.equal(payload["values"], values)

        def get_tokenizer(self):
            return Tokenizer()

        def collective_rpc(self, callback):
            assert staged[-1].is_file()
            return ranks

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Executor))

    def load():
        return runtime.RelayVLLM.from_bank(
            tmp_path,
            bank=(keys, values),
            retrieval=backend,
            tensor_parallel_size=2,
        )

    reader = load()
    assert reader.tensor_parallel_size == 2 and reader.trained_weights_loaded
    assert not staged[-1].exists()
    ranks[1][0]["bank_start"] = 0
    with pytest.raises(RuntimeError, match="shard on rank 1"):
        load()
    ranks[1][0]["bank_start"] = 256
    ranks[1][0]["trained"] = False
    assert not reader.trained_weights_loaded
    with pytest.raises(RuntimeError, match="weights on rank 1"):
        load()
    ranks.pop()
    with pytest.raises(RuntimeError, match="2 tensor-parallel ranks"):
        load()
    assert all(not path.exists() for path in staged)


def test_failed_worker_load_cleans_up_staged_bank(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    from inference.serving import runtime

    monkeypatch.setattr(runtime, "os", SimpleNamespace(environ={}))
    staged = []

    class Broken(runtime.RelayVLLM):
        def __init__(self, model, *, bank, bank_path, **kwargs):
            assert bank is None and bank_path.is_file()
            staged.append(bank_path)
            raise RuntimeError("worker failed")

    data = torch.empty((128, 1024), dtype=torch.bfloat16)
    with pytest.raises(RuntimeError, match="worker failed"):
        Broken.from_bank(tmp_path, bank=(data, data), tensor_parallel_size=2)
    assert not staged[0].exists()


def test_single_gpu_bank_uses_local_model_plugin(tmp_path, monkeypatch):
    from inference.serving import runtime

    monkeypatch.setattr(runtime, "os", SimpleNamespace(environ={}))
    bank = np.zeros((2, 64, 1024), dtype=np.float32)
    pending = []

    class Executor:
        def __init__(self, **options):
            assert len(pending) == 1
            assert options["tensor_parallel_size"] == 1
            assert options["distributed_executor_backend"] == "uni"
            assert not options["hf_overrides"]["retrieval_bank_shard"]
            assert options["hf_overrides"]["retrieval_bank_path"] is None

        def get_tokenizer(self):
            return Tokenizer()

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Executor))
    plugin = SimpleNamespace(set_pending_retrieval_bank=lambda k, v: pending.append((k, v)))
    monkeypatch.setitem(sys.modules, "inference.vllm.model", plugin)
    monkeypatch.setattr(runtime.RelayVLLM, "refresh_block_info", lambda _: None)
    runtime.RelayVLLM(tmp_path, capacity=64, bank=bank)
    assert np.array_equal(pending[0], bank)

def test_worker_defaults_respect_explicit_nccl_settings(monkeypatch):
    from inference.serving import runtime

    env = {}
    monkeypatch.setattr(runtime, "os", SimpleNamespace(environ=env))
    runtime._configure_workers(1)
    assert "NCCL_NVLS_ENABLE" not in env
    env["NCCL_NVLS_ENABLE"] = "1"
    runtime._configure_workers(2)
    assert env["NCCL_NVLS_ENABLE"] == "1"
