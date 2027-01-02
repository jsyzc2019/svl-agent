"""Continuous chat behavior without model downloads, CUDA or vLLM."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from relay_harness import ReLayHarness
from relay_harness.chat import vllm_backend
from relay_harness.__main__ import main
from relay_harness.chat.vllm_backend import LiveReader


class Tokenizer:
    eos_token_id = 0
    eos_token = "\0"
    pad_token_id = 1

    def encode(self, text, *, add_special_tokens=False):
        return list(map(ord, text))

    def decode(self, ids, *, skip_special_tokens=False):
        return "".join(map(chr, ids))

    def __call__(self, text, *, truncation=False):
        return {"input_ids": self.encode(text)}


class Reader:
    tokenizer = Tokenizer()
    max_model_len = 40960
    min_bank_slots = 1

    def __init__(self):
        self.requests = []

    def clear(self):
        self.windows = []

    def append(self, documents):
        self.windows.append(documents)
        return sum(len(d) for window in self.windows for d in window)

    def generate(self, prompt_ids, *, cache_salt, **sampling):
        self.requests.append((self.tokenizer.decode(prompt_ids), cache_salt))
        return self.tokenizer.encode("ok") + [self.tokenizer.eos_token_id]


def test_preserve_history_and_invalidate_prefix_on_window_change():
    reader = Reader()
    chat = ReLayHarness(reader, system_prompt="system text", window_tokens=10)
    assert chat.ask("abc") == "ok"
    assert chat.live_tokens == 5 and chat.bank_slots == 0
    chat.ask("def")
    first, second = reader.requests
    assert second[1] == first[1]
    assert second[0].startswith(first[0] + "ok<|im_end|>\n<|im_start|>user\ndef")
    assert reader.windows == [["user: abc", "assistant: ok", "user: def", "assistant: ok"]]
    assert chat.live_tokens == 0 and chat.bank_slots > 0
    chat.ask("abc")
    third = reader.requests[-1]
    assert third[0] == first[0] and third[1] != first[1]
    chat.reset()
    assert chat.bank_slots == 0 and reader.windows == []
    chat.ask("abc")
    assert reader.requests[-1][1] not in {third[1], first[1]}


def test_boundary_after_user_message_precedes_next_generation():
    reader = Reader()
    chat = ReLayHarness(reader, window_tokens=6)
    chat.ask("abc")
    chat.ask("def")
    assert reader.windows == [["user: abc", "assistant: ok", "user: def"]]
    assert "def" not in reader.requests[-1][0]
    assert reader.requests[0][1] != reader.requests[1][1]
    assert chat.live_tokens == 2
    chat.ask("next")
    assert reader.windows[-1] == ["assistant: ok", "user: next"]


def test_model_limit_includes_chat_template_and_output_reserve():
    reader = Reader()
    reader.max_model_len = 200
    chat = ReLayHarness(reader, window_tokens=180)
    chat.ask("a", max_new_tokens=10)
    with pytest.raises(ValueError, match="budget"):
        chat.ask("b", max_new_tokens=180)
    assert not reader.windows and chat.live_tokens == 3
    chat.ask("b", max_new_tokens=10)
    assert reader.windows == [["user: a", "assistant: ok"]]
    assert all(len(prompt) + 10 <= reader.max_model_len for prompt, _ in reader.requests)


def test_failed_index_requires_reset(monkeypatch):
    reader = Reader()
    chat = ReLayHarness(reader, window_tokens=4)

    def fail(_):
        raise RuntimeError("index failed")

    monkeypatch.setattr(reader, "append", fail)
    with pytest.raises(RuntimeError, match="index failed"):
        chat.ask("ab")
    with pytest.raises(RuntimeError, match="reset"):
        chat.ask("b")
    chat.reset()
    assert chat.ask("a") == "ok"


def test_small_first_window_survives_excess_output_reserve():
    reader = Reader()
    reader.max_model_len = 512
    reader.min_bank_slots = 256
    chat = ReLayHarness(reader, window_tokens=256)
    chat.ask("a", max_new_tokens=10)
    with pytest.raises(ValueError, match="Too little history"):
        chat.ask("b", max_new_tokens=350)
    assert chat.live_tokens == 3 and not reader.windows
    assert chat.ask("b", max_new_tokens=10) == "ok"
    assert reader.requests[1][1] == reader.requests[0][1]


@pytest.mark.parametrize(
    "option,value",
    [("--max-new-tokens", "0"), ("--window-tokens", "255"), ("--window-tokens", "40961"), ("--tp", "0")],
)
def test_invalid_cli_options_fail_before_loading_model(monkeypatch, capsys, option, value):
    monkeypatch.setattr(sys, "argv", ["relay_harness", "--export", "unused", option, value])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2 and option in capsys.readouterr().err


@pytest.mark.parametrize("flag", ["--tp", "--tensor-parallel-size"])
def test_cli_passes_tensor_parallel_size(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["relay_harness", "--export", "unused", flag, "2"])
    monkeypatch.setattr("builtins.input", lambda _: "/quit")
    called = []
    def load(export, **kwargs):
        called.append(kwargs)
        return SimpleNamespace(close=lambda: called.append("shutdown"))

    monkeypatch.setattr(ReLayHarness, "from_pretrained", load)
    main()
    assert called == [{"window_tokens": 32768, "tensor_parallel_size": 2}, "shutdown"]


def test_window_must_fit_one_index_per_rank():
    with pytest.raises(ValueError, match="512"):
        ReLayHarness.from_pretrained("unused", window_tokens=511, tensor_parallel_size=2)


@pytest.mark.parametrize("tp", [1, 2])
def test_chat_uses_eager_vllm_with_salted_prompts(monkeypatch, tmp_path, tp):
    settings = []
    requests = []
    model = SimpleNamespace(
        retrieval_weights_loaded=True, retrieval_blocks=lambda: [SimpleNamespace(layer_idx=34)]
    )
    worker = SimpleNamespace(get_model=lambda: model)

    class Engine:
        def __init__(self, **kwargs):
            assert settings == [("cagra", 0.75, tp)]
            assert kwargs["tensor_parallel_size"] == tp
            assert kwargs["distributed_executor_backend"] == ("mp" if tp > 1 else "uni")
            assert kwargs["model"] == str(tmp_path / "model")
            assert kwargs["enable_prefix_caching"] and kwargs["enforce_eager"]
            assert kwargs["hf_overrides"]["architectures"] == ["ReLayForCausalLM"]

        def get_tokenizer(self):
            return Tokenizer()

        def collective_rpc(self, fn):
            return [fn(worker) for _ in range(tp)]

        def generate(self, prompts, params, use_tqdm):
            assert params.seed == 7 and params.max_tokens == 8 and not use_tqdm
            requests.append(prompts[0])
            return [SimpleNamespace(outputs=[SimpleNamespace(token_ids=[ord("x"), 0])])]

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Engine, SamplingParams=SimpleNamespace))
    encoder_module = SimpleNamespace(TrainedBankEncoder=lambda path, compile: None)
    monkeypatch.setitem(sys.modules, "inference.serving.bank_builder", encoder_module)
    monkeypatch.setattr(vllm_backend, "check_export", lambda path: None)
    monkeypatch.setattr(
        vllm_backend,
        "configure_retrieval",
        lambda *args, tensor_parallel_size: settings.append((*args, tensor_parallel_size)),
    )
    monkeypatch.setattr(LiveReader, "clear", lambda self: None)
    chat = ReLayHarness.from_pretrained(tmp_path, tensor_parallel_size=tp)
    assert chat.ask("hello", seed=7, max_new_tokens=8) == "x"
    chat.reset()
    chat.ask("hello", seed=7, max_new_tokens=8)
    assert requests[0]["prompt_token_ids"] == requests[1]["prompt_token_ids"]
    assert requests[0]["cache_salt"] != requests[1]["cache_salt"]


@pytest.mark.parametrize("tp", [1, 2, 4])
def test_worker_appends_all_chunks_and_releases_old_index(monkeypatch, tp):
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    banks = [{} for _ in range(tp)]
    blocks = [
        SimpleNamespace(cagra=None, k_dim=1, v_dim=1, bank_k=torch.empty(0), bank_v=torch.empty(0))
        for _ in range(tp)
    ]
    staged = []

    def run_worker(rank, fn, args):
        block = blocks[rank]
        registry = banks[rank]
        group = SimpleNamespace(rank_in_group=rank, world_size=tp) if tp > 1 else None
        monkeypatch.setitem(sys.modules, "inference.vllm.cagra", SimpleNamespace(_BANKS=registry))
        monkeypatch.setitem(sys.modules, "vllm.distributed", SimpleNamespace(get_tp_group=lambda: group))

        def build():
            assert not registry and block.bank_group is group
            block.cagra_handle = 0
            block.cagra = registry[0] = SimpleNamespace(
                backend="cagra", n=len(block.bank_k), softmax_temperature=0.75, group=group
            )

        block.build_cagra = build
        model = SimpleNamespace(retrieval_blocks=lambda: [block])
        return fn(SimpleNamespace(get_model=lambda: model), *args)

    def collective_rpc(fn, args):
        if tp > 1 and args[1] is not None:
            assert isinstance(args[1], str)
            staged.append(Path(args[1]))
        return [run_worker(rank, fn, args) for rank in range(tp)]

    engine = SimpleNamespace(has_unfinished_requests=lambda: False)
    reader = LiveReader.__new__(LiveReader)
    reader._rank_slots = [0] * tp
    reader.min_bank_slots = 256 * tp
    reader.llm = SimpleNamespace(llm_engine=engine, collective_rpc=collective_rpc)
    reader.tokenizer = Tokenizer()
    reader.encoder = SimpleNamespace(
        encode_docs=lambda ids, valid: (
            torch.tensor(ids[valid, None]),
            torch.tensor(-ids[valid, None]),
        )
    )
    reader.clear()
    assert all(not b.bank_v.any() for b in blocks)
    documents = ["abcdefg" * 175, "hi"]
    expected = [[] for _ in blocks]
    for doc in documents:
        ids = reader.tokenizer.encode(doc + "\0")
        for rank in range(tp):
            expected[rank].extend(ids[len(ids) * rank // tp : len(ids) * (rank + 1) // tp])
        total = sum(map(len, expected))
        assert reader.append([doc]) == total
        for rank, block in enumerate(blocks):
            assert block.retrieval == "cagra" and len(banks[rank]) == 1
            assert block.global_capacity == total
            assert block.bank_start == sum(map(len, expected[:rank]))
            assert block.bank_k[:, 0].tolist() == expected[rank]
            assert torch.equal(block.bank_k, -block.bank_v)
    assert len(staged) == (len(documents) if tp > 1 else 0)
    assert not any(path.exists() for path in staged)
    engine.has_unfinished_requests = lambda: True
    with pytest.raises(RuntimeError, match="during generation"):
        reader.clear()
    assert all(banks)
    engine.has_unfinished_requests = lambda: False
    reader.clear()
    assert not any(banks)
    assert all(not b.bank_v.any() and b.retrieval == "exact" for b in blocks)


def test_reject_missing_rank_and_device_payload():
    reader = LiveReader.__new__(LiveReader)
    reader._rank_slots = [0, 0]
    engine = SimpleNamespace(has_unfinished_requests=lambda: False)
    reader.llm = SimpleNamespace(llm_engine=engine, collective_rpc=lambda fn, args: [(0, 0)])
    with pytest.raises(RuntimeError, match="bank sizes"):
        reader.clear()
    reader.tokenizer = Tokenizer()
    device_tensor = SimpleNamespace(device=SimpleNamespace(type="cuda"))
    reader.encoder = SimpleNamespace(encode_docs=lambda ids, valid: (device_tensor, device_tensor))
    with pytest.raises(ValueError, match="host tensors"):
        reader.append(["text"])
