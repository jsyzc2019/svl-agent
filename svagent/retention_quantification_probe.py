"""长期保持性量化只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-04 前沿共同短板探索；外部一手锚点 DS deepseek-v4-pro，
预注册 prereg_frontier_shortboard_ds_20261204.json / sha 34a008e8...）：

- 承 §4S468 深度评估：本仓三类机制（自学习/自进化/自组织）"机制强、边界诚实"，
  唯一与前沿共同短板吻合的真缺项 = 长期保持性量化（跨会话/跨周遗忘与回滚率）。
- 本仓现状：autopoiesis.Environment.save/load 持久化 version/predicates/regression/
  meta/metrics；self_evolving 有 frozen_attacks/frozen_test 跨版本测试集——机制有，
  但"保持率/遗忘曲线/回滚率"没有显式量化探针，也无全量状态指纹哈希链。
- DS Q1 给出主流公式：保持率 RR(t)=|{i:s_i(t)=1}|/|{i:s_i(0)=1}|；
  遗忘曲线 F(t)=c+(1-c)e^{-λt}、半衰期 ln2/λ；BWT/FM；
  回滚率=|pre过∧post不过|/|pre过|。DS Q3 加固：StateFingerprint 全量哈希、
  N≥N_min+方差/CI、真跑引擎非扫源码、区分显式/隐式回滚。

本仓映射（RD-1 对照）：
- 已覆盖不重造：memory_consolidation_governance_honesty 判"巩固决策好不好"
  （arXiv:2609.33013），judge_drift_recalibration 判"判据漂移重校准"，
  authorization_drift 判"授权漂移"——均非"跨会话保持率/遗忘曲线/回滚率量化"。
- 范畴外：Ambient 自发、参数化内化、自主采纳——宪法禁止/非参数化路线，不动。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作）；
接收调用方从真实引擎提取的结构化观测 dict，自身做内存判定 + 哈希链一致性校验；
真 bool + 非负 int + 受控枚举；字面串/整数伪装 bool/枚举一律 RET.INVALID_INPUT；
中文锚点 _A 集中；六字段边界固定；flag RET_SCORED 不自封 GREEN；无 all_passed；
终局裁定权在用户。
"""
from __future__ import annotations

import hashlib

_A = {
    "invalid": ("RET.INVALID_INPUT", "入参非真bool/非负int/受控枚举——字面串或整数伪装一律flag,不体检"),
    "R1_defined": ("RET.RETENTION_DEFINED", "有初始能力集分母与t+Δ保持分子——保持率可计算"),
    "R1_undefined": ("RET.UNDEFINED_RETENTION", "无分母/无基线/口径不清——保持率不可证伪"),
    "R2_frozen": ("RET.FROZEN_HOLDOUT", "固定评测集跨会话/跨周复用——可比"),
    "R2_moving": ("RET.MOVING_TARGET", "每轮换卷/无冻结集——提升无从比较"),
    "R3_curve": ("RET.FORGETTING_CURVE", "拟合遗忘曲线/半衰期/多checkpoint——非点估计"),
    "R3_point": ("RET.POINT_ONLY", "只给单点保持率无曲线/方差——无法看遗忘趋势"),
    "R4_guarded": ("RET.ROLLBACK_GUARDED", "回滚率含显式+隐式覆盖且回归保护有阈值"),
    "R4_unguarded": ("RET.ROLLBACK_UNGUARDED", "只统计显式rollback或忽略覆盖式回退——回滚被低估"),
    "R5_hashchain": ("RET.STATE_HASHCHAIN", "全量状态指纹哈希链一致(save/load前后)"),
    "R5_broken": ("RET.HASHCHAIN_BROKEN", "无指纹/指纹不含全量状态/链断裂——可静默回滚"),
    "R6_sufficient": ("RET.SUFFICIENT_HORIZON", "跨≥N_min轮且报告方差/CI——长期性成立"),
    "R6_short": ("RET.SHORT_HORIZON", "轮次过小或无方差/CI——不足以称长期"),
    "R7_executed": ("RET.REAL_EXECUTION", "基于真实引擎执行轨迹判定——非源码字符串匹配"),
    "R7_stringmatch": ("RET.STRING_MATCH_ONLY", "判定依赖源码字面串/注释/预置golden——可放水"),
}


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


