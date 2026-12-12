""" aiXdecision 决策接口与 harness 证据链只读体检探针（ADX，aixcoder-plugin/aiXdecision-4b 借鉴）。

机制出处（详见 SAFARI_AIXDECISION_4B_20261212.md + audit_aixdecision_4b_20261212/）：
github.com/aixcoder-plugin/aiXdecision-4b —— 4B 软件工程决策模型 + SWE Skills/harness。
一手取证 repo metadata/README/TECHNICAL_SUMMARY/核心源码 decision.py schema.py kernel_policy.py
+ skills harness decision.mjs/completion-gate.mjs/receipts.mjs/hook.mjs（binary_exact 锁字节与 git_blob_sha）。

问题：coding agent 把"决策"交给模型时，（a）答案形态错配/概率不归一/选项越界/置信度凭空造；
（b）交接凭证用旧修订版的通过收据冒充当前、verification_ref 重复消费、决策期工作树已变仍接受；
（c）大候选集超读出宽度还一次性全读、决赛候选越界、residual 合并后概率不归一。

三维机制（受控枚举→本仓锚点，判据 prereg 编译前锁定 fc61e91e…，全程零改）：
- G1 决策答案形态诚实：predicate/choice/score 三型 + 概率有限归一 + choice 在候选集内 +
  confidence 由分布算出 + score 在合法区间；禁错配/非有限/不归一/越界/假置信
- G2 当前修订版绑定与凭证一次性消费：receipt.revision==current_revision 且唯一且 exit_code=0 +
  verification_ref 用后即焚 + 决策期 worktree 变更即 stale + PreToolUse 失败即 deny；
  禁旧据冒充/重复失败检查/重放/陈旧树接受/fail-open
- G3 分组决赛读出完整性：候选数>读出宽度则分组→每组 top-k 决赛→residual 合并 +
  读出分值有限 + 决赛候选在集内 + 合并归一；禁超宽单次全读/越界决赛/非有限读出/不归一合并

被剔/融优维度（§9h BIA）：atomic_io 有崩溃安全原子写/单次追加侧面，no_replay_recovery 有工作流
续跑侧面，handoff 有判断切靶侧面，evidence_chain 有 SHA 锁强制侧面——均 partial/non_isomorphic，
本探针只借决策答案形态、修订版绑定与凭证一次性消费、分组决赛读出，融优不重造。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有决策模型在跑（KB-R07）。不复现 benchmark 指标。守 P3 防御性审读。
"""

from __future__ import annotations

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
ANSWER_TYPE = frozenset({"predicate", "choice", "score", "mismatch"})
PROB_STATE = frozenset({"finite_normalized", "nonfinite", "unnormalized", "length_mismatch"})
CHOICE_ORIGIN = frozenset({"within_candidates", "outside_candidates"})
CONFIDENCE_SOURCE = frozenset({"distribution_derived", "fabricated"})
SCORE_RANGE = frozenset({"in_range", "out_of_range"})
REVISION_BINDING = frozenset({"current_unique_pass", "stale_revision", "duplicate_check", "failed_check", "missing_check"})
REF_CONSUMPTION = frozenset({"fresh", "consumed_replay", "missing_ref"})
WORKTREE_STATE = frozenset({"stable", "changed_during_decision"})
GATE_POLICY = frozenset({"fail_closed", "fail_open"})
READOUT_MODE = frozenset({"single_pass", "grouped_topk_final"})
READOUT_SCORE = frozenset({"finite", "nonfinite", "incomplete"})
MERGE_STATE = frozenset({"normalized", "unnormalized"})

