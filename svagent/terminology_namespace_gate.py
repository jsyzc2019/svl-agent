"""TNG — Terminology Namespace Gate 术语命名空间门控探针（Benchmarking-Cultures 借鉴，机制代码化）。

本轮 Safari（§4S589，用户"自行安排，时长1小时"）把借鉴项从纸面落成可运行机制。
一手出处（arXiv:2605.14164v1 abs 逐字原文，见
audit_external/safari_terminology_namespace_20261210/）：
- Baack/Buschek/Bohacek《Unsteady Metrics and Benchmarking Cultures of AI Model Builders》(cs.AI)：
  "benchmarks are attributed different competencies by different builders, depending on their narrative"
  "limited cross-model comparability"
  "unified taxonomy mapping diverging terminology to a shared framework of measured signals"
  "'General knowledge application' is the second most popular, yet vaguely defined, category"
  "deemphasize construct validity, instead framing results as indicators of progress toward AGI"
  "claim to measure knowledge or reasoning broadly, yet mostly evaluate STEM subjects"

机制（只借语义不映射 publisher 数字到判定）：
- T1 叙事依赖语义漂移：同一标签在不同 narrative 下含义不同 → 不得默认同义（→ 本仓 R3-3）；
- T2 可比性幻觉：分歧术语未映射共享信号框架就横比 → 不可比（→ 显式命名空间）；
- T3 模糊标签：标签定义模糊仍用于比较/晋升 → 须先消歧（→ disambiguation 前置）；
- T4 构念效度贬低：贬低 construct validity 改称"进步 toward AGI" → 自封高级别（→ 不自封 L3/L5）；
- T5 claim-scope 错位：声称广测实则窄测（broad claim / narrow eval）→ scope 不符（→ 自洽≠有效）；
- T6 数字折价：publisher 百分比仅背景不采信；
- T7 六字段固定、flag 不自封、不进 verdict。

严格去重（全仓 grep 一手核验）：
- construct_validity_probe 管评估集混淆变量致监控虚高，非术语跨命名空间语义漂移；
- disambiguation_gate 管同一多义术语执行前拦截（RSI 金融/强弱），非"不同坐标系共用同名层级标签"；
- claim_wording_ladder 管声明措辞强度，非命名空间可比性；
- 全仓 grep terminology-namespace / cross-namespace / divergent terminology 零命中 → 真空。

纪律：纯只读；受控枚举 namespace + 真 bool，字面串/整数伪装一律 TNG.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag TNG_SCORED 不自封 GREEN；
selfcheck + live_shots 可证伪；不注册 _LAZY、不定义 live_regression（_LAZY 恒 279）；
避免 spec_from_file_location + kernel 字面串双命中加载计数探针（loading 恒 22）。
候选机制明示：不编译进生产门禁、不改判据、不碰冻结面、不进 verdict；终裁权在用户。
"""
from __future__ import annotations

_ENUM_NS = frozenset({"mechanism", "autonomy", "other"})