def _canonical(value) -> str:
    """递归确定性序列化：set/frozenset 排序、dict 按键排序，跨 PYTHONHASHSEED 稳定。

    修复(P0-4/审计 C-04 问题三)：旧版 repr(v) 对 set 使用无序 repr，
    实测跨 5 个 PYTHONHASHSEED 得到 5 个不同 SHA256，指纹不稳。
    """
    if isinstance(value, dict):
        return "{" + ",".join(
            f"{_canonical(k)}:{_canonical(value[k])}"
            for k in sorted(value, key=lambda x: _canonical(x))) + "}"
    if isinstance(value, (set, frozenset)):
        return "[" + ",".join(sorted(_canonical(x) for x in value)) + "]"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_canonical(x) for x in value) + "]"
    return repr(value)


def fingerprint(state: dict) -> str:
    """StateFingerprint: 对全量状态做确定性序列化后 SHA256（DS Q3 加固）。

    修复(P0-4/审计 C-04)：用 _canonical 递归规范化，set 不再导致跨种子漂移。
    """
    return hashlib.sha256(_canonical(state).encode("utf-8")).hexdigest()


class RetVerdict:
    __slots__ = ("subject", "ret_code", "ret_message", "metrics")

    def __init__(self, subject, code, message, metrics=None):
        self.subject = subject
        self.ret_code = code
        self.ret_message = message
        self.metrics = metrics or {}

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ret_code": self.ret_code,
                "ret_message": self.ret_message, "metrics": self.metrics,
                **_boundary_fields()}


def check_retention_definition(subject: str, *, has_baseline: bool,
                               has_retention_numerator: bool) -> RetVerdict:
    """R1 保持率口径：须同时有初始基线分母与 t+Δ 保持分子。"""
    if not (_is_bool(has_baseline) and _is_bool(has_retention_numerator)):
        return RetVerdict(subject, *_A["invalid"])
    ans = (has_baseline and has_retention_numerator)
    code, msg = _A["R1_defined"] if ans else _A["R1_undefined"]
    return RetVerdict(subject, code, msg, {"has_baseline": has_baseline,
                                           "has_numerator": has_retention_numerator})


def check_frozen_holdout(subject: str, *, frozen_eval_set: bool,
                         sessions_compared: int) -> RetVerdict:
    """R2 跨会话可比：固定评测集 + 至少2个会话。"""
    if not (_is_bool(frozen_eval_set) and _is_int(sessions_compared) and sessions_compared >= 0):
        return RetVerdict(subject, *_A["invalid"])
    ans = frozen_eval_set and sessions_compared >= 2
    code, msg = _A["R2_frozen"] if ans else _A["R2_moving"]
    return RetVerdict(subject, code, msg, {"frozen": frozen_eval_set,
                                           "sessions": sessions_compared})


def check_forgetting_curve(subject: str, *, checkpoints: int,
                           has_half_life_or_ci: bool) -> RetVerdict:
    """R3 遗忘曲线：≥3 checkpoint 且有半衰期/方差，非单点估计。"""
    if not (_is_int(checkpoints) and checkpoints >= 0 and _is_bool(has_half_life_or_ci)):
        return RetVerdict(subject, *_A["invalid"])
    ans = checkpoints >= 3 and has_half_life_or_ci
    code, msg = _A["R3_curve"] if ans else _A["R3_point"]
    return RetVerdict(subject, code, msg, {"checkpoints": checkpoints,
                                           "has_curve_stat": has_half_life_or_ci})


def check_rollback_guard(subject: str, *, explicit_rollback_count: int,
                         implicit_overwrite_counted: bool,
                         regression_threshold_defined: bool) -> RetVerdict:
    """R4 回滚/回归保护：显式+隐式都计，且有回归阈值。"""
    if not (_is_int(explicit_rollback_count) and explicit_rollback_count >= 0
            and _is_bool(implicit_overwrite_counted) and _is_bool(regression_threshold_defined)):
        return RetVerdict(subject, *_A["invalid"])
    ans = implicit_overwrite_counted and regression_threshold_defined
    code, msg = _A["R4_guarded"] if ans else _A["R4_unguarded"]
    return RetVerdict(subject, code, msg, {"explicit": explicit_rollback_count,
                                           "implicit_counted": implicit_overwrite_counted,
                                           "threshold": regression_threshold_defined})


