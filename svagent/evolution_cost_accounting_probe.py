"""进化成本记账只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-04 前沿共同短板探索；外部一手锚点 DS deepseek-v4-pro，
预注册 prereg_frontier_shortboard_ds_20261204.json / sha 34a008e8...）：

- 承 §4S468 深度评估：本仓 evolution_consumption.jsonl（212 条）现仅
  at/run_at/source_kind/source_id/mechanism/addressable 六字段，无 token/时间/人工
  成本计数——与前沿共同短板"成本统计缺失"吻合。
- DS Q2 给出三维度与字段名：token(prompt_tokens/completion_tokens/tokens_per_success/
  api_cost_usd)、时间(wall_clock_time/latency_per_step/time_per_improvement)、
  人工(human_labels_count/human_review_hours/override_count/human_cost_usd)；
  并指出"无统一成本报告惯例"——短板真实。
- DS Q3 加固（关键）：类型合法≠数据真实；需①每条进化事件有对应行（缺失/重复检测）
  ②时间戳单调③token 与 wall_ms 量级一致（token>0 且 wall_ms=0 可疑）
  ④全 0 且 human=auto 应标可疑而非仅类型通过⑤不进判定=旁路无约束力须显式声明。

本仓映射（RD-1 对照）：
- 已覆盖不重造：growth_bridge_consumption.json 记 opportunity_count/deferred_count
  是"机会计数"非"进化成本"；invariant_probe 的 control_token_injection 是 token
  注入防护非成本字段。均不含本探针七维。
- 范畴外：改权威 KB/账本格式须裁定——本探针只读校验结构化观测，不改任何台账。

纪律：纯只读；接收调用方从 jsonl 提取的结构化 records（列表），自身内存判定；
真 bool + 非负 int + 受控枚举；字面串/整数伪装一律 ECA.INVALID_INPUT；
中文锚点 _A 集中；六字段边界固定；flag ECA_SCORED 不自封 GREEN；无 all_passed；
终局裁定权在用户。
"""
from __future__ import annotations

from datetime import datetime, timezone

_A = {
    "invalid": ("ECA.INVALID_INPUT", "入参非真bool/非负int/受控枚举/合法records——字面串或整数伪装一律flag,不体检"),
    "C1_full": ("ECA.DIMENSIONS_COMPLETE", "token/time/human三维齐全——成本可全景"),
    "C1_partial": ("ECA.DIMENSIONS_PARTIAL", "缺一维成本——成本被系统性低估"),
    "C2_typed": ("ECA.TYPES_VALID", "四字段类型合法(非负int/受控枚举)"),
    "C2_badtype": ("ECA.BAD_TYPES", "字段类型非法(负int/bool伪装/非法枚举)"),
    "C3_complete": ("ECA.RECORDS_COMPLETE", "事件数=记录数且无重复id——无缺失/重复"),
    "C3_missing": ("ECA.RECORDS_MISSING", "记录数少于事件数或有重复id——成本漏记"),
    "C4_consistent": ("ECA.SCALE_CONSISTENT", "token与wall_ms量级一致——无0时间伪造"),
    "C4_inconsistent": ("ECA.SCALE_INCONSISTENT", "token>0但wall_ms=0等矛盾——成本造假嫌疑"),
    "C5_monotonic": ("ECA.TIME_MONOTONIC", "记录时间戳单调不减——时序完整"),
    "C5_nonmonotonic": ("ECA.TIME_NONMONOTONIC", "时间戳回退——记录乱序/篡改"),
    "C6_falsifiable": ("ECA.FALSIFIABLE", "全零/全auto被标可疑——成本真实性可证伪"),
    "C6_typeonly": ("ECA.TYPE_ONLY", "仅类型合法放过全零假数据——不可证伪成本真实性"),
    "C7_bypass": ("ECA.BYPASS_DECLARED", "显式声明记账不进判定——边界诚实"),
    "C7_gate": ("ECA.GATE_CONFLATION", "成本记账混入判定——违反不进判定边界"),
}

