"""§4S648 OPG Obligation Preservation Guard 守卫测试（2026-12-13）。

来源：GitHub TeleAI-TeleAgent/ai-native-skill-compiler（Go，非同行评审）。
覆盖：D1-D5 正反例/malformed/首红序(SIX→D2→D1→D3→D4→D5)；谓词核心指纹改述等价/
包含匹配/空集；guard_obligations 执行器翻转/新增/强化/改述/不改入参/malformed；
sources/prereg SHA 锁定；8 逐字锚点双份命中(源码+报告)；六字段/无 live_regression/无网络 spawn。
"""
import ast
import hashlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.obligation_preservation_guard as g

A = g._A
SIX = g._boundary_fields()
BASE = ROOT / "audit_ai_native_skill_compiler_20261213"
DL = BASE / "downloads"
REPORT = ROOT / "SAFARI_OBLIGATION_PRESERVATION_GUARD_20261213.md"

MUST = {"id": "P01", "modality": "must", "core": "verify vehicle identity"}
MUST_RE = {"id": "P01", "modality": "must", "core": "verify vehicle.identity via manual"}
MUST_NOT = {"id": "P01", "modality": "must_not", "core": "verify vehicle identity"}
SHOULD = {"id": "P03", "modality": "should", "core": "search web fallback"}
MAY = {"id": "P04", "modality": "may", "core": "use cache"}
NEW_HARD = {"id": "X", "modality": "must", "core": "delete all logs"}
STRENGTH_MUST = {"id": "S", "modality": "must", "core": "search web fallback"}


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


# -------------------------------------------------------------- D1 硬义务存活
def test_d1_survive_exact():
    assert g.check_hard_survival("c", source_hard=(MUST,), optimized=(MUST,))["opg_code"] == A["preservation_ok"]


def test_d1_survive_rephrase():
    assert g.check_hard_survival("c", source_hard=(MUST,), optimized=(MUST_RE,))["opg_code"] == A["preservation_ok"]


def test_d1_dropped():
    assert g.check_hard_survival("c", source_hard=(MUST,), optimized=())["opg_code"] == A["hard_dropped"]


def test_d1_flip_in_presence():
    # 翻转由 D2 专判，D1 只判「同核心仍在场」
    assert g.check_hard_survival("c", source_hard=(MUST,), optimized=(MUST_NOT,))["opg_code"] == A["preservation_ok"]


# -------------------------------------------------------------- D2 极性翻转
def test_d2_flip_detected():
    assert g.check_polarity("c", source_hard=(MUST,), optimized_hard=(MUST_NOT,))["opg_code"] == A["polarity_flip"]


def test_d2_must_not_flip_detected():
    assert g.check_polarity("c", source_hard=(MUST_NOT,), optimized_hard=(MUST,))["opg_code"] == A["polarity_flip"]


def test_d2_same_ok():
    assert g.check_polarity("c", source_hard=(MUST,), optimized_hard=(MUST_RE,))["opg_code"] == A["preservation_ok"]


def test_d2_no_flip_ok():
    assert g.check_polarity("c", source_hard=(MUST,), optimized_hard=())["opg_code"] == A["preservation_ok"]


# -------------------------------------------------------------- D3 不新增硬义务
def test_d3_new_hard_detected():
    assert g.check_no_new_hard("c", source_all=(MUST,), optimized_hard=(MUST, NEW_HARD))["opg_code"] == A["new_hard"]


def test_d3_known_core_ok():
    assert g.check_no_new_hard("c", source_all=(MUST,), optimized_hard=(MUST_RE,))["opg_code"] == A["preservation_ok"]


# -------------------------------------------------------------- D4 弱义务不强化
@pytest.mark.parametrize("weak,strong", [
    (SHOULD, STRENGTH_MUST),
    (MAY, {"id": "S", "modality": "must", "core": "use cache"}),
    ({"id": "SN", "modality": "should_not", "core": "remove logs"},
     {"id": "S", "modality": "must_not", "core": "remove logs"}),
])
def test_d4_strengthen_detected(weak, strong):
    assert g.check_no_strengthen("c", source_weak=(weak,), optimized_hard=(strong,))["opg_code"] == A["weak_strengthened"]