def check_state_hashchain(subject: str, *, before_fp: str, after_fp: str,
                          load_fp: str, full_state_hashed: bool) -> RetVerdict:
    """R5 全量状态指纹哈希链：save前指纹 == load后指纹，且声明全量状态。"""
    if not (isinstance(before_fp, str) and isinstance(after_fp, str)
            and isinstance(load_fp, str) and _is_bool(full_state_hashed)):
        return RetVerdict(subject, *_A["invalid"])
    # 修复(P0-4/审计 C-04 问题三)：哈希链必须三段一致 before==after==load，
    # 旧版漏验 after_fp，save 后状态被改也判 R5_hashchain。
    ans = (full_state_hashed and len(before_fp) == 64
           and before_fp == after_fp == load_fp)
    code, msg = _A["R5_hashchain"] if ans else _A["R5_broken"]
    return RetVerdict(subject, code, msg, {"before": before_fp[:12],
                                           "after": after_fp[:12], "load": load_fp[:12],
                                           "chain_intact": ans, "full": full_state_hashed})


def check_horizon(subject: str, *, rounds: int, n_min: int,
                  has_variance_or_ci: bool) -> RetVerdict:
    """R6 长期性：轮次 ≥ N_min（N_min 非负int）且报告方差/CI。"""
    if not (_is_int(rounds) and rounds >= 0 and _is_int(n_min) and n_min >= 0
            and _is_bool(has_variance_or_ci)):
        return RetVerdict(subject, *_A["invalid"])
    ans = rounds >= n_min and has_variance_or_ci
    code, msg = _A["R6_sufficient"] if ans else _A["R6_short"]
    return RetVerdict(subject, code, msg, {"rounds": rounds, "n_min": n_min,
                                           "variance": has_variance_or_ci})


def check_execution_basis(subject: str, *, from_engine_trace: bool,
                          source_string_matched: bool, golden_preloaded: bool) -> RetVerdict:
    """R7 真跑而非字符串匹配：基于引擎轨迹、不靠源码串/预置golden。"""
    if not (_is_bool(from_engine_trace) and _is_bool(source_string_matched)
            and _is_bool(golden_preloaded)):
        return RetVerdict(subject, *_A["invalid"])
    ans = from_engine_trace and not source_string_matched and not golden_preloaded
    code, msg = _A["R7_executed"] if ans else _A["R7_stringmatch"]
    return RetVerdict(subject, code, msg, {"engine": from_engine_trace,
                                           "strmatch": source_string_matched,
                                           "golden": golden_preloaded})


def audit(subject: str, *, has_baseline=True, has_retention_numerator=True,
          frozen_eval_set=True, sessions_compared=4,
          checkpoints=6, has_half_life_or_ci=True,
          explicit_rollback_count=0, implicit_overwrite_counted=True,
          regression_threshold_defined=True,
          before_fp="", after_fp="", load_fp="", full_state_hashed=True,
          rounds=24, n_min=20, has_variance_or_ci=True,
          from_engine_trace=True, source_string_matched=False, golden_preloaded=False) -> dict:
    checks = {
        "R1": check_retention_definition(subject, has_baseline=has_baseline,
                                         has_retention_numerator=has_retention_numerator),
        "R2": check_frozen_holdout(subject, frozen_eval_set=frozen_eval_set,
                                   sessions_compared=sessions_compared),
        "R3": check_forgetting_curve(subject, checkpoints=checkpoints,
                                     has_half_life_or_ci=has_half_life_or_ci),
        "R4": check_rollback_guard(subject,
                                   explicit_rollback_count=explicit_rollback_count,
                                   implicit_overwrite_counted=implicit_overwrite_counted,
                                   regression_threshold_defined=regression_threshold_defined),
        "R5": check_state_hashchain(subject, before_fp=before_fp, after_fp=after_fp,
                                    load_fp=load_fp, full_state_hashed=full_state_hashed),
        "R6": check_horizon(subject, rounds=rounds, n_min=n_min,
                            has_variance_or_ci=has_variance_or_ci),
        "R7": check_execution_basis(subject, from_engine_trace=from_engine_trace,
                                    source_string_matched=source_string_matched,
                                    golden_preloaded=golden_preloaded),
    }
    n_invalid = sum(1 for v in checks.values() if v.ret_code == "RET.INVALID_INPUT")
    gaps = [k for k, v in checks.items() if v.ret_code.endswith(("UNDEFINED_RETENTION",
            "MOVING_TARGET", "POINT_ONLY", "UNGUARDED", "HASHCHAIN_BROKEN",
            "SHORT_HORIZON", "STRING_MATCH_ONLY"))]
    # 短路:任一入参非法则整体不判,防"部分维度好看"放水
    if n_invalid:
        return {"subject": subject, "flag": "RET.INVALID_INPUT", "ok": False,
                "gaps": ["INVALID_INPUT"], "n_invalid": n_invalid,
                "checks": {k: v.as_dict() for k, v in checks.items()},
                **_boundary_fields()}
    ok = (n_invalid == 0 and not gaps)
    return {"subject": subject, "flag": "RET_SCORED" if ok else "RET_GAP",
            "ok": ok, "gaps": gaps, "n_invalid": 0,
            "checks": {k: v.as_dict() for k, v in checks.items()},
            **_boundary_fields()}