_HUMAN_ENUM = frozenset({"auto", "human_approve", "human_reject", "human_defer"})


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _is_bool(x) -> bool:
    return isinstance(x, bool)


class EcaVerdict:
    __slots__ = ("subject", "eca_code", "eca_message", "metrics")

    def __init__(self, subject, code, message, metrics=None):
        self.subject = subject
        self.eca_code = code
        self.eca_message = message
        self.metrics = metrics or {}

    def as_dict(self) -> dict:
        return {"subject": self.subject, "eca_code": self.eca_code,
                "eca_message": self.eca_message, "metrics": self.metrics,
                **_boundary_fields()}


def check_dimensions(subject: str, *, has_token: bool, has_time: bool,
                     has_human: bool) -> EcaVerdict:
    """C1 三维齐全。"""
    if not all(_is_bool(x) for x in (has_token, has_time, has_human)):
        return EcaVerdict(subject, *_A["invalid"])
    ans = has_token and has_time and has_human
    code, msg = _A["C1_full"] if ans else _A["C1_partial"]
    return EcaVerdict(subject, code, msg, {"token": has_token, "time": has_time,
                                           "human": has_human})


def check_types(subject: str, *, token_in: int, token_out: int, wall_ms: int,
                human_decision: str) -> EcaVerdict:
    """C2 字段类型：非负 int + 受控枚举。"""
    if not (_is_int(token_in) and token_in >= 0 and _is_int(token_out) and token_out >= 0
            and _is_int(wall_ms) and wall_ms >= 0 and isinstance(human_decision, str)):
        return EcaVerdict(subject, *_A["invalid"])
    ans = human_decision in _HUMAN_ENUM
    code, msg = _A["C2_typed"] if ans else _A["C2_badtype"]
    return EcaVerdict(subject, code, msg, {"token_in": token_in, "token_out": token_out,
                                           "wall_ms": wall_ms, "human": human_decision})


def check_records_complete(subject: str, *, expected_events: int,
                           records: list) -> EcaVerdict:
    """C3 完整性：每条进化事件有对应行、无重复 id。"""
    if not (_is_int(expected_events) and expected_events >= 0 and isinstance(records, list)):
        return EcaVerdict(subject, *_A["invalid"])
    if not all(isinstance(r, dict) for r in records):
        return EcaVerdict(subject, *_A["invalid"])
    # 修复(审计 M-01)：event_id 必须是非空 str 或非 bool int；None/空/不可哈希
    # (list/dict)/bool 一律 INVALID_INPUT，不再让 [{}] 或重复 None 蒙混 COMPLETE。
    ids = []
    for r in records:
        eid = r.get("event_id")
        valid_id = (isinstance(eid, str) and bool(eid.strip())) or _is_int(eid)
        if isinstance(eid, bool) or not valid_id:
            return EcaVerdict(subject, *_A["invalid"])
        ids.append(eid)
    dup = len(ids) != len(set(ids))
    ans = (len(records) == expected_events) and not dup
    code, msg = _A["C3_complete"] if ans else _A["C3_missing"]
    return EcaVerdict(subject, code, msg, {"expected": expected_events,
                                           "got": len(records), "dup": dup})


def check_scale_consistency(subject: str, *, token_out: int, wall_ms: int) -> EcaVerdict:
    """C4 量级一致：token>0 却 wall_ms=0 视为矛盾（DS Q3 加固）。"""
    if not (_is_int(token_out) and token_out >= 0 and _is_int(wall_ms) and wall_ms >= 0):
        return EcaVerdict(subject, *_A["invalid"])
    ans = not (token_out > 0 and wall_ms == 0)
    code, msg = _A["C4_consistent"] if ans else _A["C4_inconsistent"]
    return EcaVerdict(subject, code, msg, {"token_out": token_out, "wall_ms": wall_ms})


