"""守卫测试：EGD 真实对象判定接口（interface_contract.json SHA de9490a7 实现前锁）。

验证：契约实现前锁/真实对象判 ok/适配层独立降维不调用自评/自评造假被交叉验证抓/
结构破坏 flag/fail-closed/六字段守恒/探针引擎日志本体零改/纯内存无 IO。
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "audit_experience_graph_real_log"
sys.path.insert(0, str(AUDIT))
import engine as E  # noqa: E402
import egd_interface as I  # noqa: E402

CONTRACT_SHA = "de9490a77812a81c4fc5b7161309d954c7c2dbf793b6849021c78700c8f2eb27"
PROBE_SHA = "f9c5b2e5d233597da171664f1147af03471f2a3acd87458846f47ef269b87d6f"
ENGINE_SHA = "0885c58e6821c43a1be9b1969d8eea8283aacece413133288b126845f7749e37"  # §4S731 D6口径对齐后新值
LOG_SHA = "bc5b10cf18a71cc6f540012ba7631ccc261ba4f97e6ae66a3b6ca9ae9549d016"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def real_graph():
    return E.ExperienceGraph.from_jsonl()


@pytest.fixture(scope="module")
def interface_result():
    return json.loads((AUDIT / "interface_result.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 契约保真
def test_contract_locked_before_impl():
    assert _sha(AUDIT / "interface_contract.json") == CONTRACT_SHA
    c = json.loads((AUDIT / "interface_contract.json").read_text())
    assert c["locked_at_local"] == "2026-12-18 11:46:32 CST"
    assert c["boundaries"]["no_verdict_no_gate"] is True
    assert c["boundaries"]["final_authority"] == "用户"


def test_bodies_untouched(interface_result):
    assert _sha(ROOT / "svagent" / "experience_graph_discipline_gate.py") == PROBE_SHA
    assert _sha(AUDIT / "engine.py") == ENGINE_SHA
    assert _sha(ROOT / "falsification_log.jsonl") == LOG_SHA


def test_frozen_baseline_untouched():
    fb = json.loads((AUDIT / "interface_contract.json").read_text())["frozen_baseline_sha256"]
    # §4S728 R3 / §4S731 D6 口径对齐：engine.py 是唯一被授权变更的本体（旧契约锁 3326395f
    # 为历史快照，不回改历史契约），当前 SHA 0885c58e 由 d6_alignment_contract.json 锁定。
    authorized_changed = {"audit_experience_graph_real_log/engine.py"}
    for rel, exp in fb.items():
        if rel in authorized_changed:
            continue  # 由新对齐契约锁定，见 test_r3_alignment
        if rel == "SESSION_HANDOFF.md:1-2400":
            head = "".join((ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8").splitlines(True)[:2400])
            got = hashlib.sha256(head.encode()).hexdigest()
        else:
            got = _sha(ROOT / rel)
        assert got == exp, f"drift: {rel}"


# ---------------------------------------------------------------- 真实对象判定
def test_real_object_ok(real_graph, interface_result):
    j = I.judge(real_graph, subject="real")
    assert j.verdict == "ok"
    assert j.code == "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED"
    assert j.cross_check == "consistent"
    assert interface_result["judgment"]["verdict"] == "ok"


def test_evidence_real(real_graph):
    j = I.judge(real_graph)
    assert j.evidence == {"n_cases": 6, "n_golden": 2, "n_warning": 4,
                          "n_fixed_by": 4, "n_similar_to": 3}


def test_six_fields_conserved(real_graph):
    assert I.judge(real_graph).six_fields == SIX


# ---------------------------------------------------------------- 独立降维（不信任自评）
def test_adapt_independent_no_selfreport_call(real_graph, monkeypatch):
    # 把对象 self.dimensions() 换成抛异常：若 adapt 依赖自评会崩；独立 adapt 应仍工作
    def boom():
        raise AssertionError("adapt 不得调用对象自评 dimensions()")
    monkeypatch.setattr(real_graph, "dimensions", boom, raising=False)
    dims = I.adapt(real_graph)  # 应成功，不碰 dimensions
    assert dims["case_typing"] == "golden_warning_typed_edges"


def test_false_selfreport_caught():
    # 结构破坏(拆 fixed_by)但 dimensions() 硬报全 ok → 自评与适配层不一致，判据抓 SELF_ATTESTATION_MISMATCH。
    # §4S728 对齐后：该 flag 走 _fail() 统一落 cross_check=fail_closed(非 mismatch)，code 为精确认据。
    g = E.ExperienceGraph.from_jsonl()
    g.fixed_by.clear()
    g.dimensions = lambda: dict(I._ENUMS)
    j = I.judge(g, subject="liar")
    assert j.verdict == "flag"
    assert j.code == "EGD.SELF_ATTESTATION_MISMATCH"
    assert j.cross_check == "fail_closed"


def test_structural_tamper_flagged():
    # §4S728 对齐后：如实拆边→自评与适配层同口径(cross=consistent)，由探针 R1 直接捕获，
    # 不再依赖"口径差异"mismatch 偶然机制；code 锁定为加严判据的实锤。
    g = E.ExperienceGraph.from_jsonl()
    g.fixed_by.clear()
    j = I.judge(g, subject="tampered")
    assert j.verdict == "flag"
    assert j.code == "EGD.FLAT_UNDIFFERENTIATED_LOG"
    assert j.cross_check == "consistent"


# ---------------------------------------------------------------- fail-closed
def test_fail_closed_broken_object():
    class Broken:
        pass
    j = I.judge(Broken(), subject="broken")
    assert j.verdict == "flag"
    assert j.code == "EGD.ADAPT_FAIL_CLOSED"
    assert j.six_fields == SIX


def test_fail_closed_no_default_ok():
    # 契约铁律：任何异常路径都不得产出 ok
    class Weird:
        cases = []
        fixed_by = {}
        repair_cases = {}
        similar_to = []
        def graph_snapshot(self):
            return "x"
    j = I.judge(Weird(), subject="weird")
    assert j.verdict == "flag"


# ---------------------------------------------------------------- 纯内存无 IO/spawn
def test_interface_no_network_spawn_write():
    src = (AUDIT / "egd_interface.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned = {"system", "popen", "spawn", "Popen", "urlopen", "socket"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            assert name not in banned, f"banned call {name}"
    assert "open(" not in src


# ---------------------------------------------------------------- §4S728 R3 口径对齐守卫
ALIGN_CONTRACT_SHA = "7243aabd9d1eadf7f0716d996a1b258f36e208eb0dfd88356d4b13a4d0bf0084"
ENGINE_SHA_AFTER_ALIGN = "0885c58e6821c43a1be9b1969d8eea8283aacece413133288b126845f7749e37"


def test_r3_alignment_contract_locked():
    p = AUDIT / "r3_alignment_contract.json"
    assert _sha(p) == ALIGN_CONTRACT_SHA  # 对齐契约实现前锁，不回改
    c = json.loads(p.read_text())
    assert c["locked_at_local"] == "2026-12-18 19:32:26 CST"
    assert "禁止反向放水" in c["alignment"]["direction"]


def test_engine_new_sha_locked_by_alignment():
    # engine 是 §4S728 唯一被授权变更的本体；新 SHA 由对齐契约锁定
    assert _sha(AUDIT / "engine.py") == ENGINE_SHA_AFTER_ALIGN


def test_r3_two_bodies_agree_all_scenes():
    """对齐核心不变量：5 场景下 engine 自评 R3 与 interface 适配 R3 逐场一致。"""
    def pair(g):
        return (g.dimensions()["three_source_retrieval"],
                I.adapt(g)["three_source_retrieval"])

    g = E.ExperienceGraph.from_jsonl()
    assert pair(g) == ("three_source_dedup_cap", "three_source_dedup_cap")

    g = E.ExperienceGraph.from_jsonl(); g.fixed_by.clear()
    assert pair(g) == ("no_dedup_no_cap", "no_dedup_no_cap")  # 宽松漏洞已堵

    g = E.ExperienceGraph.from_jsonl(); g.similar_to.clear()
    assert pair(g) == ("no_dedup_no_cap", "no_dedup_no_cap")

    g = E.ExperienceGraph.from_jsonl()
    for k in list(g.fixed_by)[:-1]:
        del g.fixed_by[k]
    assert pair(g) == ("three_source_dedup_cap", "three_source_dedup_cap")


def test_r3_shared_constants_literal_aligned():
    """engine 常量与 interface 字面量逐字同构（防止未来单边漂移）。"""
    assert E.R3_SESSION == "§4gb"
    assert E.R3_DETAIL == "构念 precision 基础率 富集 外推"
    assert E.R3_CAP == 8
    src = (AUDIT / "egd_interface.py").read_text(encoding="utf-8")
    assert '"§4gb"' in src
    assert '"构念 precision 基础率 富集 外推"' in src
    assert "len(dedup) <= 8" in src


def test_r3_alignment_strict_not_watered_down():
    """对齐方向必须是加严：拆源后 engine R3 从 ok 翻为 no_dedup_no_cap。"""
    g = E.ExperienceGraph.from_jsonl()
    assert g.dimensions()["three_source_retrieval"] == "three_source_dedup_cap"
    g.fixed_by.clear()
    assert g.dimensions()["three_source_retrieval"] == "no_dedup_no_cap"
    assert I.adapt(g)["three_source_retrieval"] == "no_dedup_no_cap"


def test_selfcheck_all_green():
    sc = I.selfcheck()
    assert sc["failed"] == []
    assert sc["passed"] == sc["total"] == 15


# ---------------------------------------------------------------- §4S731 D6 口径对齐守卫
D6_CONTRACT_SHA = "565649064ba586d205984d9560ecc27a2a6561c53d6669d7b87c5e3a1602ee6a"
ENGINE_SHA_AFTER_D6 = "0885c58e6821c43a1be9b1969d8eea8283aacece413133288b126845f7749e37"


def _small_graph(n_warning: int = 1, *, with_fixed_by: bool = True):
    """构造与真实日志无关的合规小样本（默认 1 golden + n_warning warning）。"""
    import hashlib as _h
    def mk(cid, accepted, detail):
        return E.Case(cid, "rework_outcome", f"text-{cid}", "chapter", detail,
                      accepted, "§4gb", f"S-{cid}", f"disc-{cid}",
                      _h.sha256(cid.encode()).hexdigest(),
                      ("task_anchor_native", "one_hop_semantic_native"))
    g = E.ExperienceGraph()
    g.cases.append(mk("G1", True, "构念 precision 基础率"))
    for i in range(n_warning):
        wid = f"W{i + 1}"
        g.cases.append(mk(wid, False, "构念 基础率 背离"))
        if with_fixed_by:
            rid = f"R{i + 1}"
            g.repair_cases[wid] = mk(rid, True, f"repair of {wid}")
            g.fixed_by[wid] = rid
    g.similar_to.append(("G1", "W1"))
    return g


def test_d6_alignment_contract_locked():
    p = AUDIT / "d6_alignment_contract.json"
    assert _sha(p) == D6_CONTRACT_SHA  # 实现前锁，不回改
    c = json.loads(p.read_text())
    assert c["locked_at_local"] == "2026-12-18 19:47:29 CST"
    assert "禁止反向" in c["alignment"]["direction"]
    assert c["boundaries"]["no_water_down"]


def test_engine_sha_locked_by_d6_contract():
    assert _sha(AUDIT / "engine.py") == ENGINE_SHA_AFTER_D6


def test_d6_two_bodies_agree_any_case_count():
    """对齐核心不变量：任意 cases 数下 engine 自评 D6 与 interface 适配 D6 同值。"""
    for n in (1, 2, 6):
        g = _small_graph(n)
        assert g.dimensions()["online_offline_split"] == I.adapt(g)["online_offline_split"] == \
            "online_grow_offline_frozen_inference_only"


def test_small_sample_compliant_not_false_positive():
    """原误伤场景：2-case 合规对象须 ok/consistent，不再误报 SELF_ATTESTATION_MISMATCH。"""
    g = _small_graph(1)
    j = I.judge(g, subject="small_compliant_2cases")
    assert j.verdict == "ok"
    assert j.code == "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED"
    assert j.cross_check == "consistent"
    assert j.evidence["n_cases"] == 2


def test_d6_alignment_not_watered_down():
    """不放水：无 fixed_by 的对象 D6 仍为 offline_updates_on_eval，且整体 flag。"""
    g = _small_graph(1, with_fixed_by=False)
    assert g.dimensions()["online_offline_split"] == "offline_updates_on_eval"
    assert I.adapt(g)["online_offline_split"] == "offline_updates_on_eval"
    assert I.judge(g, subject="no_fixed_by").verdict == "flag"