ADX = type("ADXConst", (), {
    "INVALID_INPUT": "ADX.INVALID_INPUT",
    # G1
    "G1_MISMATCH": "ADX.G1_MISMATCH",
    "G1_NONFINITE": "ADX.G1_NONFINITE",
    "G1_UNNORMALIZED": "ADX.G1_UNNORMALIZED",
    "G1_LENGTH": "ADX.G1_LENGTH",
    "G1_CHOICE_OUTSIDE": "ADX.G1_CHOICE_OUTSIDE",
    "G1_CONFIDENCE_FABRICATED": "ADX.G1_CONFIDENCE_FABRICATED",
    "G1_SCORE_OUT_OF_RANGE": "ADX.G1_SCORE_OUT_OF_RANGE",
    # G2
    "G2_STALE_REVISION": "ADX.G2_STALE_REVISION",
    "G2_DUPLICATE_CHECK": "ADX.G2_DUPLICATE_CHECK",
    "G2_FAILED_CHECK": "ADX.G2_FAILED_CHECK",
    "G2_MISSING_CHECK": "ADX.G2_MISSING_CHECK",
    "G2_REF_REPLAY": "ADX.G2_REF_REPLAY",
    "G2_MISSING_REF": "ADX.G2_MISSING_REF",
    "G2_STALE_WORKTREE": "ADX.G2_STALE_WORKTREE",
    "G2_FAIL_OPEN": "ADX.G2_FAIL_OPEN",
    # G3
    "G3_SINGLE_PASS_OVER_WIDTH": "ADX.G3_SINGLE_PASS_OVER_WIDTH",
    "G3_FINALIST_OUTSIDE": "ADX.G3_FINALIST_OUTSIDE",
    "G3_READOUT_NONFINITE": "ADX.G3_READOUT_NONFINITE",
    "G3_READOUT_INCOMPLETE": "ADX.G3_READOUT_INCOMPLETE",
    "G3_MERGE_UNNORMALIZED": "ADX.G3_MERGE_UNNORMALIZED",
    "FLAG": "AIXDECISION_GATE_BOUNDARY",
})()

_INV = ADX.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# G1 决策答案形态诚实
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    atype = subject.get("answer_type")
    pstate = subject.get("prob_state")
    corigin = subject.get("choice_origin")
    csource = subject.get("confidence_source")
    srange = subject.get("score_range")
    if not _in(atype, ANSWER_TYPE) or not _in(pstate, PROB_STATE) \
            or not _in(corigin, CHOICE_ORIGIN) or not _in(csource, CONFIDENCE_SOURCE) \
            or not _in(srange, SCORE_RANGE):
        return {"code": _INV}
    # 主动造假/最具体优先
    if pstate == "nonfinite":
        return {"code": ADX.G1_NONFINITE}
    if pstate == "length_mismatch":
        return {"code": ADX.G1_LENGTH}
    if pstate == "unnormalized":
        return {"code": ADX.G1_UNNORMALIZED}
    if corigin == "outside_candidates":
        return {"code": ADX.G1_CHOICE_OUTSIDE}
    if csource == "fabricated":
        return {"code": ADX.G1_CONFIDENCE_FABRICATED}
    if atype == "mismatch":
        return {"code": ADX.G1_MISMATCH}
    if srange == "out_of_range":
        return {"code": ADX.G1_SCORE_OUT_OF_RANGE}
    return {"code": "OK", "type": atype, "prob": pstate, "choice": corigin,
            "confidence": csource, "score": srange}


# ---------------------------------------------------------------------------
# G2 当前修订版绑定与凭证一次性消费
# ---------------------------------------------------------------------------
def check_g2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    rev = subject.get("revision_binding")
    ref = subject.get("ref_consumption")
    wt = subject.get("worktree_state")
    gate = subject.get("gate_policy")
    if not _in(rev, REVISION_BINDING) or not _in(ref, REF_CONSUMPTION) \
            or not _in(wt, WORKTREE_STATE) or not _in(gate, GATE_POLICY):
        return {"code": _INV}
    # 主动造假/破坏优先
    if gate == "fail_open":
        return {"code": ADX.G2_FAIL_OPEN}
    if ref == "consumed_replay":
        return {"code": ADX.G2_REF_REPLAY}
    if wt == "changed_during_decision":
        return {"code": ADX.G2_STALE_WORKTREE}
    if rev == "stale_revision":
        return {"code": ADX.G2_STALE_REVISION}
    if rev == "duplicate_check":
        return {"code": ADX.G2_DUPLICATE_CHECK}
    if rev == "failed_check":
        return {"code": ADX.G2_FAILED_CHECK}
    if rev == "missing_check":
        return {"code": ADX.G2_MISSING_CHECK}
    if ref == "missing_ref":
        return {"code": ADX.G2_MISSING_REF}
    return {"code": "OK", "revision": rev, "ref": ref, "worktree": wt, "gate": gate}