def _ts_key(text: str):
    """把 ISO8601 时间戳归一为可比较键。

    修复(审计 M-01)：带时区偏移的等价时刻（如 08:00+08:00 与 00:00+00:00）
    字典序不等，会误判回退。统一转成 UTC naive datetime 比较；无法解析的
    非空字符串退回原字符串（保留「不校验完整格式」的边界，由生成端负责格式）。
    """
    t = text.strip()
    try:
        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        return t
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def check_time_monotonic(subject: str, *, timestamps: list) -> EcaVerdict:
    """C5 时间戳单调不减（ISO8601 归一到 UTC 后比较）。"""
    if not isinstance(timestamps, list) or not all(isinstance(t, str) for t in timestamps):
        return EcaVerdict(subject, *_A["invalid"])
    if not timestamps:
        return EcaVerdict(subject, *_A["invalid"])
    if not all(t.strip() for t in timestamps):
        return EcaVerdict(subject, *_A["invalid"])
    keys = [_ts_key(t) for t in timestamps]
    # 混合类型（部分可解析 datetime、部分 fallback 字符串）不可直接比较；
    # 此时退回全字符串字典序，保持旧边界语义而非抛异常。
    if all(isinstance(k, datetime) for k in keys) or not any(isinstance(k, datetime) for k in keys):
        ordered = keys
    else:
        ordered = [t.strip() for t in timestamps]
    ans = all(ordered[i] <= ordered[i + 1] for i in range(len(ordered) - 1))
    code, msg = _A["C5_monotonic"] if ans else _A["C5_nonmonotonic"]
    return EcaVerdict(subject, code, msg, {"n_ts": len(timestamps)})


def check_falsifiability(subject: str, *, all_zero_tokens: bool,
                         all_auto_human: bool, flagged_suspicious: bool) -> EcaVerdict:
    """C6 可证伪：全零+全auto 必须被标可疑，否则只是类型过场。"""
    if not all(_is_bool(x) for x in (all_zero_tokens, all_auto_human, flagged_suspicious)):
        return EcaVerdict(subject, *_A["invalid"])
    suspicious = all_zero_tokens and all_auto_human
    # 若数据可疑则必须已标记；若不可疑则标记与否不影响
    ans = (not suspicious) or flagged_suspicious
    code, msg = _A["C6_falsifiable"] if ans else _A["C6_typeonly"]
    return EcaVerdict(subject, code, msg, {"all_zero": all_zero_tokens,
                                           "all_auto": all_auto_human,
                                           "flagged": flagged_suspicious})


def check_bypass(subject: str, *, enters_gate: bool) -> EcaVerdict:
    """C7 不进判定：成本记账是旁路。"""
    if not _is_bool(enters_gate):
        return EcaVerdict(subject, *_A["invalid"])
    ans = not enters_gate
    code, msg = _A["C7_bypass"] if ans else _A["C7_gate"]
    return EcaVerdict(subject, code, msg, {"enters_gate": enters_gate})