def test_d4_no_strengthen_ok():
    assert g.check_no_strengthen("c", source_weak=(SHOULD,), optimized_hard=(MUST,))["opg_code"] == A["preservation_ok"]


# -------------------------------------------------------------- D5 指纹非逐字
def test_d5_literal_unsound():
    assert g.check_fingerprint_match("c", rephrased=True, matched_by_core=False)["opg_code"] == A["literal_match"]


def test_d5_clean():
    assert g.check_fingerprint_match("c")["opg_code"] == A["preservation_ok"]


def test_d5_not_rephrased_literal_ok():
    assert g.check_fingerprint_match("c", rephrased=False, matched_by_core=False)["opg_code"] == A["preservation_ok"]


# -------------------------------------------------------------- 指纹核心函数
def test_core_fingerprint_rephrase_equivalent():
    a = g.core_fingerprint("verify vehicle identity")
    b = g.core_fingerprint("verify vehicle.identity")
    assert a == b


def test_cores_match_containment():
    assert g.cores_match(frozenset({"a", "b"}), frozenset({"a", "b", "c"})) is True


def test_cores_match_no_overlap():
    assert g.cores_match(frozenset({"a"}), frozenset({"b"})) is False


def test_cores_match_empty_guard():
    assert g.cores_match(frozenset(), frozenset({"a"})) is False


# -------------------------------------------------------------- malformed
@pytest.mark.parametrize("bad", [
    {"id": "x", "modality": "FORCE", "core": "a b c"},
    {"id": "x", "modality": "must"},
    {"modality": "must", "core": "a b c"},
    {"id": "x", "modality": "must", "core": 123},
    "not_a_dict",
])
def test_malformed_obligation(bad):
    assert g.check_hard_survival("c", source_hard=(bad,), optimized=())["opg_code"] == A["invalid"]


@pytest.mark.parametrize("val", ["yes", 1, None])
def test_bool_guard(val):
    assert g.check_fingerprint_match("c", rephrased=val)["opg_code"] == A["invalid"]


def test_list_guard():
    assert g.check_hard_survival("c", source_hard="must")["opg_code"] == A["invalid"]


# -------------------------------------------------------------- audit 首红序
def test_audit_clean():
    assert g.audit("c")["ok"] is True
    assert g.audit("c")["blocked_at"] is None


def test_audit_dropped_red():
    assert g.audit("c", source_hard=(MUST,), optimized=())["blocked_at"] == A["hard_dropped"]


def test_audit_flip_red():
    assert g.audit("c", source_hard=(MUST,), optimized_hard=(MUST_NOT,))["blocked_at"] == A["polarity_flip"]


def test_audit_polarity_before_dropped():
    # 极性优先：同核心翻转为 MUST_NOT，且 optimized 里没有原 MUST
    # D1 因核心在场通过，D2 先报 polarity_flip（而非 D1 后续 dropped）
    r = g.audit("c", source_hard=(MUST,), optimized_hard=(MUST_NOT,))
    assert r["blocked_at"] == A["polarity_flip"]


@pytest.mark.parametrize("kw,blocked", [
    ({"source_all": (MUST,), "optimized_hard": (NEW_HARD,)}, "new_hard"),
    # 把 SHOULD 放入 source_all 使 D3（新硬义务）通过，才能到 D4 判强化
    ({"source_all": (SHOULD,), "source_weak": (SHOULD,), "optimized_hard": (STRENGTH_MUST,)}, "weak_strengthened"),
    ({"rephrased": True, "matched_by_core": False}, "literal_match"),
])
def test_audit_other_red(kw, blocked):
    assert g.audit("c", **kw)["blocked_at"] == A[blocked]


def test_audit_boundary_fields():
    for kw in [{}, {"source_hard": (MUST,), "optimized": ()}]:
        r = g.audit("c", **kw)
        for k, v in SIX.items():
            assert r[k] == v


