# -*- coding: utf-8 -*-
"""NAB-1 候选探针守卫测试（§4S803，不进 verdict、不注册 _LAZY）。"""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "svagent"))
import neuron_attention_privileged_basis_gate as N  # noqa: E402

AUD = ROOT / "audit_neuron_based_attention_20261225"


def test_01_anchors_source_sha_and_prereg():
    doc = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    assert doc["count"] == len(doc["anchors"]) == 56 and doc["all_passed"] is True
    assert doc["source_sha256"] == hashlib.sha256((AUD / "article.html").read_bytes()).hexdigest()
    for a in doc["anchors"]:
        target = ROOT / a["file"]
        assert target.exists() and target.read_text(encoding="utf-8").count(a["text"]) == 1, a["id"]
        assert a["sha256"] == hashlib.sha256(a["text"].encode("utf-8")).hexdigest()
    for name in ("prereg.json", "anchors.json", "baseline.json"):
        sid = AUD / (name + ".sha256")
        assert sid.read_text().split()[0] == hashlib.sha256((AUD / name).read_bytes()).hexdigest()
    p = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert p["probe_file_exists_at_lock"] is False
    assert p["anchors_sha8"] == hashlib.sha256((AUD / "anchors.json").read_bytes()).hexdigest()[:8]
    assert p["dedup_verdict"] == "genuine_gap_structural_discipline"


def test_02_ast_no_network_io_spawn_and_controlled_output():
    src = (ROOT / "svagent/neuron_attention_privileged_basis_gate.py").read_text(encoding="utf-8")
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "subprocess",
                "os.system", "Popen", "open(", "getenv", "environ", "pathlib"):
        assert bad not in src, bad
    tree = ast.parse(src)
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom))
                   and any(alias.name in ("socket", "urllib", "requests", "subprocess", "pathlib")
                           for alias in n.names)
                   for n in ast.walk(tree))
    assert N._OK == "NAB.PRIVILEGED_BASIS_STRUCTURE_ONLY"
    assert N._INVALID == "NAB.INVALID_INPUT"
    assert N._SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert len(N._TOP_KEYS) == 9
    assert "neuron_attention_privileged_basis_gate" not in __import__("svagent")._LAZY


def test_03_selfcheck_and_no_external_number_absorption():
    s = N.live_checks()
    assert s["all_passed"] is True and s["n"] >= 50
    assert not [k for k, v in s["checks"].items() if not v]
    src = (ROOT / "svagent/neuron_attention_privileged_basis_gate.py").read_text(encoding="utf-8")
    for ext in ("0.07", "0.0062", "86.2%", "0.0485", "2.11", "93.8%", "0.200"):
        assert ext not in src, ext
    # 与既有候选探针正交（顶层键集合、OK flag 互不重叠）
    import openai_plugins_governance_gate as O
    import vharness_async_safety_gate as V
    import vharness_async_safety_deepdig as D
    assert N._OK not in (O._OK, V._OK, D._OK)
    assert N._TOP_KEYS != O._TOP_KEYS


def test_04_negative_self_bite_all_dimensions():
    good = N.live_checks()["good_record"]
    base = {"claim": "negative self-bite audit", **good}
    assert N.check_neuron_attention_privileged_basis(base).code == N._OK
    bad_cases = (
        ("identity_baseline", "exact_identity_initialization", "NAB.ID.NO_EXACT_IDENTITY"),
        ("privileged_basis", "units_on_execution_path", "NAB.BASIS.PROXY_ONLY"),
        ("rate_cap", "explicit_per_unit_rate_cap", "NAB.CAP.NO_RATE_CAP"),
        ("rate_cap", "dense_unit_monopoly_absent", "NAB.CAP.DENSE_MONOPOLY"),
        ("credit_accounting", "net_score_not_sole_metric", "NAB.CREDIT.NET_ONLY"),
        ("band_ablation", "drop_only_band_ablation", "NAB.BAND.ONE_SIDED"),
        ("reader_calibration", "chance_baseline_reported", "NAB.READER.NO_CHANCE_BASELINE"),
        ("failure_attribution", "no_architecture_essentialism", "NAB.FAIL.ARCHITECTURE_ESSENTIALISM"),
        ("evidence_scope", "external_numbers_not_gate_thresholds", "NAB.EB.EXTERNAL_NUMBER_LEAK"),
    )
    for group, key, expected in bad_cases:
        rec = {**base, group: {**good[group], key: False}}
        assert N.check_neuron_attention_privileged_basis(rec).code == expected, key
    assert N.check_neuron_attention_privileged_basis({**base, "run_id": "r1"}).code == N._INVALID
    assert N.check_neuron_attention_privileged_basis(
        {**base, "rate_cap": {**good["rate_cap"], "explicit_per_unit_rate_cap": 1}}
    ).code == N._INVALID
    # 短路首红：多维度同时违规只报最前一红，不加权妥协
    multi = {**base,
             "identity_baseline": {**good["identity_baseline"], "exact_identity_initialization": False},
             "rate_cap": {**good["rate_cap"], "explicit_per_unit_rate_cap": False},
             "evidence_scope": {**good["evidence_scope"], "no_verdict_flip": False}}
    assert N.check_neuron_attention_privileged_basis(multi).code == "NAB.ID.NO_EXACT_IDENTITY"