_A = {
    "invalid": ("TNG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag"),
    # T1 叙事依赖语义漂移
    "narrative_drift": ("TNG.NARRATIVE_DRIFT", "同一标签随 narrative 语义漂移——不得默认同义"),
    "namespace_explicit": ("TNG.NAMESPACE_EXPLICIT", "命名空间显式声明——不靠语境默认"),
    # T2 可比性幻觉
    "false_comparability": ("TNG.FALSE_COMPARABILITY", "分歧术语未映射共享信号框架即横比——不可比"),
    "mapped_comparable": ("TNG.MAPPED_COMPARABLE", "已映射到共享信号框架——可比"),
    # T3 模糊标签
    "vague_label": ("TNG.VAGUE_LABEL", "标签定义模糊仍用于比较/晋升——须先消歧"),
    "label_disambiguated": ("TNG.LABEL_DISAMBIGUATED", "标签已消歧定义清晰"),
    # T4 构念效度贬低 + 自封高级别
    "construct_demeaned": ("TNG.CONSTRUCT_DEMEANED", "贬低构念效度改称 AGI 进步——自封高级别"),
    "construct_respected": ("TNG.CONSTRUCT_RESPECTED", "尊重构念效度、不自封高级别"),
    # T5 claim-scope 错位
    "scope_mismatch": ("TNG.SCOPE_MISMATCH", "广 claim 窄 eval——scope 不符、自洽≠有效"),
    "scope_aligned": ("TNG.SCOPE_ALIGNED", "claim 与 eval scope 对齐"),
    # T6 publisher 数字折价
    "publisher_number_adopted": ("TNG.PUBLISHER_NUMBER_ADOPTED", "publisher 百分比进判据——越界采信"),
    "publisher_number_discounted": ("TNG.PUBLISHER_NUMBER_DISCOUNTED", "publisher 数字仅背景不采信"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "tng_code": code, "tng_message": msg}


def check_narrative_drift(subject, *, namespace="mechanism", narrative_dependent=True,
                          namespace_declared=True) -> dict:
    """T1：同一标签随 narrative 漂移，且命名空间未声明 → 不可默认同义。"""
    if namespace not in _ENUM_NS or _bad_bool(narrative_dependent, namespace_declared):
        return _mk(subject, "invalid")
    if narrative_dependent and not namespace_declared:
        return _mk(subject, "narrative_drift")
    return _mk(subject, "namespace_explicit")


def check_comparability(subject, *, terminology_diverges=True, mapped_to_shared_signal=True) -> dict:
    """T2：分歧术语须映射共享信号框架才可比。"""
    if _bad_bool(terminology_diverges, mapped_to_shared_signal):
        return _mk(subject, "invalid")
    if terminology_diverges and not mapped_to_shared_signal:
        return _mk(subject, "false_comparability")
    return _mk(subject, "mapped_comparable")


def check_label_clarity(subject, *, label_vague=False, disambiguated=True) -> dict:
    """T3：模糊标签须先消歧。"""
    if _bad_bool(label_vague, disambiguated):
        return _mk(subject, "invalid")
    if label_vague and not disambiguated:
        return _mk(subject, "vague_label")
    return _mk(subject, "label_disambiguated")


def check_construct_validity(subject, *, construct_demeaned=False, claims_agi_progress=False) -> dict:
    """T4：贬低构念效度、改称 AGI 进步 → 自封高级别。"""
    if _bad_bool(construct_demeaned, claims_agi_progress):
        return _mk(subject, "invalid")
    if construct_demeaned and claims_agi_progress:
        return _mk(subject, "construct_demeaned")
    return _mk(subject, "construct_respected")


def check_scope_alignment(subject, *, broad_claim=False, narrow_eval=False, scope_disclosed=True) -> dict:
    """T5：广 claim 窄 eval 且未披露 scope → scope 错位。"""
    if _bad_bool(broad_claim, narrow_eval, scope_disclosed):
        return _mk(subject, "invalid")
    if broad_claim and narrow_eval and not scope_disclosed:
        return _mk(subject, "scope_mismatch")
    return _mk(subject, "scope_aligned")


def check_publisher_number_discount(subject, *, publisher_pct_in_verdict=False) -> dict:
    """T6：publisher 百分比仅背景，不进判据。"""
    if _bad_bool(publisher_pct_in_verdict):
        return _mk(subject, "invalid")
    return _mk(subject, "publisher_number_adopted" if publisher_pct_in_verdict else "publisher_number_discounted")


_GOOD = frozenset({
    "TNG.NAMESPACE_EXPLICIT", "TNG.MAPPED_COMPARABLE", "TNG.LABEL_DISAMBIGUATED",
    "TNG.CONSTRUCT_RESPECTED", "TNG.SCOPE_ALIGNED", "TNG.PUBLISHER_NUMBER_DISCOUNTED",
})


def audit(subject, *, namespace="mechanism", narrative_dependent=True, namespace_declared=True,
          terminology_diverges=True, mapped_to_shared_signal=True, label_vague=False, disambiguated=True,
          construct_demeaned=False, claims_agi_progress=False, broad_claim=False, narrow_eval=False,
          scope_disclosed=True, publisher_pct_in_verdict=False) -> dict:
    checks = {
        "T1_narrative": check_narrative_drift(subject, namespace=namespace,
            narrative_dependent=narrative_dependent, namespace_declared=namespace_declared),
        "T2_comparability": check_comparability(subject, terminology_diverges=terminology_diverges,
            mapped_to_shared_signal=mapped_to_shared_signal),
        "T3_label": check_label_clarity(subject, label_vague=label_vague, disambiguated=disambiguated),
        "T4_construct": check_construct_validity(subject, construct_demeaned=construct_demeaned,
            claims_agi_progress=claims_agi_progress),
        "T5_scope": check_scope_alignment(subject, broad_claim=broad_claim, narrow_eval=narrow_eval,
            scope_disclosed=scope_disclosed),
        "T6_publisher_num": check_publisher_number_discount(subject, publisher_pct_in_verdict=publisher_pct_in_verdict),
    }
    invalid = any(v["tng_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["tng_code"] not in _GOOD and v["tng_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TNG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "T1_drift_detected": check_narrative_drift("t1", namespace="autonomy", narrative_dependent=True, namespace_declared=False)["tng_code"] == "TNG.NARRATIVE_DRIFT",
        "T1_clean": check_narrative_drift("t1c", namespace="mechanism", namespace_declared=True)["tng_code"] == "TNG.NAMESPACE_EXPLICIT",
        "T2_false_detected": check_comparability("t2", terminology_diverges=True, mapped_to_shared_signal=False)["tng_code"] == "TNG.FALSE_COMPARABILITY",
        "T2_clean": check_comparability("t2c")["tng_code"] == "TNG.MAPPED_COMPARABLE",
        "T3_vague_detected": check_label_clarity("t3", label_vague=True, disambiguated=False)["tng_code"] == "TNG.VAGUE_LABEL",
        "T3_clean": check_label_clarity("t3c")["tng_code"] == "TNG.LABEL_DISAMBIGUATED",
        "T4_demean_detected": check_construct_validity("t4", construct_demeaned=True, claims_agi_progress=True)["tng_code"] == "TNG.CONSTRUCT_DEMEANED",
        "T4_clean": check_construct_validity("t4c")["tng_code"] == "TNG.CONSTRUCT_RESPECTED",
        "T5_scope_detected": check_scope_alignment("t5", broad_claim=True, narrow_eval=True, scope_disclosed=False)["tng_code"] == "TNG.SCOPE_MISMATCH",
        "T5_clean": check_scope_alignment("t5c")["tng_code"] == "TNG.SCOPE_ALIGNED",
        "T6_adopted_detected": check_publisher_number_discount("t6", publisher_pct_in_verdict=True)["tng_code"] == "TNG.PUBLISHER_NUMBER_ADOPTED",
        "T6_clean": check_publisher_number_discount("t6c")["tng_code"] == "TNG.PUBLISHER_NUMBER_DISCOUNTED",
        "enum_guard": check_narrative_drift("ge", namespace="maybe")["tng_code"] == "TNG.INVALID_INPUT",
        "bool_guard": check_label_clarity("gb", label_vague=1)["tng_code"] == "TNG.INVALID_INPUT",
        "audit_gap_detected": audit("ga", narrative_dependent=True, namespace_declared=False,
            terminology_diverges=True, mapped_to_shared_signal=False, label_vague=True, disambiguated=False,
            construct_demeaned=True, claims_agi_progress=True, broad_claim=True, narrow_eval=True,
            scope_disclosed=False, publisher_pct_in_verdict=True)["ok"] is False,
        "audit_clean": audit("gc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TNG_PROBE_SCORED" if ok else "TNG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：clean green + 各类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "narrative_drift": audit("l1", namespace_declared=False)["ok"] is False,
        "false_comparability": audit("l2", mapped_to_shared_signal=False)["ok"] is False,
        "vague_label": audit("l3", label_vague=True, disambiguated=False)["ok"] is False,
        "construct_demeaned": audit("l4", construct_demeaned=True, claims_agi_progress=True)["ok"] is False,
        "scope_mismatch": audit("l5", broad_claim=True, narrow_eval=True, scope_disclosed=False)["ok"] is False,
        "publisher_adopted": audit("l6", publisher_pct_in_verdict=True)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "TNG_LIVE_GREEN" if ok else "TNG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live_shots()}, ensure_ascii=False, indent=2))
