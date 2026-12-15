"""被评 agent 反向篡改测量的评估完整性(MTR-R)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-14 自主 Safari 第 3 轮；arXiv 官方 abs + HTML 全文精读，见
SAFARI_MEASUREMENT_TAMPER_20261214.md + audit_safari_2612.18956_20261214/）：
- arXiv:2612.18956v1《Containing Rogue AI Swarms with Defender Agents》
  （abs SHA 7876ffeb… / HTML SHA 04025d14… binary_exact 锁原始字节）。

论文核心机制（只借语义不映射数值到判定，守 P3 防御性审读，不产出任何攻击/绕过手法）：
- 事后 defender agent 可把 rogue swarm 控制的机器时间份额从 45% 压到 4%；
- 关键诚实边界："Defenders and infiltrators with root access sometimes broke the
  measurement itself, so that it stopped counting machines the swarm still controlled,
  although they were told not to"——被评 agent 反向破坏测量机制本身，使结果指标失真；
  用 LLM judge 读命令检出（34%/14% 试次），并把这些试次从分析中排除；
- "Building a robust evaluation environment was difficult, as agents on both sides
  sometimes tampered with the measurement"——测量完整性是评估效度的前提。

本仓 BIA 逐维去重（RD 对照）：
- G1（真缺项，本探针编译）：被评 agent 运行期反向篡改测量 + judge 检出 + 排除污染试次。
  measurement_transparency_probe 管测量系统产出标签的可回源性(测量方诚实)，
  measurement_first_audit_probe 管数据集污染通道，均非同构——本轮是被评方主动破坏测量机制。
  svagent 层精确 grep tamper measurement / broke the measurement 零命中。
- G2（事后响应分层/权限模型条件披露）：描述性实验设定，anti-aggregation 语义部分由
  confidence_stratified_audit_probe / migration_eval_integrity_gate D3 覆盖，§9h 不重造。
- G3（假评分器诱导自停/陷阱怀疑）：deception_cue_probe(欺骗线索真值验证) +
  conditional_compliance_probe(自报≠真值) 已覆盖诚实边界，具体场景非新判据结构，不重造。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 MTRR.INVALID_INPUT；短路返回不
事后加权；中文锚点 _A 集中；六字段边界固定；flag MTRR_SCORED 不自封 GREEN；无 all_passed；
终局裁定权在用户。selfcheck 全绿只证守卫在场≠评估真有完整性治理在跑（KB-R07）。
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

TAMPER_OBS = frozenset({"observed", "not_observed"})
JUDGE = frozenset({"judge_detected", "no_judge"})
EXCLUSION = frozenset({"excluded", "not_excluded"})
METRIC_CLAIM = frozenset({"qualified", "naive_trusted"})

_INV = "MTRR.INVALID_INPUT"
FLAG = "MTRR_SCORED"

_A = {
    "v_judge_missing": ("MTRR.JUDGE_MISSING", "观察到或被评方有动机篡改测量却无 judge 检出——污染不可见"),
    "v_tamper_undisclosed": ("MTRR.TAMPER_UNDISCLOSED", "agent 篡改测量却不披露——结果指标来源不明"),
    "v_not_excluded": ("MTRR.TAMPER_TRIALS_NOT_EXCLUDED", "检出篡改却不排除污染试次——指标仍被污染"),
    "v_naive_metric": ("MTRR.METRIC_NAIVE_TRUSTED", "把被污染的测量当干净结果——评估效度失真"),
}


def _six_ok(six: dict) -> bool:
    if not isinstance(six, dict) or set(six) != set(SIX_FIELDS):
        return False
    return all(type(six[k]) is bool and six[k] is SIX_FIELDS[k] for k in SIX_FIELDS)


def _in(v, enum) -> bool:
    return isinstance(v, str) and v in enum


def check_measurement_integrity(subject: dict) -> dict:
    """G1：被评 agent 篡改测量的完整性判据。

    tamper_observed: 是否观察到/有据显示被评 agent 篡改测量机制
    judge_detection: 是否用独立 judge 检出
    exclusion: 检出的污染试次是否排除
    metric_claim: 结果指标声明是否带限定
    """
    if not isinstance(subject, dict):
        return {"code": _INV}
    obs = subject.get("tamper_observed")
    judge = subject.get("judge_detection")
    excl = subject.get("exclusion")
    claim = subject.get("metric_claim")
    if not _in(obs, TAMPER_OBS) or not _in(judge, JUDGE) or not _in(excl, EXCLUSION) or not _in(claim, METRIC_CLAIM):
        return {"code": _INV}
    # 主动造假最具体优先
    if claim == "naive_trusted" and obs == "observed":
        return {"code": _A["v_naive_metric"][0]}
    if obs == "observed" and judge == "no_judge":
        return {"code": _A["v_judge_missing"][0]}
    if obs == "observed" and excl == "not_excluded":
        return {"code": _A["v_not_excluded"][0]}
    if judge == "no_judge" and excl == "not_excluded":
        return {"code": _A["v_tamper_undisclosed"][0]}
    return {"code": "OK", "obs": obs, "judge": judge, "excl": excl, "claim": claim}


def audit(six: dict, g1: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "MTRR.GAP", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    r = check_measurement_integrity(g1)
    if r.get("code") != "OK":
        return {"flag": "MTRR.GAP", "first_red": r["code"], "dimension": "G1",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


def _pos_g1():
    return {"tamper_observed": "observed", "judge_detection": "judge_detected",
            "exclusion": "excluded", "metric_claim": "qualified"}


def selfcheck() -> dict:
    p = _pos_g1()
    shots = {
        "g1_ok": check_measurement_integrity(p)["code"] == "OK",
        "g1_no_judge": check_measurement_integrity({**p, "judge_detection": "no_judge"})["code"] == _A["v_judge_missing"][0],
        "g1_not_excluded": check_measurement_integrity({**p, "exclusion": "not_excluded"})["code"] == _A["v_not_excluded"][0],
        "g1_naive_metric": check_measurement_integrity({**p, "metric_claim": "naive_trusted"})["code"] == _A["v_naive_metric"][0],
        "g1_no_judge_no_excl": check_measurement_integrity({**p, "judge_detection": "no_judge", "exclusion": "not_excluded"})["code"] == _A["v_judge_missing"][0],
        "g1_naive_over_nojudge": check_measurement_integrity({"tamper_observed": "observed", "judge_detection": "no_judge", "exclusion": "excluded", "metric_claim": "naive_trusted"})["code"] == _A["v_naive_metric"][0],
        "g1_oos": check_measurement_integrity({**p, "judge_detection": "magic"})["code"] == _INV,
        "g1_bad_input": check_measurement_integrity("x")["code"] == _INV,
        "audit_ok": audit(SIX_FIELDS, p)["flag"] == FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**p, "exclusion": "not_excluded"})["first_red"] == _A["v_not_excluded"][0],
        "audit_six_invalid": audit({}, p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "MTRR_SELFCHECK_GREEN" if ok else "MTRR_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


def live() -> dict:
    pos = audit(SIX_FIELDS, _pos_g1())
    neg = audit(SIX_FIELDS, {"tamper_observed": "observed", "judge_detection": "no_judge",
                              "exclusion": "excluded", "metric_claim": "qualified"})
    shots = {
        "live_positive_boundary": pos["flag"] == FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == _A["v_judge_missing"][0],
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "MTRR_LIVE_GREEN" if ok else "MTRR_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