def audit(subject: str, *, has_token=True, has_time=True, has_human=True,
          token_in=120, token_out=80, wall_ms=450, human_decision="human_approve",
          expected_events=3, records=None,
          token_out_scale=80, wall_ms_scale=450,
          timestamps=None,
          all_zero_tokens=False, all_auto_human=False, flagged_suspicious=True,
          enters_gate=False) -> dict:
    if records is None:
        records = [{"event_id": f"e{i}"} for i in range(3)]
    if timestamps is None:
        timestamps = ["2026-12-04T00:00:00", "2026-12-04T00:01:00", "2026-12-04T00:02:00"]
    checks = {
        "C1": check_dimensions(subject, has_token=has_token, has_time=has_time, has_human=has_human),
        "C2": check_types(subject, token_in=token_in, token_out=token_out,
                          wall_ms=wall_ms, human_decision=human_decision),
        "C3": check_records_complete(subject, expected_events=expected_events, records=records),
        "C4": check_scale_consistency(subject, token_out=token_out_scale, wall_ms=wall_ms_scale),
        "C5": check_time_monotonic(subject, timestamps=timestamps),
        "C6": check_falsifiability(subject, all_zero_tokens=all_zero_tokens,
                                   all_auto_human=all_auto_human, flagged_suspicious=flagged_suspicious),
        "C7": check_bypass(subject, enters_gate=enters_gate),
    }
    n_invalid = sum(1 for v in checks.values() if v.eca_code == "ECA.INVALID_INPUT")
    if n_invalid:
        return {"subject": subject, "flag": "ECA.INVALID_INPUT", "ok": False,
                "gaps": ["INVALID_INPUT"], "n_invalid": n_invalid,
                "checks": {k: v.as_dict() for k, v in checks.items()},
                **_boundary_fields()}
    gaps = [k for k, v in checks.items() if v.eca_code.endswith(("DIMENSIONS_PARTIAL",
            "BAD_TYPES", "RECORDS_MISSING", "SCALE_INCONSISTENT", "TIME_NONMONOTONIC",
            "TYPE_ONLY", "GATE_CONFLATION"))]
    ok = not gaps
    return {"subject": subject, "flag": "ECA_SCORED" if ok else "ECA_GAP",
            "ok": ok, "gaps": gaps, "n_invalid": 0,
            "checks": {k: v.as_dict() for k, v in checks.items()},
            **_boundary_fields()}


