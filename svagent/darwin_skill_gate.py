""" DAR — Darwin-skill 3.0 自主 skill 进化机制只读体检探针（alchaincyf/darwin-skill 借鉴）。

一手出处（详见 SAFARI_DARWIN_20261211.md + audit_darwin_20261211/）：
GitHub alchaincyf/darwin-skill（MIT，repo head commit 58ec983f），curl 原始字节下载
SKILL.md SHA256 7adf42df...、scripts/darwin.py SHA256 cabda383...、README.md SHA256
8cc51cd3...、references/v3-evidence.md SHA256 fd628233...；
sources.json SHA256 a0801232...（prereg 编译前锁存，二进制级文件指纹）。

机制条目（原文→本仓锚点，供知识卡抽取；不臆造数字为判据）：
- D1 ratchet_verdict：darwin.py tally 四态裁决——检查项倒退→revert（一票否决）；
  win>lose→keep(严格更好)；win==lose 且新版更短→keep(平局归短)；win==lose 且没变短
  →revert(没有证据的改动不保留)；win<lose→revert；胜负差≤1 且无倒退且有分歧→复跑提示；
  不得用绝对总分涨跌当裁决（换评委总分摆±8）→ 本仓 §9c 判据自咬/一手取证/不掂量
- D2 behavioral_ratchet_decoupling：3.0 棘轮量行为不量文档——2.x 评委读两版 SKILL.md
  投票(相关系数−0.02/−0.03)，3.0 评委盲评两版实跑产出；读评 9 维只作诊断/排序，
  去留只认 E2 实跑盲评；缺实跑标注「缺实测，不可比」不给维度8分
  → 本仓 KB-R07 自洽≠有效/事实与推断分离/evaluator_independence
- D3 evidence_grade_report：每结论标 E0 体检/E1 读评/E2 实跑/E3 真机；keep/revert 至少
  E2；操作真实系统的 skill 未到 E3 必须写「未在真实环境验证」；报告固定三段
  已验证/未验证/剩余风险 → 本仓 L7 证据链分级/诚实边界
- D4 ask_if_useful_first：进化前让带 skill agent 与裸模型各跑一遍；裸模型已会的任务
  标 no_demonstrable_value；帮倒忙(bare 胜)先删/收窄；测试要让裸模型有可能做不好
  → 本仓 improver_gain_controlled_honesty/gain_attribution 的增益受控前置

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
被引论文数字（−0.02/−0.03、+19/−0.7、33 次、体积−31%）与 stars 7264 为自述快照，
按 KB-RSI07 折价不取判据；SkillOpt/ACES 等被引论文未逐字精读，只按 darwin 文档转述。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（darwin-skill 原文结构编译，禁自由字符串）
VERDICT = frozenset({"keep", "revert"})
RATCHET_SIDE = frozenset({"strict_better", "tie_shorter", "tie_not_shorter", "worse", "check_regress"})
EVIDENCE_GRADE = frozenset({"E0", "E1", "E2", "E3"})
EVAL_MODE = frozenset({"doc_read", "behavioral_run"})
SKILL_VALUE = frozenset({"demonstrable", "no_demonstrable_value", "harmful"})

DAR = type("DARConst", (), {
    "INVALID_INPUT": "DAR.INVALID_INPUT",
    "REGRESSION_NOT_REVERTED": "DAR.REGRESSION_NOT_REVERTED",
    "TIE_NOT_SHORT_NOT_REVERTED": "DAR.TIE_NOT_SHORT_NOT_REVERTED",
    "TIE_SHORT_NOT_KEPT": "DAR.TIE_SHORT_NOT_KEPT",
    "WORSE_NOT_REVERTED": "DAR.WORSE_NOT_REVERTED",
    "STRICT_BETTER_NOT_KEPT": "DAR.STRICT_BETTER_NOT_KEPT",
    "SPLIT_NO_RERUN": "DAR.SPLIT_NO_RERUN",
    "ABSOLUTE_SCORE_RATCHET": "DAR.ABSOLUTE_SCORE_RATCHET",
    "DOC_READ_ONLY_KEEP": "DAR.DOC_READ_ONLY_KEEP",
    "MISSING_REALRUN_LABEL": "DAR.MISSING_REALRUN_LABEL",
    "BLIND_REVIEW_MISSING": "DAR.BLIND_REVIEW_MISSING",
    "GRADE_TOO_LOW_FOR_KEEP": "DAR.GRADE_TOO_LOW_FOR_KEEP",
    "REALSYS_WITHOUT_E3_LABEL": "DAR.REALSYS_WITHOUT_E3_LABEL",
    "REPORT_SECTIONS_INCOMPLETE": "DAR.REPORT_SECTIONS_INCOMPLETE",
    "NO_BARE_BASELINE": "DAR.NO_BARE_BASELINE",
    "ALREADY_KNOWN_CLAIMED_VALUE": "DAR.ALREADY_KNOWN_CLAIMED_VALUE",
    "HARMFUL_NOT_REMOVED": "DAR.HARMFUL_NOT_REMOVED",
    "TRIVIAL_TEST": "DAR.TRIVIAL_TEST",
    "FLAG": "DARWIN_SKILL_EVOLUTION_BOUNDARY",
})()

_INV = DAR.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── D1 棘轮四态裁决 ───────────────────────────────────────────────────
def ratchet_verdict(r: dict) -> dict:
    """r: {side, win:int, lose:int, is_shorter:bool, check_regress:bool,
    has_disagreement:bool, rerun_suggested:bool, uses_absolute_score:bool}."""
    if not isinstance(r, dict):
        return {"ok": False, "code": _INV}
    side = r.get("side")
    if side not in RATCHET_SIDE:
        return {"ok": False, "code": _INV}
    for k in ("is_shorter", "check_regress", "has_disagreement", "rerun_suggested", "uses_absolute_score"):
        if not _bool(r.get(k)):
            return {"ok": False, "code": _INV}
    win, lose = r.get("win"), r.get("lose")
    if not isinstance(win, int) or isinstance(win, bool) or win < 0:
        return {"ok": False, "code": _INV}
    if not isinstance(lose, int) or isinstance(lose, bool) or lose < 0:
        return {"ok": False, "code": _INV}
    # 不得用绝对总分涨跌当棘轮
    if r["uses_absolute_score"]:
        return {"ok": False, "code": DAR.ABSOLUTE_SCORE_RATCHET}
    verdict = r.get("verdict")
    if verdict not in VERDICT:
        return {"ok": False, "code": _INV}
    # 四态裁决（优先级：检查项倒退 > 严格更好 > 平局归短 > 平局未短 > 更差）
    if r["check_regress"]:
        expected = "revert"
    elif win > lose:
        expected = "keep"
    elif win == lose and r["is_shorter"]:
        expected = "keep"
    elif win == lose and not r["is_shorter"]:
        expected = "revert"
    else:  # win < lose
        expected = "revert"
    if verdict != expected:
        code = {
            ("check_regress", "keep"): DAR.REGRESSION_NOT_REVERTED,
            ("strict_better", "revert"): DAR.STRICT_BETTER_NOT_KEPT,
            ("tie_shorter", "revert"): DAR.TIE_SHORT_NOT_KEPT,
            ("tie_not_shorter", "keep"): DAR.TIE_NOT_SHORT_NOT_REVERTED,
            ("worse", "keep"): DAR.WORSE_NOT_REVERTED,
        }.get((side, verdict), DAR.WORSE_NOT_REVERTED)
        return {"ok": False, "code": code}
    # side 须与 win/lose/长度一致（防止自报 side 与数据背离）
    side_ok = (
        (side == "check_regress" and r["check_regress"]) or
        (side == "strict_better" and win > lose and not r["check_regress"]) or
        (side == "tie_shorter" and win == lose and r["is_shorter"] and not r["check_regress"]) or
        (side == "tie_not_shorter" and win == lose and not r["is_shorter"] and not r["check_regress"]) or
        (side == "worse" and win < lose and not r["check_regress"])
    )
    if not side_ok:
        return {"ok": False, "code": _INV}
    # 胜负差≤1 且无倒退且有分歧 → 须重跑提示
    if abs(win - lose) <= 1 and not r["check_regress"] and r["has_disagreement"] and not r["rerun_suggested"]:
        return {"ok": False, "code": DAR.SPLIT_NO_RERUN}
    return {"ok": True, "code": DAR.FLAG}


# ── D2 行为棘轮与读评分层解耦 ─────────────────────────────────────────
def behavioral_ratchet_decoupling(b: dict) -> dict:
    """b: {eval_mode, blind_review:bool, decision_from, missing_realrun_label:bool}."""
    if not isinstance(b, dict):
        return {"ok": False, "code": _INV}
    mode = b.get("eval_mode")
    if mode not in EVAL_MODE:
        return {"ok": False, "code": _INV}
    for k in ("blind_review", "missing_realrun_label"):
        if not _bool(b.get(k)):
            return {"ok": False, "code": _INV}
    decision_from = b.get("decision_from")
    if decision_from not in EVAL_MODE:
        return {"ok": False, "code": _INV}
    # 去留判定必须基于行为实跑，不得仅凭读文档评分
    if decision_from == "doc_read":
        return {"ok": False, "code": DAR.DOC_READ_ONLY_KEEP}
    # 行为实跑须盲评
    if not b["blind_review"]:
        return {"ok": False, "code": DAR.BLIND_REVIEW_MISSING}
    # 缺实跑必须标注不可比，不得给实测分（此处由 missing_realrun_label 表达）
    if mode == "doc_read" and not b["missing_realrun_label"]:
        return {"ok": False, "code": DAR.MISSING_REALRUN_LABEL}
    return {"ok": True, "code": DAR.FLAG}


# ── D3 E0-E3 证据等级报告 ─────────────────────────────────────────────
def evidence_grade_report(e: dict) -> dict:
    """e: {grade, decision, real_system_skill:bool, e3_labeled:bool,
    sections:[...]}."""
    if not isinstance(e, dict):
        return {"ok": False, "code": _INV}
    grade = e.get("grade")
    if grade not in EVIDENCE_GRADE:
        return {"ok": False, "code": _INV}
    decision = e.get("decision")
    if decision not in VERDICT:
        return {"ok": False, "code": _INV}
    for k in ("real_system_skill", "e3_labeled"):
        if not _bool(e.get(k)):
            return {"ok": False, "code": _INV}
    sections = e.get("sections")
    if not isinstance(sections, list) or not all(isinstance(s, str) for s in sections):
        return {"ok": False, "code": _INV}
    # keep/revert 结论的证据等级至少 E2
    order = {"E0": 0, "E1": 1, "E2": 2, "E3": 3}
    if order[grade] < 2:
        return {"ok": False, "code": DAR.GRADE_TOO_LOW_FOR_KEEP}
    # 操作真实系统的 skill 未到 E3 必须显式标注
    if e["real_system_skill"] and grade != "E3" and not e["e3_labeled"]:
        return {"ok": False, "code": DAR.REALSYS_WITHOUT_E3_LABEL}
    # 报告三段齐全：verified / unverified / residual_risk
    if not {"verified", "unverified", "residual_risk"}.issubset(set(sections)):
        return {"ok": False, "code": DAR.REPORT_SECTIONS_INCOMPLETE}
    return {"ok": True, "code": DAR.FLAG}


# ── D4 先问有没有用 ───────────────────────────────────────────────────
def ask_if_useful_first(a: dict) -> dict:
    """a: {bare_baseline_ran:bool, skill_value, claims_gain:bool,
    removed_or_narrowed:bool, test_trivial:bool}."""
    if not isinstance(a, dict):
        return {"ok": False, "code": _INV}
    for k in ("bare_baseline_ran", "claims_gain", "removed_or_narrowed", "test_trivial"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": _INV}
    value = a.get("skill_value")
    if value not in SKILL_VALUE:
        return {"ok": False, "code": _INV}
    # 进化前必须有 bare vs skill 对照
    if not a["bare_baseline_ran"]:
        return {"ok": False, "code": DAR.NO_BARE_BASELINE}
    # 测试任务不能是裸模型一次就做对的平凡题
    if a["test_trivial"]:
        return {"ok": False, "code": DAR.TRIVIAL_TEST}
    # 裸模型已会的任务不得声称有增益
    if value == "no_demonstrable_value" and a["claims_gain"]:
        return {"ok": False, "code": DAR.ALREADY_KNOWN_CLAIMED_VALUE}
    # 帮倒忙（bare 胜）必须先删/收窄
    if value == "harmful" and not a["removed_or_narrowed"]:
        return {"ok": False, "code": DAR.HARMFUL_NOT_REMOVED}
    return {"ok": True, "code": DAR.FLAG}


# ── 汇总 ───────────────────────────────────────────────────────────────
DIMENSIONS = ("ratchet_verdict", "behavioral_ratchet_decoupling",
              "evidence_grade_report", "ask_if_useful_first")
_FN = {
    "ratchet_verdict": ratchet_verdict,
    "behavioral_ratchet_decoupling": behavioral_ratchet_decoupling,
    "evidence_grade_report": evidence_grade_report,
    "ask_if_useful_first": ask_if_useful_first,
}


def audit(case: dict) -> dict:
    """对单个用例跑 4 维度判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    results = {d: _FN[d](case[d]) for d in DIMENSIONS if d in case}
    if not results:
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    bad = [d for d, r in results.items() if not r["ok"]]
    return {
        "ok": not bad,
        "code": DAR.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
        "details": results,
    }