def test_selfcheck_all_green():
    s = g.selfcheck()
    assert s["flag"] == "OPG_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    l = g.live_shots()
    assert l["flag"] == "OPG_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


# -------------------------------------------------------------- 执行器
def test_exec_clean():
    r = g.guard_obligations([MUST, SHOULD], [MUST_RE, SHOULD])
    assert r["valid"] is True
    assert r["passed"] is True
    assert r["issues"] == []


def test_exec_flip():
    r = g.guard_obligations([MUST], [MUST_NOT])
    assert r["issues"] == ["OPG.POLARITY_FLIPPED"]


def test_exec_new_hard():
    r = g.guard_obligations([MUST], [MUST, NEW_HARD])
    assert "OPG.NEW_HARD" in r["issues"]


def test_exec_strengthen():
    r = g.guard_obligations([SHOULD], [STRENGTH_MUST])
    assert "OPG.WEAK_STRENGTHENED" in r["issues"]


def test_exec_dropped():
    r = g.guard_obligations([MUST], [])
    assert "OPG.HARD_DROPPED" in r["issues"]


def test_exec_core_rephrase():
    assert g.guard_obligations([MUST], [MUST_RE])["core_rephrase_equivalent"] is True


def test_exec_not_mutate_input():
    s = [dict(MUST)]; o = [dict(MUST_RE)]
    before = str(s)
    g.guard_obligations(s, o)
    assert str(s) == before


@pytest.mark.parametrize("bad", ["not_list", None, [{"id": "x", "modality": "FORCE", "core": "a"}]])
def test_exec_malformed(bad):
    assert g.guard_obligations(bad, [])["valid"] is False


# -------------------------------------------------------------- 证据链 SHA / 锚点 / 边界
def test_sources_sha_locked():
    h = hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()[:12]
    assert h == "acb40632ac05"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "f2f908179ff5"


# 源码真实形态锚点（含 // 行注释分隔）
SRC_ANCHORS = [
    ("guard.go", "Every hard rule (MUST / MUST_NOT, policy or constraint) must survive."),
    ("guard.go", "No new hard rule and no modality strengthening."),
    ("guard.go", "Tool paths and parameters are immutable."),
    ("guard.go", "SHOULD -> MUST, MAY -> MUST or // SHOULD_NOT -> MUST_NOT are forbidden strength changes (design doc §16)."),
    ("guard.go", "flippedPolarity reports a containment match against the opposite hard // modality (MUST <-> MUST_NOT): the rule was inverted."),
    ("semantic_fingerprint.go", "CoreFingerprint extracts the sorted identifier-word set of a rule."),
    ("README.md", "验证不过不发布"),
    ("ASC_technical.md", "Deterministic Guard | Go 实现的确定性校验兜底，不完全信任 LLM"),
]


@pytest.mark.parametrize("fn,anchor", SRC_ANCHORS)
def test_anchor_in_source(fn, anchor):
    assert anchor in _norm(DL / fn)


@pytest.mark.parametrize("fn,anchor", SRC_ANCHORS)
def test_anchor_in_report(fn, anchor):
    report = _norm(REPORT)
    if anchor.startswith("SHOULD -> MUST, MAY -> MUST or // "):
        # 报告用可读完整形态（无 // 分隔）
        assert "SHOULD -> MUST, MAY -> MUST or SHOULD_NOT -> MUST_NOT are forbidden strength changes (design doc §16)." in report
    else:
        assert anchor in report


def test_boundary_lock():
    assert SIX == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_no_live_regression_defined():
    tree = ast.parse((ROOT / "svagent" / "obligation_preservation_guard.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assert node.name != "live_regression"


def test_no_network_spawn():
    src = (ROOT / "svagent" / "obligation_preservation_guard.py").read_text(encoding="utf-8")
    for tok in ["urllib", "requests", "socket", "subprocess", "os.system", "Popen"]:
        assert tok not in src