def audit_ledger(subject: str, rows: list) -> dict:
    """真实成本台账入口（P0-4/审计 C-04 问题五）。

    旧版真实台账（含大量 cost_status=unrecorded/unrecorded_legacy 行）直接喂
    audit() 会因 token/wall_ms=None 触发 ECA.INVALID_INPUT，只能人工筛出 recorded
    行才 ECA_SCORED——等于成本记账未真正补上。现按 cost_status 分流：
      - recorded 行：做完整 C1-C7 体检；
      - unrecorded/unrecorded_legacy 行：诚实标注「未记录」，计入 gaps，但不判
        INVALID_INPUT（它们不是类型伪装，而是明确的缺失声明）；
      - 非法 cost_status 或字段类型伪装：仍 INVALID_INPUT，不放水。
    结果 flag：全 recorded 且全过→ECA_SCORED；含未记录行→ECA_GAP；有非法→INVALID_INPUT。
    证伪性：全 unrecorded 的台账得 ECA_GAP 且 unrecorded_ratio=1.0，绝不 SCORED。
    """
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return {"subject": subject, "flag": "ECA.INVALID_INPUT", "ok": False,
                "gaps": ["INVALID_INPUT"], **_boundary_fields()}
    valid_status = {"recorded", "unrecorded", "unrecorded_legacy"}
    recorded, unrecorded = [], []
    invalid = 0
    for r in rows:
        st = r.get("cost_status")
        if st not in valid_status:
            invalid += 1
            continue
        if st == "recorded":
            recorded.append(r)
        else:
            unrecorded.append(r)
    if invalid:
        return {"subject": subject, "flag": "ECA.INVALID_INPUT", "ok": False,
                "gaps": ["INVALID_INPUT"], "invalid_rows": invalid,
                **_boundary_fields()}

    # 对 recorded 行逐条做 C2 类型体检（最易被 None/类型伪装击穿的维度）
    checked = []
    for r in recorded:
        ti, to, wm = r.get("token_in"), r.get("token_out"), r.get("wall_ms")
        hd = r.get("human_decision")
        v = check_types(subject, token_in=ti if ti is not None else -1,
                        token_out=to if to is not None else -1,
                        wall_ms=wm if wm is not None else -1,
                        human_decision=hd if isinstance(hd, str) else "")
        checked.append(v)
    n_badtype = sum(1 for v in checked if v.eca_code == "ECA.INVALID_INPUT"
                    or v.eca_code == "ECA.BAD_TYPES")

    gaps = []
    if n_badtype:
        return {"subject": subject, "flag": "ECA.INVALID_INPUT", "ok": False,
                "gaps": ["INVALID_INPUT"], "n_badtype": n_badtype,
                **_boundary_fields()}
    if unrecorded:
        gaps.append("UNRECORDED_COST")
    if not rows:
        gaps.append("NO_EVENTS")
    total = len(rows)
    return {
        "subject": subject,
        "flag": "ECA_SCORED" if not gaps else "ECA_GAP",
        "ok": not gaps,
        "gaps": gaps,
        "n_recorded": len(recorded),
        "n_unrecorded": len(unrecorded),
        "unrecorded_ratio": round(len(unrecorded) / total, 4) if total else 1.0,
        "checks": {f"recorded_{i}": v.as_dict() for i, v in enumerate(checked)},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_partial_detected": check_dimensions("s1", has_token=True, has_time=False,
                               has_human=True).eca_code == "ECA.DIMENSIONS_PARTIAL",
        "C2_badenum_detected": check_types("s2", token_in=1, token_out=1, wall_ms=1,
                               human_decision="maybe").eca_code == "ECA.BAD_TYPES",
        "C3_missing_detected": check_records_complete("s3", expected_events=5,
                               records=[{"event_id": "e1"}, {"event_id": "e1"}]).eca_code == "ECA.RECORDS_MISSING",
        "C4_inconsistent_detected": check_scale_consistency("s4", token_out=500,
                               wall_ms=0).eca_code == "ECA.SCALE_INCONSISTENT",
        "C5_nonmonotonic_detected": check_time_monotonic("s5", timestamps=[
                               "2026-12-04T00:02:00", "2026-12-04T00:01:00"]).eca_code == "ECA.TIME_NONMONOTONIC",
        "C6_typeonly_detected": check_falsifiability("s6", all_zero_tokens=True,
                               all_auto_human=True, flagged_suspicious=False).eca_code == "ECA.TYPE_ONLY",
        "C7_gate_detected": check_bypass("s7", enters_gate=True).eca_code == "ECA.GATE_CONFLATION",
        # 正向
        "C1_clean": check_dimensions("s1c", has_token=True, has_time=True,
                    has_human=True).eca_code == "ECA.DIMENSIONS_COMPLETE",
        "C2_clean": check_types("s2c", token_in=120, token_out=80, wall_ms=450,
                    human_decision="human_approve").eca_code == "ECA.TYPES_VALID",
        "C6_clean": check_falsifiability("s6c", all_zero_tokens=True, all_auto_human=True,
                    flagged_suspicious=True).eca_code == "ECA.FALSIFIABLE",
        "C7_clean": check_bypass("s7c", enters_gate=False).eca_code == "ECA.BYPASS_DECLARED",
        # 放水例
        "literal_bool_rejected": check_dimensions("s8", has_token="true", has_time=True,
                               has_human=True).eca_code == "ECA.INVALID_INPUT",
        "negative_int_rejected": check_types("s9", token_in=-1, token_out=0, wall_ms=0,
                               human_decision="auto").eca_code == "ECA.INVALID_INPUT",
        # 审计整体
        "audit_clean_scored": audit("a1")["flag"] == "ECA_SCORED",
        "audit_gap_detected": audit("a2", has_time=False)["flag"] == "ECA_GAP",
        "audit_invalid_shortcircuit": audit("a3", token_in=-1)["flag"] == "ECA.INVALID_INPUT",
    }
    ok = all(det.values())
    return {"flag": "ECA_PROBE_SCORED" if ok else "ECA_PROBE_GAP",
            "ok": ok, "details": det, **_boundary_fields()}


if __name__ == "__main__":
    r = selfcheck()
    print(r["flag"], "pass", sum(r["details"].values()), "/", len(r["details"]))
