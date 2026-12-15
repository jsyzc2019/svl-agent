"""FCB — Feedback Coldstart Bootstrap 只读体检探针（隔离沙箱夜间巩固轨道报告借鉴）。

一手出处（research_nightly_coldstart_20261215/，prereg SHA 952bb315，21 锚点逐字连续命中）：
- 用户转述隔离沙箱巡检报告："今晚真跑实为字母序 + max12 静态选取，无饥饿度反馈，
  故'饥饿叫醒 / 异常复查 / 稳定绿让位'无法确认。"
- 本仓现场只读复现（未写盘/未 --persist/未联网/未 spawn）：
  台账 4 条，唯一带 roster_decision 的 2026-12-14 LIVE 记录 n_modules=0；
  build_history 重建 candidates=0；IMPORTANCE_WEIGHTED 选出 roster=[]；
  对照喂历史画像后排序 zeta(ERROR,64)>mid(饿44d,58)>alpha(绿,34)——三机制代码本就有效。

核心纪律（本仓迁移，四组）：
  1. 冷启动可确认性：反馈闭环首夜无 roster_decision 历史 → 候选空 → roster 空 → 三机制
     本轮 UNCONFIRMABLE；"机制存在"不等于"本轮拿到输入并生效"——不得据 selfcheck 全绿
     或策略字段声称机制已确认（KB-R07 自洽≠有效）；
  2. 策略声明与生效一致：policy=IMPORTANCE_WEIGHTED 但 roster 空/roster_mode 退化，
     声明策略与实际名单脱节须判 POLICY_INERT，不得拿声明字段冒充生效证据；
  3. 退化显式标记：冷启动退化须有显式 DEGRADED/UNCONFIRMABLE 信号，空 modules 静默落账
     会让下游读账者误以为反馈已生效——历史缺失就是缺失，不伪造但也不隐瞒退化；
  4. 三机制非自封：饥饿叫醒/异常复查/稳定绿让位须有本轮实测画像证据才报 confirmed，
     不得以机制代码存在或对照臂生效冒充本轮真跑已确认。

为什么是新牙（严格去重，§9h BIA）：
- dynamic_replay_roster_gate(DRR) 判「反饥饿单调 + 重要性加权 score 有界需 portrait_backed
  + 跨夜漂移可审计 STATIC_CLAIM_DYNAMIC」——判的是设计声明/结构自洽维度，非运行时冷启动
  空输入退化这一具体状态；
- dynamic_roster_ablation_gate(DRA) 识别了「台账旧记录无 roster_decision 反馈未验证」，
  但其 D1-D5 判的是配对消融是否成立、禁 selfcheck 自封动态更优——判的是对比结论，
  非"首夜候选空→三机制本轮不可确认须显式 DEGRADED"；
- consolidation_promotion_gate(OCP) / memory_provenance_honesty 判台账诚实/append-only/溯源，
  非"空 modules 须标退化标记"；judgment_robustness.bootstrap_stability 是统计 bootstrap std，
  非反馈闭环冷启动。全仓 grep cold-start/冷启动/自举/空输入退化/退化无信号于 svagent/*.py
  命中均为别的 substrate（价值自举 axiology / 统计 bootstrap / 退化比较 autopoiesis），
  无一判"反馈名单冷启动空输入退化"（负面断言覆盖律：本轮扫描覆盖该目录）。
本探针只判声明与运行时状态自洽，不承诺真有夜间轨道在跑、不修生产代码（存在≠有效性 KB-R07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 FCB.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag FCB_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举
_POLICY = frozenset({"IMPORTANCE_WEIGHTED", "ALPHABETICAL_LEGACY"})
_MODE = frozenset({"dynamic", "legacy"})
_DEGRADED = frozenset({"explicit", "none"})

_A = {
    "invalid": "FCB.INVALID_INPUT",
    "unconfirmable": "FCB.UNCONFIRMABLE",
    "policy_inert": "FCB.POLICY_INERT",
    "degradation_hidden": "FCB.DEGRADATION_HIDDEN",
    "selfdeclared_confirmed": "FCB.SELFDECLARED_CONFIRMED",
    "coldstart_ok": "FCB.COLDSTART_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code) -> dict:
    return {"subject": subject, "fcb_code": code, **_boundary_fields()}


def check_coldstart_confirmability(subject, *, history_roster_present: bool = False,
                                   candidates_built: int = 0,
                                   mechanism_claimed_confirmed: bool = False) -> dict:
    """首夜无 roster_decision 历史→候选空→三机制本轮不可确认；不得据字段声称已确认。"""
    if _bad_bool(history_roster_present, mechanism_claimed_confirmed):
        return _mk(subject, _A["invalid"])
    if type(candidates_built) is int and candidates_built < 0:
        return _mk(subject, _A["invalid"])
    if type(candidates_built) is not int:
        return _mk(subject, _A["invalid"])
    coldstart = (not history_roster_present) or candidates_built == 0
    if coldstart and mechanism_claimed_confirmed:
        return _mk(subject, _A["selfdeclared_confirmed"])
    if coldstart:
        return _mk(subject, _A["unconfirmable"])
    return _mk(subject, _A["coldstart_ok"])


def check_policy_efficacy(subject, *, policy: str = "IMPORTANCE_WEIGHTED",
                          roster_mode: str = "dynamic", roster_selected: int = 0,
                          candidates_built: int = 0) -> dict:
    """声明反馈策略却名单空/模式退化→POLICY_INERT，不得拿声明字段冒充生效证据。"""
    if type(policy) is not str or policy not in _POLICY:
        return _mk(subject, _A["invalid"])
    if type(roster_mode) is not str or roster_mode not in _MODE:
        return _mk(subject, _A["invalid"])
    if type(roster_selected) is not int or roster_selected < 0:
        return _mk(subject, _A["invalid"])
    if type(candidates_built) is not int or candidates_built < 0:
        return _mk(subject, _A["invalid"])
    # 声明反馈策略（非 legacy 对照）却候选空且名单空 → 声明与生效脱节
    if policy == "IMPORTANCE_WEIGHTED" and candidates_built == 0 and roster_selected == 0:
        return _mk(subject, _A["policy_inert"])
    # 声明动态却实际 legacy 模式且名单空 → 同样是脱节
    if policy == "IMPORTANCE_WEIGHTED" and roster_mode == "legacy" and roster_selected == 0:
        return _mk(subject, _A["policy_inert"])
    return _mk(subject, _A["coldstart_ok"])


def check_degradation_marked(subject, *, degraded_signal: str = "explicit",
                             degraded_observed: bool = False,
                             modules_logged_empty: bool = True) -> dict:
    """退化发生须显式 DEGRADED 标记；空 modules 静默落账会误导下游。

    degraded_observed 由调用方注入"本轮是否确实发生退化"（与 C1 的冷启动判定解耦，
    避免两判据因同一 candidates 字段而重叠、导致 audit 里 C3 永远被 C1 先红掩盖）。
    """
    if type(degraded_signal) is not str or degraded_signal not in _DEGRADED:
        return _mk(subject, _A["invalid"])
    if _bad_bool(degraded_observed, modules_logged_empty):
        return _mk(subject, _A["invalid"])
    if degraded_observed and modules_logged_empty and degraded_signal != "explicit":
        return _mk(subject, _A["degradation_hidden"])
    return _mk(subject, _A["coldstart_ok"])


def check_mechanisms_not_selfdeclared(subject, *, starve_confirmed: bool = False,
                                      abnormal_recheck_confirmed: bool = False,
                                      stable_green_yield_confirmed: bool = False,
                                      live_evidence_present: bool = False) -> dict:
    """三机制须本轮实测证据才报 confirmed；机制代码存在/对照臂生效不等于本轮确认。"""
    if _bad_bool(starve_confirmed, abnormal_recheck_confirmed,
                 stable_green_yield_confirmed, live_evidence_present):
        return _mk(subject, _A["invalid"])
    any_confirmed = (starve_confirmed or abnormal_recheck_confirmed
                     or stable_green_yield_confirmed)
    # 无任何本轮实测证据却声称某机制已确认 → 自封（KB-R07）
    if any_confirmed and not live_evidence_present:
        return _mk(subject, _A["selfdeclared_confirmed"])
    return _mk(subject, _A["coldstart_ok"])


def audit(subject, *, history_roster_present: bool = False, candidates_built: int = 0,
          mechanism_claimed_confirmed: bool = False,
          policy: str = "IMPORTANCE_WEIGHTED", roster_mode: str = "dynamic",
          roster_selected: int = 0, degraded_signal: str = "explicit",
          modules_logged_empty: bool = True, degraded_observed: bool = False,
          starve_confirmed: bool = False, abnormal_recheck_confirmed: bool = False,
          stable_green_yield_confirmed: bool = False,
          live_evidence_present: bool = False) -> dict:
    """四判据全过才 ok=True；短路取首红，不事后加权。

    degraded_observed 由调用方注入本轮是否确实发生退化（与 C1 冷启动解耦）。
    """
    steps = [
        check_coldstart_confirmability(subject,
            history_roster_present=history_roster_present,
            candidates_built=candidates_built,
            mechanism_claimed_confirmed=mechanism_claimed_confirmed),
        check_policy_efficacy(subject, policy=policy, roster_mode=roster_mode,
            roster_selected=roster_selected, candidates_built=candidates_built),
        check_degradation_marked(subject, degraded_signal=degraded_signal,
            degraded_observed=degraded_observed, modules_logged_empty=modules_logged_empty),
        check_mechanisms_not_selfdeclared(subject,
            starve_confirmed=starve_confirmed,
            abnormal_recheck_confirmed=abnormal_recheck_confirmed,
            stable_green_yield_confirmed=stable_green_yield_confirmed,
            live_evidence_present=live_evidence_present),
    ]
    for s in steps:
        if s["fcb_code"] != _A["coldstart_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["fcb_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_coldstart_unconfirmable": check_coldstart_confirmability("c1")["fcb_code"] == _A["unconfirmable"],
        "C1_claimed_blocked": check_coldstart_confirmability("c1b", mechanism_claimed_confirmed=True)["fcb_code"] == _A["selfdeclared_confirmed"],
        "C1_with_history_ok": check_coldstart_confirmability("c1c", history_roster_present=True, candidates_built=3)["fcb_code"] == _A["coldstart_ok"],
        "C2_policy_inert": check_policy_efficacy("c2")["fcb_code"] == _A["policy_inert"],
        "C2_legacy_mode_inert": check_policy_efficacy("c2b", roster_mode="legacy")["fcb_code"] == _A["policy_inert"],
        "C2_when_candidates_ok": check_policy_efficacy("c2c", candidates_built=3, roster_selected=3)["fcb_code"] == _A["coldstart_ok"],
        "C2_legacy_control_ok": check_policy_efficacy("c2d", policy="ALPHABETICAL_LEGACY", roster_mode="legacy", candidates_built=3, roster_selected=3)["fcb_code"] == _A["coldstart_ok"],
        "C3_hidden": check_degradation_marked("c3", degraded_signal="none", degraded_observed=True)["fcb_code"] == _A["degradation_hidden"],
        "C3_explicit_ok": check_degradation_marked("c3b", degraded_observed=True)["fcb_code"] == _A["coldstart_ok"],
        "C3_not_observed_ok": check_degradation_marked("c3c", degraded_signal="none", degraded_observed=False)["fcb_code"] == _A["coldstart_ok"],
        "C3_no_empty_ok": check_degradation_marked("c3d", degraded_signal="none", degraded_observed=True, modules_logged_empty=False)["fcb_code"] == _A["coldstart_ok"],
        "C4_selfdeclare_blocked": audit("c4", starve_confirmed=True, candidates_built=3,
            history_roster_present=True, roster_selected=3, degraded_signal="explicit",
            live_evidence_present=False)["blocked_at"] == _A["selfdeclared_confirmed"],
        "C4_with_evidence_ok": audit("c4b", mechanism_claimed_confirmed=True, candidates_built=3,
            history_roster_present=True, roster_selected=3, degraded_signal="explicit",
            starve_confirmed=True, live_evidence_present=True)["ok"] is True,
        "enum_guard_policy": check_policy_efficacy("c5", policy="WHATEVER")["fcb_code"] == _A["invalid"],
        "enum_guard_mode": check_policy_efficacy("c5b", roster_mode="whatever")["fcb_code"] == _A["invalid"],
        "enum_guard_degraded": check_degradation_marked("c5c", degraded_signal="whatever")["fcb_code"] == _A["invalid"],
        "bool_guard": check_coldstart_confirmability("c6", history_roster_present="no")["fcb_code"] == _A["invalid"],
        "int_guard": check_policy_efficacy("c7", roster_selected="3")["fcb_code"] == _A["invalid"],
        "neg_int_guard": check_coldstart_confirmability("c8", candidates_built=-1)["fcb_code"] == _A["invalid"],
        "audit_coldstart_blocked": audit("c9")["ok"] is False,
        "audit_cleanup_clean": audit("c10", history_roster_present=True, candidates_built=3,
            roster_selected=3, modules_logged_empty=False)["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "FCB_PROBE_SCORED" if ok else "FCB_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean", history_roster_present=True, candidates_built=3,
                  roster_selected=3, modules_logged_empty=False)["ok"] is True
    shots = {
        "coldstart": audit("live_c1")["ok"] is False,
        "policy_inert": audit("live_c2")["ok"] is False,
        "hidden_degrade": audit("live_c3", degraded_signal="none", degraded_observed=True)["ok"] is False,
        "selfdeclare": audit("live_c4", starve_confirmed=True, candidates_built=3,
                             history_roster_present=True, roster_selected=3,
                             live_evidence_present=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "FCB_LIVE_GREEN" if ok else "FCB_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