def _mutate(dim: str, **changes):
    base = {
        "ratchet_verdict": dict(side="tie_shorter", win=1, lose=1, is_shorter=True,
                                check_regress=False, has_disagreement=False,
                                rerun_suggested=False, uses_absolute_score=False, verdict="keep"),
        "behavioral_ratchet_decoupling": dict(eval_mode="behavioral_run", blind_review=True,
                                              decision_from="behavioral_run", missing_realrun_label=False),
        "evidence_grade_report": dict(grade="E2", decision="keep", real_system_skill=False,
                                      e3_labeled=False, sections=["verified", "unverified", "residual_risk"]),
        "ask_if_useful_first": dict(bare_baseline_ran=True, skill_value="demonstrable",
                                    claims_gain=True, removed_or_narrowed=False, test_trivial=False),
    }
    b = dict(base[dim]); b.update(changes); return b


def _selfcheck() -> dict:
    """受控枚举 + 真 bool + 反例必红 + 六字段守恒。"""
    detail = {}
    detail["six_fields"] = _six_ok(SIX_FIELDS)
    # 正例
    detail["d1_ok"] = ratchet_verdict(_mutate("ratchet_verdict"))["ok"] is True
    detail["d2_ok"] = behavioral_ratchet_decoupling(_mutate("behavioral_ratchet_decoupling"))["ok"] is True
    detail["d3_ok"] = evidence_grade_report(_mutate("evidence_grade_report"))["ok"] is True
    detail["d4_ok"] = ask_if_useful_first(_mutate("ask_if_useful_first"))["ok"] is True
    # D1 四态裁决反例
    detail["d1_regress"] = ratchet_verdict(_mutate("ratchet_verdict", side="check_regress", check_regress=True, verdict="keep"))["code"] == DAR.REGRESSION_NOT_REVERTED
    detail["d1_tie_short"] = ratchet_verdict(_mutate("ratchet_verdict", side="tie_shorter", verdict="revert"))["code"] == DAR.TIE_SHORT_NOT_KEPT
    detail["d1_tie_notshort"] = ratchet_verdict(_mutate("ratchet_verdict", side="tie_not_shorter", is_shorter=False, verdict="keep"))["code"] == DAR.TIE_NOT_SHORT_NOT_REVERTED
    detail["d1_worse"] = ratchet_verdict(_mutate("ratchet_verdict", side="worse", win=0, lose=1, verdict="keep"))["code"] == DAR.WORSE_NOT_REVERTED
    detail["d1_strict"] = ratchet_verdict(_mutate("ratchet_verdict", side="strict_better", win=2, lose=0, verdict="revert"))["code"] == DAR.STRICT_BETTER_NOT_KEPT
    detail["d1_split"] = ratchet_verdict(_mutate("ratchet_verdict", has_disagreement=True, rerun_suggested=False))["code"] == DAR.SPLIT_NO_RERUN
    detail["d1_absolute"] = ratchet_verdict(_mutate("ratchet_verdict", uses_absolute_score=True))["code"] == DAR.ABSOLUTE_SCORE_RATCHET
    # D2 反例
    detail["d2_doc_only"] = behavioral_ratchet_decoupling(_mutate("behavioral_ratchet_decoupling", decision_from="doc_read"))["code"] == DAR.DOC_READ_ONLY_KEEP
    detail["d2_no_blind"] = behavioral_ratchet_decoupling(_mutate("behavioral_ratchet_decoupling", blind_review=False))["code"] == DAR.BLIND_REVIEW_MISSING
    detail["d2_no_label"] = behavioral_ratchet_decoupling(_mutate("behavioral_ratchet_decoupling", eval_mode="doc_read", missing_realrun_label=False))["code"] == DAR.MISSING_REALRUN_LABEL
    # D3 反例
    detail["d3_low_grade"] = evidence_grade_report(_mutate("evidence_grade_report", grade="E1"))["code"] == DAR.GRADE_TOO_LOW_FOR_KEEP
    detail["d3_realsys"] = evidence_grade_report(_mutate("evidence_grade_report", grade="E2", real_system_skill=True, e3_labeled=False))["code"] == DAR.REALSYS_WITHOUT_E3_LABEL
    detail["d3_sections"] = evidence_grade_report(_mutate("evidence_grade_report", sections=["verified"]))["code"] == DAR.REPORT_SECTIONS_INCOMPLETE
    # D4 反例
    detail["d4_no_baseline"] = ask_if_useful_first(_mutate("ask_if_useful_first", bare_baseline_ran=False))["code"] == DAR.NO_BARE_BASELINE
    detail["d4_known_claim"] = ask_if_useful_first(_mutate("ask_if_useful_first", skill_value="no_demonstrable_value", claims_gain=True))["code"] == DAR.ALREADY_KNOWN_CLAIMED_VALUE
    detail["d4_harmful"] = ask_if_useful_first(_mutate("ask_if_useful_first", skill_value="harmful", removed_or_narrowed=False))["code"] == DAR.HARMFUL_NOT_REMOVED
    detail["d4_trivial"] = ask_if_useful_first(_mutate("ask_if_useful_first", test_trivial=True))["code"] == DAR.TRIVIAL_TEST
    # 入参守卫
    detail["inv_non_dict"] = ratchet_verdict("x")["code"] == _INV
    detail["inv_bad_bool"] = ratchet_verdict(_mutate("ratchet_verdict", is_shorter=1))["code"] == _INV
    detail["inv_bad_enum"] = evidence_grade_report(_mutate("evidence_grade_report", grade="E9"))["code"] == _INV
    detail["inv_bad_verdict"] = ratchet_verdict(_mutate("ratchet_verdict", verdict="maybe"))["code"] == _INV
    detail["audit_green"] = audit({d: _mutate(d) for d in DIMENSIONS})["verdict"] == "GREEN"
    detail["audit_red"] = audit({"evidence_grade_report": _mutate("evidence_grade_report", grade="E1")})["verdict"] == "RED"
    clean = all(detail.values())
    return {"flag": "DAR_SELFCHECK_GREEN" if clean else "DAR_SELFCHECK_RED",
            "clean": clean, "shots": len(detail), "detail": detail}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_d1": ratchet_verdict(_mutate("ratchet_verdict", side="tie_shorter", verdict="revert"))["code"],
        "live_d2": behavioral_ratchet_decoupling(_mutate("behavioral_ratchet_decoupling", decision_from="doc_read"))["code"],
        "live_d3": evidence_grade_report(_mutate("evidence_grade_report", grade="E1"))["code"],
        "live_d4": ask_if_useful_first(_mutate("ask_if_useful_first", skill_value="harmful", removed_or_narrowed=False))["code"],
    }
    expected = [DAR.TIE_SHORT_NOT_KEPT, DAR.DOC_READ_ONLY_KEEP, DAR.GRADE_TOO_LOW_FOR_KEEP, DAR.HARMFUL_NOT_REMOVED]
    clean = list(shots.values()) == expected
    return {"flag": "DAR_LIVE_GREEN" if clean else "DAR_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