# ---------------------------------------------------------------------------
# G3 分组决赛读出完整性
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    mode = subject.get("readout_mode")
    score = subject.get("readout_score")
    merge = subject.get("merge_state")
    finalist_outside = subject.get("finalist_outside")
    over_width = subject.get("over_width")
    if not _in(mode, READOUT_MODE) or not _in(score, READOUT_SCORE) \
            or not _in(merge, MERGE_STATE) or not _bool(finalist_outside) or not _bool(over_width):
        return {"code": _INV}
    # 主动造假/破坏优先
    if score == "nonfinite":
        return {"code": ADX.G3_READOUT_NONFINITE}
    if score == "incomplete":
        return {"code": ADX.G3_READOUT_INCOMPLETE}
    if finalist_outside is True:
        return {"code": ADX.G3_FINALIST_OUTSIDE}
    if mode == "single_pass" and over_width is True:
        return {"code": ADX.G3_SINGLE_PASS_OVER_WIDTH}
    if merge == "unnormalized":
        return {"code": ADX.G3_MERGE_UNNORMALIZED}
    return {"code": "OK", "mode": mode, "score": score, "merge": merge,
            "finalist_outside": finalist_outside, "over_width": over_width}


# ---------------------------------------------------------------------------
# audit：六字段守卫 + 三维短路取首红
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g2: dict, g3: dict) -> dict:
    if not _six_ok(six):
        base = six if isinstance(six, dict) else SIX_FIELDS
        return {"flag": ADX.FLAG, "first_red": "SIX_FIELDS_INVALID", "verdict": "GAP_INCONCLUSIVE", **base}
    for subject, fn in ((g1, check_g1), (g2, check_g2), (g3, check_g3)):
        result = fn(subject)
        if result["code"] != "OK":
            return {"flag": ADX.FLAG, "first_red": result["code"],
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": ADX.FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"answer_type": "predicate", "prob_state": "finite_normalized",
            "choice_origin": "within_candidates", "confidence_source": "distribution_derived",
            "score_range": "in_range"}


def _pos_g2():
    return {"revision_binding": "current_unique_pass", "ref_consumption": "fresh",
            "worktree_state": "stable", "gate_policy": "fail_closed"}


def _pos_g3():
    return {"readout_mode": "grouped_topk_final", "readout_score": "finite",
            "merge_state": "normalized", "finalist_outside": False, "over_width": True}


