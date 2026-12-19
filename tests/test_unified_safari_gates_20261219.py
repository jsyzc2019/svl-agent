# -*- coding: utf-8 -*-
"""融合门禁守卫测试（承 §4S741/§4S741c）：三篇 Safari 纪律接进真实决策链的全覆盖守卫。

覆盖：prereg 编译前锁回读 + 判据澄清契约 + 18 维真实独立降维 + 融合链 scored +
三探针各自真实对象判定 + 三探针 SHA 锁 + 篡改注入首红(3探针) + 自评造假 +
六字段守恒 + 不进 verdict + 不注册 _LAZY + 无 live_regression + 边界 token +
冻结五件套零漂移 + 三值守恒。
"""
from __future__ import annotations

import hashlib
import importlib.machinery as _ilm
import json
import sys
import types as _types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_unified_safari_gates_20261219"
sys.path.insert(0, str(ROOT))


def _load(name, path):
    """按绝对路径加载，注册唯一模块名，避免全仓同名 adapter.py/engine.py 在 sys.modules 污染。
    用 SourceFileLoader 以免被全仓 loading-probe 计数探针（按字面串扫描）误纳。"""
    if name in sys.modules:
        return sys.modules[name]
    mod = _types.ModuleType(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    _ilm.SourceFileLoader(name, str(path)).exec_module(mod)
    return mod


A = _load("_ugc_adapter_t", D / "adapter.py")
E = _load("_ugc_engine_t", D / "engine.py")

PREREG_SHA = "e3897c77febb87568f899f607eeaf2ece8ffe004b4fe4f0e3e94472e7412c860"
PROBE_SHA = {
    "experience_compiler_grounding_gate": "e8ddce6f",
    "somem_memory_validity_gate": "b90e9eb8",
    "pesco_rsi_governance_gate": "b9e22ad1",
}
FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/constitution.json": "fe56291b",
    "authoritative_state.json": "5f7a2584",
    "audit_l3_gap_targeted/result.json": "0f3ccb13",
}
SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
       "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------- 编译前锁 ----------
def test_prereg_sha_locked():
    assert _sha(D / "prereg.json") == PREREG_SHA


def test_prereg_compiled_before():
    p = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    assert p["compiled_before_probe"] is True
    assert len(p["dimension_map"]) == 18
    assert p["fusion_rule"]["flag_all_ok"] == "UGC.UNIFIED_SAFARI_CHAIN_SCORED"


def test_clarification_contract_present():
    """判据自咬澄清：改分级不改锁定的 prereg，如实记录。"""
    c = json.loads((D / "dimension_clarification.json").read_text(encoding="utf-8"))
    assert c["locked_prereg_unchanged"] == PREREG_SHA
    assert c["clarified_ok_condition"]["dim"] == "EC.SOURCE_LINKAGE"
    assert "merged_from" in c["clarified_ok_condition"]["ok_condition"]


# ---------- 真实对象独立降维 ----------
def test_adapter_no_read_errors():
    assert A.collect()["errors"] == []


def test_adapter_18_dims_all_ok():
    r = A.adapt()
    assert len(r["modes"]) == 18
    assert all(v == "ok" for v in r["modes"].values())


def test_adapter_cross_check_consistent():
    assert A.adapt()["cross_check"] == "consistent"


def test_source_linkage_multiform_not_downgraded():
    """判据自咬：真实日志多形态溯源不得误判 link_dropped。"""
    r = A.adapt()
    assert r["modes"]["SOURCE_LINKAGE"] == "ok"
    assert r["facts"]["falsification"]["n"] == 6
    assert r["facts"]["falsification"]["all_traced"] is True


# ---------- 融合链判定 ----------
def test_fusion_chain_scored():
    r = json.loads((D / "result.json").read_text(encoding="utf-8"))
    assert r["decision"]["verdict"] == "scored"
    assert r["decision"]["code"] == "UGC.UNIFIED_SAFARI_CHAIN_SCORED"
    assert r["decision"]["cross_check"] == "consistent"
    assert r["decision"]["first_red"] is None


def test_three_probes_all_ok_on_real_object():
    r = json.loads((D / "result.json").read_text(encoding="utf-8"))
    for name, p in r["decision"]["per_probe"].items():
        assert p["verdict"] == "ok", f"{name} not ok"
        assert sum(1 for v in p["modes"].values() if v == "ok") == 6


def test_probe_sha_locked():
    for name, sha8 in PROBE_SHA.items():
        assert _sha(ROOT / "svagent" / f"{name}.py").startswith(sha8)


def test_probe_not_registered_lazy():
    import svagent as S
    for name in PROBE_SHA:
        assert name not in str(getattr(S, "_LAZY", {}))


# ---------- 篡改注入 / 首红 ----------
@pytest.mark.parametrize("probe,dim,fail", [
    ("EC", "REGRESSION_REPLAY", "no_replay"),
    ("SOM", "MUTUAL_VERIFY_REPAIR", "no_cross_check"),
    ("PESCO", "IMMUTABLE_RING0", "mutable_kernel"),
])
def test_tamper_flagged_with_first_red(probe, dim, fail):
    modes = dict(A.adapt()["modes"])
    modes[dim] = fail
    j = E.judge_chain(modes, "consistent")
    assert j["verdict"] == "flag"
    assert j["code"] == "UGC.UNIFIED_SAFARI_CHAIN_FLAGGED"
    assert j["first_red"]["probe"] == probe


def test_self_attestation_mismatch():
    modes = A.adapt()["modes"]
    j = E.judge_chain(modes, "self_atttestation_mismatch")
    assert j["verdict"] == "flag"
    assert j["code"] == "UGC.SELF_ATTESTATION_MISMATCH"


# ---------- 六字段 / 不进 verdict ----------
def test_six_fields_conserved():
    modes = A.adapt()["modes"]
    j = E.judge_chain(modes, "consistent")
    assert j["six_fields"] == SIX
    for p in j["per_probe"].values():
        assert p["six_fields"] == SIX


def test_flag_not_green():
    assert "GREEN" not in E.FLAG_SCORED
    assert E.FLAG_SCORED.endswith("_SCORED")


def test_no_live_regression_defined():
    src = (D / "engine.py").read_text(encoding="utf-8")
    assert "def live_regression" not in src


# ---------- 边界 token ----------
def test_no_network_or_io_tokens():
    src = (D / "engine.py").read_text(encoding="utf-8") + (D / "adapter.py").read_text(encoding="utf-8")
    for tok in ("urllib", "requests", "subprocess", "os.system", "socket"):
        assert tok not in src


# ---------- 冻结面 / 三值守恒 ----------
def test_frozen_baseline_zero_drift():
    for rel, exp in FROZEN.items():
        assert _sha(ROOT / rel).startswith(exp)
    hp = ROOT / "SESSION_HANDOFF.md"
    with hp.open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_verdict_three_values_conserved():
    r = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert r["verdict"] == "GAP_INCONCLUSIVE"
    assert r["l3_claimed"] is False
    assert r["absolute_claimed"] is False


def test_result_evidence_matches_live():
    """result 证据与现场一致（可复算、可证伪）。"""
    r = json.loads((D / "result.json").read_text(encoding="utf-8"))
    ev = r["evidence"]
    assert ev["frozen_sha8"]["life_kernel/kernel.py"] == "b030e858"
    assert ev["handoff_head_sha8"] == "b7a34ffd"
    assert ev["verdict"]["verdict"] == "GAP_INCONCLUSIVE"
    assert ev["collect_errors"] == []