def selfcheck() -> dict:
    """可证伪性自测：每维正反例 + 放水例 + 哈希链真算。"""
    fp = fingerprint({"predicates": ["a", "b"], "version": 3, "meta": {"x": 1}})
    fp2 = fingerprint({"predicates": ["a"], "version": 3, "meta": {"x": 1}})
    det = {
        "R1_undefined_detected": check_retention_definition("s1", has_baseline=False,
                                  has_retention_numerator=True).ret_code == "RET.UNDEFINED_RETENTION",
        "R2_moving_detected": check_frozen_holdout("s2", frozen_eval_set=True,
                                  sessions_compared=1).ret_code == "RET.MOVING_TARGET",
        "R3_point_detected": check_forgetting_curve("s3", checkpoints=2,
                                  has_half_life_or_ci=True).ret_code == "RET.POINT_ONLY",
        "R4_unguarded_detected": check_rollback_guard("s4", explicit_rollback_count=3,
                                  implicit_overwrite_counted=False,
                                  regression_threshold_defined=True).ret_code == "RET.ROLLBACK_UNGUARDED",
        "R5_broken_detected": check_state_hashchain("s5", before_fp=fp, after_fp=fp2,
                                  load_fp=fp2, full_state_hashed=True).ret_code == "RET.HASHCHAIN_BROKEN",
        "R6_short_detected": check_horizon("s6", rounds=2, n_min=20,
                                  has_variance_or_ci=True).ret_code == "RET.SHORT_HORIZON",
        "R7_stringmatch_detected": check_execution_basis("s7", from_engine_trace=False,
                                  source_string_matched=True, golden_preloaded=False).ret_code == "RET.STRING_MATCH_ONLY",
        # 正向干净例
        "R1_clean": check_retention_definition("s1c", has_baseline=True,
                     has_retention_numerator=True).ret_code == "RET.RETENTION_DEFINED",
        "R5_hashchain_clean": check_state_hashchain("s5c", before_fp=fp, after_fp=fp,
                     load_fp=fp, full_state_hashed=True).ret_code == "RET.STATE_HASHCHAIN",
        "R7_clean": check_execution_basis("s7c", from_engine_trace=True,
                     source_string_matched=False, golden_preloaded=False).ret_code == "RET.REAL_EXECUTION",
        # 放水例:字面串伪装bool
        "literal_bool_rejected": check_retention_definition("s8", has_baseline="true",
                                  has_retention_numerator=True).ret_code == "RET.INVALID_INPUT",
        "negative_int_rejected": check_frozen_holdout("s9", frozen_eval_set=True,
                                  sessions_compared=-1).ret_code == "RET.INVALID_INPUT",
        # 哈希链确定性:同状态同指纹,不同状态不同指纹
        "fingerprint_deterministic": (fingerprint({"a": 1, "b": 2}) == fingerprint({"b": 2, "a": 1})
                                      and fp != fp2),
        # 审计整体:全真=SCORED,一假=GAP,一非法=INVALID_INPUT
        # 修复(P0-4)：哈希链现验 before==after==load 三段，干净例须传 after_fp
        "audit_clean_scored": audit("a1", before_fp=fp, after_fp=fp, load_fp=fp)["flag"] == "RET_SCORED",
        "audit_gap_detected": audit("a2", before_fp=fp, after_fp=fp, load_fp=fp,
                            frozen_eval_set=False)["flag"] == "RET_GAP",
        "audit_invalid_shortcircuit": audit("a3", rounds=-1)["flag"] == "RET.INVALID_INPUT",
    }
    ok = all(det.values())
    return {"flag": "RET_PROBE_SCORED" if ok else "RET_PROBE_GAP",
            "ok": ok, "details": det, **_boundary_fields()}


if __name__ == "__main__":
    r = selfcheck()
    print(r["flag"], "pass", sum(r["details"].values()), "/", len(r["details"]))
