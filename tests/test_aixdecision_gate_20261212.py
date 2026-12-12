"""aiXdecision 决策接口与 harness 证据链候选探针守卫测试（aixcoder-plugin/aiXdecision-4b 借鉴）。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、audit 短路取首红与优先级、
selfcheck/live 全绿、一手取证 SHA（README/TECHNICAL_SUMMARY/源码/harness binary_exact）
+ 逐字锚点、prereg SHA 先锁、核心术语真空度、§9h 非同构/部分覆盖 BIA 比对、
剔除维度记录、冻结面/_LAZY/账本守恒、只读无网络、探针未注册 _LAZY 与运行时零接入。
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from svagent import aixdecision_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_aixdecision_4b_20261212"


# ── G1 决策答案形态诚实 ──────────────────────────────────────────────
def test_g1_positive():
    assert g.check_g1(g._pos_g1())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"prob_state": "nonfinite"}, g.ADX.G1_NONFINITE),
    ({"prob_state": "unnormalized"}, g.ADX.G1_UNNORMALIZED),
    ({"prob_state": "length_mismatch"}, g.ADX.G1_LENGTH),
    ({"choice_origin": "outside_candidates"}, g.ADX.G1_CHOICE_OUTSIDE),
    ({"confidence_source": "fabricated"}, g.ADX.G1_CONFIDENCE_FABRICATED),
    ({"answer_type": "mismatch"}, g.ADX.G1_MISMATCH),
    ({"score_range": "out_of_range"}, g.ADX.G1_SCORE_OUT_OF_RANGE),
])
def test_g1_negatives(changes, code):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == code


@pytest.mark.parametrize("changes", [
    {"answer_type": "choice"},
    {"answer_type": "score"},
])
def test_g1_other_legal_types(changes):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == "OK"


def test_g1_oos_and_bad_input():
    assert g.check_g1({**g._pos_g1(), "answer_type": "bogus"})["code"] == g._INV
    assert g.check_g1(None)["code"] == g._INV
    assert g.check_g1([])["code"] == g._INV


# ── G2 当前修订版绑定与凭证一次性消费 ────────────────────────────────
def test_g2_positive():
    assert g.check_g2(g._pos_g2())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"gate_policy": "fail_open"}, g.ADX.G2_FAIL_OPEN),
    ({"ref_consumption": "consumed_replay"}, g.ADX.G2_REF_REPLAY),
    ({"worktree_state": "changed_during_decision"}, g.ADX.G2_STALE_WORKTREE),
    ({"revision_binding": "stale_revision"}, g.ADX.G2_STALE_REVISION),
    ({"revision_binding": "duplicate_check"}, g.ADX.G2_DUPLICATE_CHECK),
    ({"revision_binding": "failed_check"}, g.ADX.G2_FAILED_CHECK),
    ({"revision_binding": "missing_check"}, g.ADX.G2_MISSING_CHECK),
    ({"ref_consumption": "missing_ref"}, g.ADX.G2_MISSING_REF),
])
def test_g2_negatives(changes, code):
    assert g.check_g2({**g._pos_g2(), **changes})["code"] == code


def test_g2_oos_and_bad_input():
    assert g.check_g2({**g._pos_g2(), "gate_policy": "bogus"})["code"] == g._INV
    assert g.check_g2(None)["code"] == g._INV
    assert g.check_g2(0)["code"] == g._INV


# ── G3 分组决赛读出完整性 ────────────────────────────────────────────
def test_g3_positive():
    assert g.check_g3(g._pos_g3())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"readout_score": "nonfinite"}, g.ADX.G3_READOUT_NONFINITE),
    ({"readout_score": "incomplete"}, g.ADX.G3_READOUT_INCOMPLETE),
    ({"finalist_outside": True}, g.ADX.G3_FINALIST_OUTSIDE),
    ({"readout_mode": "single_pass"}, g.ADX.G3_SINGLE_PASS_OVER_WIDTH),
    ({"merge_state": "unnormalized"}, g.ADX.G3_MERGE_UNNORMALIZED),
])
def test_g3_negatives(changes, code):
    assert g.check_g3({**g._pos_g3(), **changes})["code"] == code


def test_g3_single_pass_within_width_ok():
    assert g.check_g3({**g._pos_g3(), "readout_mode": "single_pass", "over_width": False})["code"] == "OK"


def test_g3_oos_and_bad_input():
    assert g.check_g3({**g._pos_g3(), "merge_state": "bogus"})["code"] == g._INV
    assert g.check_g3(None)["code"] == g._INV
    assert g.check_g3({**g._pos_g3(), "over_width": 1})["code"] == g._INV
    assert g.check_g3({**g._pos_g3(), "finalist_outside": "yes"})["code"] == g._INV


# ── 优先级：主动造假优先于形态缺失 ──────────────────────────────────
def test_priority_g1_prob_over_choice():
    assert g.check_g1({**g._pos_g1(), "prob_state": "nonfinite",
                       "choice_origin": "outside_candidates"})["code"] == g.ADX.G1_NONFINITE


def test_priority_g2_failopen_over_stale():
    assert g.check_g2({**g._pos_g2(), "gate_policy": "fail_open",
                       "revision_binding": "stale_revision"})["code"] == g.ADX.G2_FAIL_OPEN


def test_priority_g3_nonfinite_over_merge():
    assert g.check_g3({**g._pos_g3(), "readout_score": "nonfinite",
                       "merge_state": "unnormalized"})["code"] == g.ADX.G3_READOUT_NONFINITE


# ── audit 六字段守卫 + 短路取首红 ──────────────────────────────────
def test_audit_ok():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["flag"] == g.ADX.FLAG and r["first_red"] is None
    assert r["verdict"] == "GAP_INCONCLUSIVE"


@pytest.mark.parametrize("gi,code", [
    (1, g.ADX.G1_NONFINITE),
    (2, g.ADX.G2_REF_REPLAY),
    (3, g.ADX.G3_MERGE_UNNORMALIZED),
])
def test_audit_short_circuit(gi, code):
    a, b, c = g._pos_g1(), g._pos_g2(), g._pos_g3()
    if gi == 1:
        a = {**a, "prob_state": "nonfinite"}
    elif gi == 2:
        b = {**b, "ref_consumption": "consumed_replay"}
    else:
        c = {**c, "merge_state": "unnormalized"}
    assert g.audit(g.SIX_FIELDS, a, b, c)["first_red"] == code


@pytest.mark.parametrize("six", [
    {},
    {**g.SIX_FIELDS, "extra": True},
    {**g.SIX_FIELDS, "consumed": 0},
    {k: v for k, v in g.SIX_FIELDS.items() if k != "enters_verdict"},
    None,
])
def test_audit_six_invalid(six):
    assert g.audit(six, g._pos_g1(), g._pos_g2(), g._pos_g3())["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_exact():
    assert g.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert g._six_ok(g.SIX_FIELDS) is True
    assert all(isinstance(v, bool) for v in g.SIX_FIELDS.values())


# ── selfcheck / live ────────────────────────────────────────────────
def test_selfcheck_green():
    r = g.selfcheck()
    assert r["flag"] == "ADX_SELFCHECK_GREEN" and r["clean"] is True and r["shots"] >= 40
    assert all(r["detail"].values())


def test_live_green():
    r = g.live()
    assert r["flag"] == "ADX_LIVE_GREEN" and r["clean"] is True and r["shots"] == 3


# ── 一手取证 SHA（binary_exact）────────────────────────────────────
def _sha(rel):
    return hashlib.sha256((BASE / rel).read_bytes()).hexdigest()


def test_binary_exact_source_sha():
    expected = {
        "downloads/S_readme.md": "e4c3420095db935c",
        "downloads/S_tech.md": "24f1dc52863f1f36",
        "downloads/src/decision.py": "77e06af976a6daec",
        "downloads/src/kernel_policy.py": "7622fcaa2fa96222",
        "downloads/src/schema.py": "93145de2cdb6b93c",
        "downloads/skills/completion_gate.mjs": "ff800c8a53eb8f31",
        "downloads/skills/receipts.mjs": "6d706fa2aab9f66d",
        "downloads/skills/hook.mjs": "02c74409442a4057",
    }
    for rel, prefix in expected.items():
        assert _sha(rel).startswith(prefix), rel


def test_binary_exact_verbatim_anchors():
    rm = (BASE / "downloads/S_readme.md").read_text(encoding="utf-8")
    assert "It returns answers and probabilities." in rm
    assert "Between 1 and 400 questions" in rm
    dec = (BASE / "downloads/src/decision.py").read_text(encoding="utf-8")
    assert "Apply the criterion to the evidence. Choose exactly one listed option. Answer with its letter only." in dec
    assert "dist = _combine(first, final, self.profile.residual)" in dec
    gate = (BASE / "downloads/skills/completion_gate.mjs").read_text(encoding="utf-8")
    assert "Compare the required behavior with the observation, even when the commands pass." in gate
    hook = (BASE / "downloads/skills/hook.mjs").read_text(encoding="utf-8")
    assert "Verification must report the actual Git HEAD" in hook
    rc = (BASE / "downloads/skills/receipts.mjs").read_text(encoding="utf-8")
    assert "await link(tmp, path);" in rc and "used-handoffs" in rc


# ── prereg 先锁 ──────────────────────────────────────────────────────
def test_prereg_locked_before_code():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == _sha("sources.json")
    assert set(pre["dimensions"]) == {"G1", "G2", "G3"}
    assert len(pre["controlled_enums"]) == 14


# ── 真空度 + §9h BIA ─────────────────────────────────────────────────
def test_vacuum_terms_zero_in_existing_corpus():
    # 排除本轮新增探针，核心术语应在既有语料真空
    terms = ["aixdecision", "luna decision", "group screening", "grouped_topk_final",
             "verification_ref", "used-handoffs", "stale_worktree", "current_revision"]
    for term in terms:
        hits = []
        for p in (ROOT / "svagent").glob("*.py"):
            if "aixdecision_gate" in p.name:
                continue
            if term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower():
                hits.append(p.name)
        assert not hits, (term, hits)


def test_bia_non_isomorphic_declared():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    bia = pre["bia"]
    assert len(bia["non_isomorphic"]) >= 4
    assert all(any(k in x for k in ("atomic_io", "no_replay_recovery", "handoff", "evidence_chain"))
               for x in bia["non_isomorphic"])
    assert "residual" in bia["note"]  # 残差语义非同构声明


def test_excluded_model_metrics_not_reproduced():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert any("不复现模型指标" in b for b in pre["boundaries"])


# ── 冻结面 / _LAZY / 账本 / 只读无网络 / 零运行时接入 ───────────────
def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_probe_not_registered_in_lazy():
    import svagent as S
    assert not any("aixdecision" in str(v).lower() for v in S._LAZY.values())


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_probe_readonly_no_network():
    tree = ast.parse((ROOT / "svagent/aixdecision_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "requests", "socket", "subprocess", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


def test_probe_has_no_live_regression():
    tree = ast.parse((ROOT / "svagent/aixdecision_gate.py").read_text(encoding="utf-8"))
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in names
