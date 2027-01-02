"""Validate the vLLM plugin and serving paths without CUDA or model downloads."""

import json
import sys
from types import SimpleNamespace

import pytest

from inference.serving.validation import check_export, check_tensor, header


def test_reject_wrong_step_or_layer(tmp_path):
    (tmp_path / "model").mkdir()
    (tmp_path / "model/config.json").write_text("{}")
    (tmp_path / "encoder.safetensors").touch()
    metadata = dict(
        rl_step=299,
        retrieval_layers=[34],
        lora_all_linear=True,
        lora_merged=252,
        encoder_lora_merged=196,
        encoder_lora_rank=64,
        main_model_id="Qwen/Qwen3-4B",
        embed_model_id="Qwen/Qwen3-Embedding-0.6B",
    )
    (tmp_path / "meta.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="RL300"):
        check_export(tmp_path)
    metadata.update(rl_step=300, retrieval_layers=[18])
    (tmp_path / "meta.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="retrieval_layers"):
        check_export(tmp_path)


def test_detect_truncated_shard(tmp_path):
    path = tmp_path / "part.safetensors"
    data = json.dumps({"norm": {"shape": [2], "dtype": "BF16", "data_offsets": [0, 4]}}).encode()
    path.write_bytes(len(data).to_bytes(8, "little") + data + b"\x00" * 3)
    with pytest.raises(ValueError, match="offsets"):
        check_tensor(header(path), "norm", [2])
    with path.open("ab") as f:
        f.write(b"\x00")
    check_tensor(header(path), "norm", [2])
    with pytest.raises(ValueError, match="missing"):
        check_tensor(header(path), "missing", [2])


def test_real_serving_defaults_to_reference_and_checks_both_ranks(tmp_path, monkeypatch):
    import importlib.util
    import os
    from pathlib import Path

    from inference.serving import validation as artifacts

    # Exercise the application factory without importing torch, vLLM or any GPU runtime.
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "inference.vllm.profiling", SimpleNamespace(inspect_worker=None))
    module_path = Path(__file__).parents[2] / "inference/serving/runtime.py"
    spec = importlib.util.spec_from_file_location("relay_factory_test", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(artifacts, "check_export", lambda _: {"rl_sha256": "step300"})
    monkeypatch.setattr(artifacts, "reader_hashes", lambda _: {"q": "reader"})
    monkeypatch.setattr(artifacts, "digest", lambda _: "verified")
    source = dict(rl_sha256="step300", reader_sha256={"q": "reader"}, encoder_sha256="verified")
    manifest = dict(slots=129, source=source, data_kind="cohort", bank_sha256="verified")
    bank = tmp_path / "bank.pt"
    bank.with_suffix(".json").write_text(json.dumps(manifest))
    ranks = [
        dict(
            blocks=[
                dict(
                    trained=True,
                    layer=34,
                    backend="dense_exact",
                    reader_sha256={"q": "reader"},
                    slots=64 + i,
                    start=64 * i,
                    bank_key_dtype="torch.bfloat16",
                    bank_value_dtype="torch.bfloat16",
                )
            ]
        )
        for i in range(2)
    ]
    monkeypatch.setattr(module, "os", SimpleNamespace(environ=dict(os.environ)))

    class Stub(module.RelayVLLM):
        def __init__(self, model, **options):
            assert options["retrieval"] == "cagra" and options["tensor_parallel_size"] == 2
            assert options["tp2_decode_graph"] and module.os.environ["RELAY_BACKEND"] == "exact"
            self.llm = SimpleNamespace(collective_rpc=lambda _: ranks)

    assert Stub.from_rl300_tp2(tmp_path, bank).tp2_workers == ranks
    ranks[1]["blocks"][0]["trained"] = False
    with pytest.raises(RuntimeError, match="rank 1"):
        Stub.from_rl300_tp2(tmp_path, bank)
    manifest["data_kind"] = "synthetic"
    bank.with_suffix(".json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="corpus"):
        Stub.from_rl300_tp2(tmp_path, bank)


def test_vllm_plugin_is_lazy_and_idempotent(monkeypatch):
    from importlib.metadata import entry_points

    models = {}
    registry = SimpleNamespace(get_supported_archs=models.keys, register_model=models.__setitem__)
    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(ModelRegistry=registry))
    plugin, = entry_points(group="vllm.general_plugins", name="relay")
    register = plugin.load()
    register()
    register()
    from utils.artifacts.checkpoint_names import LEGACY_ARCHITECTURE

    assert models == {name: "inference.vllm.model:ReLayForCausalLM" for name in ("ReLayForCausalLM", LEGACY_ARCHITECTURE)}


@pytest.mark.parametrize("arm", ["exact-fused", "exact-direct", "exact-tiled-direct"])
def test_fused_tp_merge(monkeypatch, arm):
    torch = pytest.importorskip("torch")
    from inference.vllm import backends
    from inference.vllm.exact import fused_read

    def rescore(q, keys, ids, scale):
        return torch.bmm(keys[ids], q.unsqueeze(-1)).squeeze(-1).float() * scale

    def read(values, ids, probs, **kwargs):
        assert probs.stride(0) == 128
        return torch.einsum("qk,qkv->qv", probs, values[ids].float())

    def rerank64(dots, ids, scale):
        scores, order = (dots.float() * scale).topk(64)
        return scores, ids.gather(-1, order)

    fake = SimpleNamespace(
        rerank64=rerank64,
        weighted_sum64=read,
        ordered_sum64=read,
        exact_top64=lambda q, k: (q @ k.T).topk(64).indices.int(),
    )
    monkeypatch.setitem(sys.modules, "inference.vllm.kernels", fake)
    generator = torch.Generator().manual_seed(123)
    q, keys, values = [torch.randn((n, 32), dtype=torch.bfloat16, generator=generator) for n in (4, 256, 256)]
    monkeypatch.setenv("RELAY_BACKEND", arm)
    monkeypatch.setattr(backends, "_BANKS", {})
    banks = [backends.SearchBank(k) for k in keys.chunk(2)]
    scale = 1 / (32**0.5) / 0.5
    scores, ids = [], []
    for b in banks:
        b.softmax_temperature = 0.5
        idx = b.search(q)
        s, order = rescore(q, b.dataset, idx, scale).topk(64)
        scores.append(s)
        ids.append(idx.gather(1, order))
    global_scores = torch.cat(scores, dim=1)
    top, positions = global_scores.topk(64)
    selected = torch.cat([ids[0], ids[1] + 128], dim=1).gather(1, positions)
    expected = torch.einsum("qk,qkv->qv", top.softmax(-1), values[selected].float())

    class Group:
        world_size = 2

        def __init__(self, rank):
            self.rank_in_group = rank

        def all_gather(self, local, dim):
            assert dim == -1
            torch.testing.assert_close(local, scores[self.rank_in_group])
            return global_scores

        def all_reduce(self, result):
            return result

    parts = []
    for rank, b in enumerate(banks):
        b.group = Group(rank)
        parts.append(fused_read(q, b.dataset, values.chunk(2)[rank], 64, b))
    torch.testing.assert_close(parts[0] + parts[1], expected)


def test_exact_search_plugin_uses_shared_keys(monkeypatch):
    torch = pytest.importorskip("torch")
    from inference.vllm.backends import SearchBank
    from inference.vllm.cagra import _BANKS

    monkeypatch.setenv("RELAY_BACKEND", "exact")
    keys = torch.randn(128, 16, dtype=torch.bfloat16)
    bank = SearchBank(keys)
    try:
        assert bank.dataset is keys
        assert bank.backend == "dense_exact"
        assert _BANKS[bank.handle] is bank
        q = keys[:4]
        expected = (q @ keys.T).topk(64, dim=-1).indices
        torch.testing.assert_close(bank.search(q).long(), expected)
    finally:
        _BANKS.pop(bank.handle)