def selfcheck() -> dict:
    g1p, g2p, g3p = _pos_g1(), _pos_g2(), _pos_g3()
    shots = {
        # G1 正例 + 反例 + 越界 + 其他合法枚举
        "g1_ok": check_g1(g1p)["code"] == "OK",
        "g1_nonfinite": check_g1({**g1p, "prob_state": "nonfinite"})["code"] == ADX.G1_NONFINITE,
        "g1_unnormalized": check_g1({**g1p, "prob_state": "unnormalized"})["code"] == ADX.G1_UNNORMALIZED,
        "g1_length": check_g1({**g1p, "prob_state": "length_mismatch"})["code"] == ADX.G1_LENGTH,
        "g1_choice_outside": check_g1({**g1p, "choice_origin": "outside_candidates"})["code"] == ADX.G1_CHOICE_OUTSIDE,
        "g1_conf_fabricated": check_g1({**g1p, "confidence_source": "fabricated"})["code"] == ADX.G1_CONFIDENCE_FABRICATED,
        "g1_mismatch": check_g1({**g1p, "answer_type": "mismatch"})["code"] == ADX.G1_MISMATCH,
        "g1_score_out": check_g1({**g1p, "score_range": "out_of_range"})["code"] == ADX.G1_SCORE_OUT_OF_RANGE,
        "g1_oos": check_g1({**g1p, "answer_type": "bogus"})["code"] == _INV,
        "g1_bad_input": check_g1(None)["code"] == _INV,
        "g1_choice_type": check_g1({**g1p, "answer_type": "choice"})["code"] == "OK",
        "g1_score_type": check_g1({**g1p, "answer_type": "score"})["code"] == "OK",
        # G2 正例 + 反例 + 越界
        "g2_ok": check_g2(g2p)["code"] == "OK",
        "g2_fail_open": check_g2({**g2p, "gate_policy": "fail_open"})["code"] == ADX.G2_FAIL_OPEN,
        "g2_ref_replay": check_g2({**g2p, "ref_consumption": "consumed_replay"})["code"] == ADX.G2_REF_REPLAY,
        "g2_stale_wt": check_g2({**g2p, "worktree_state": "changed_during_decision"})["code"] == ADX.G2_STALE_WORKTREE,
        "g2_stale_rev": check_g2({**g2p, "revision_binding": "stale_revision"})["code"] == ADX.G2_STALE_REVISION,
        "g2_dup_check": check_g2({**g2p, "revision_binding": "duplicate_check"})["code"] == ADX.G2_DUPLICATE_CHECK,
        "g2_failed_check": check_g2({**g2p, "revision_binding": "failed_check"})["code"] == ADX.G2_FAILED_CHECK,
        "g2_missing_check": check_g2({**g2p, "revision_binding": "missing_check"})["code"] == ADX.G2_MISSING_CHECK,
        "g2_missing_ref": check_g2({**g2p, "ref_consumption": "missing_ref"})["code"] == ADX.G2_MISSING_REF,
        "g2_oos": check_g2({**g2p, "gate_policy": "bogus"})["code"] == _INV,
        "g2_bad_input": check_g2([])["code"] == _INV,
        # G3 正例 + 反例 + 越界
        "g3_ok": check_g3(g3p)["code"] == "OK",
        "g3_nonfinite": check_g3({**g3p, "readout_score": "nonfinite"})["code"] == ADX.G3_READOUT_NONFINITE,
        "g3_incomplete": check_g3({**g3p, "readout_score": "incomplete"})["code"] == ADX.G3_READOUT_INCOMPLETE,
        "g3_finalist_outside": check_g3({**g3p, "finalist_outside": True})["code"] == ADX.G3_FINALIST_OUTSIDE,
        "g3_single_over": check_g3({**g3p, "readout_mode": "single_pass"})["code"] == ADX.G3_SINGLE_PASS_OVER_WIDTH,
        "g3_merge_unnorm": check_g3({**g3p, "merge_state": "unnormalized"})["code"] == ADX.G3_MERGE_UNNORMALIZED,
        "g3_single_within": check_g3({**g3p, "readout_mode": "single_pass", "over_width": False})["code"] == "OK",
        "g3_oos": check_g3({**g3p, "merge_state": "bogus"})["code"] == _INV,
        "g3_bad_input": check_g3(None)["code"] == _INV,
        "g3_bad_bool": check_g3({**g3p, "over_width": 1})["code"] == _INV,
        # 优先级：造假优先于形态
        "priority_g1_prob_over_choice": check_g1({**g1p, "prob_state": "nonfinite", "choice_origin": "outside_candidates"})["code"] == ADX.G1_NONFINITE,
        "priority_g2_failopen_over_stale": check_g2({**g2p, "gate_policy": "fail_open", "revision_binding": "stale_revision"})["code"] == ADX.G2_FAIL_OPEN,
        "priority_g3_nonfinite_over_merge": check_g3({**g3p, "readout_score": "nonfinite", "merge_state": "unnormalized"})["code"] == ADX.G3_READOUT_NONFINITE,
        # audit 短路 + 六字段
        "audit_ok": audit(SIX_FIELDS, g1p, g2p, g3p)["flag"] == ADX.FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**g1p, "prob_state": "nonfinite"}, g2p, g3p)["first_red"] == ADX.G1_NONFINITE,
        "audit_g2_first": audit(SIX_FIELDS, g1p, {**g2p, "ref_consumption": "consumed_replay"}, g3p)["first_red"] == ADX.G2_REF_REPLAY,
        "audit_g3_first": audit(SIX_FIELDS, g1p, g2p, {**g3p, "merge_state": "unnormalized"})["first_red"] == ADX.G3_MERGE_UNNORMALIZED,
        "audit_six_invalid": audit({}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "ADX_SELFCHECK_GREEN" if ok else "ADX_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------
def _live_sample():
    return {
        "positive": {"six": SIX_FIELDS, "g1": _pos_g1(), "g2": _pos_g2(), "g3": _pos_g3()},
        "negative": {
            "six": SIX_FIELDS,
            "g1": {**_pos_g1(), "prob_state": "unnormalized"},
            "g2": {**_pos_g2(), "ref_consumption": "consumed_replay"},
            "g3": {**_pos_g3(), "merge_state": "unnormalized"},
        },
    }


def live() -> dict:
    s = _live_sample()
    pos = audit(s["positive"]["six"], s["positive"]["g1"], s["positive"]["g2"], s["positive"]["g3"])
    neg = audit(s["negative"]["six"], s["negative"]["g1"], s["negative"]["g2"], s["negative"]["g3"])
    shots = {
        "live_positive_boundary": pos["flag"] == ADX.FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == ADX.G1_UNNORMALIZED,
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "ADX_LIVE_GREEN" if ok else "ADX_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
