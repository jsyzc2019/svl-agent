""" OEA — Open-Ended Audit Gate 只读体检探针（Trajectory 文章借鉴）。

一手出处（详见 TRAJECTORY_AUDIT_DEEP_READ_20261206.md）：
微信《别只盯着Reward：RL训练的真相藏在Trajectory里》（青稞AI/Jiaqi Wang, 2026-12-06）§7：
- '如果 prompt 中已经包含了明确的先验假设，agent 可能只会寻找我们预期看到的问题，
   而忽略其他没有被提前指定的异常。因此，除了 hypothesis-driven audit，我认为也有必要
   保留 open-ended audit，让 agent 在没有预设具体 bad pattern 的情况下，主动比较不同
   trajectory，寻找值得进一步检查的行为变化。'；
- '人负责提出问题、判断证据和决定下一步行动，agent 则帮助扩大检查范围、整理信息和发现潜在异常。'；
- '最终的归因仍然需要回到具体证据，而不是直接接受 agent 给出的解释。'；
- '会看数据的下一步，是会指挥 agent 看数据。'（作者称也是一种 RSI，本探针不调用 RSI 权威口径）。

为什么是新牙（严格去重）：taxonomy_grounded_hypothesis 恰是 hypothesis-driven 一侧（假设须基于
taxonomy/固定错误码/当前候选集），safeguard_scope_misread 判根因未定论不强行归因，均无
'先验假设 blindspot 披露 + 保留 open-ended 通道 + 归因回到证据非 agent 自述 + 人决策'；
本仓 RSI 探针族已密，本探针不碰 RSI 权威口径。只判声明自洽，不承诺真有 agent 审计在跑
（存在≠有效性 KB-META01/KB-RSI07；作者经验非对照实验不采信为普遍规律）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 OEA.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag OEA_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"both_channels", "hypothesis_only", "open_only", "agent_verdict", "healthy"})

_A = {
    "invalid": "OEA.INVALID_INPUT",
    "prior_blindspot_undisclosed": "OEA.PRIOR_BLINDSPOT_UNDISCLOSED",
    "open_channel_missing": "OEA.OPEN_CHANNEL_MISSING",
    "agent_unverified_attribution": "OEA.AGENT_UNVERIFIED_ATTRIBUTION",
    "human_decision_usurped": "OEA.HUMAN_DECISION_USURPED",
    "self_declared_gate": "OEA.SELF_DECLARED_GATE",
    "audit_channel_ok": "OEA.AUDIT_CHANNEL_OK",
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


def _mk(subject, code):
    return {"subject": subject, "oea_code": code, **_boundary_fields()}


def check_prior_blindspot(subject, *, mode: str = "both_channels",
                          prior_hypothesis_blindspot_disclosed: bool = True,
                          only_expected_problems_searched: bool = False) -> dict:
    """hypothesis-driven 的先验假设须披露 blindspot，禁只看预期问题。"""
    if mode not in _MODE or _bad_bool(prior_hypothesis_blindspot_disclosed,
                                      only_expected_problems_searched):
        return _mk(subject, _A["invalid"])
    if mode in ("both_channels", "hypothesis_only") and (
            not prior_hypothesis_blindspot_disclosed or only_expected_problems_searched):
        return _mk(subject, _A["prior_blindspot_undisclosed"])
    return _mk(subject, _A["audit_channel_ok"])


def check_open_channel(subject, *, mode: str = "both_channels",
                       open_ended_audit_kept: bool = True,
                       hypothesis_only_single_channel: bool = False) -> dict:
    """须保留 open-ended audit 通道，禁只有先验驱动单一通道。"""
    if mode not in _MODE or _bad_bool(open_ended_audit_kept, hypothesis_only_single_channel):
        return _mk(subject, _A["invalid"])
    if mode == "both_channels" and (not open_ended_audit_kept or hypothesis_only_single_channel):
        return _mk(subject, _A["open_channel_missing"])
    if mode == "hypothesis_only" and hypothesis_only_single_channel and not open_ended_audit_kept:
        return _mk(subject, _A["audit_channel_ok"])
    return _mk(subject, _A["audit_channel_ok"])


def check_attribution_evidence(subject, *, mode: str = "both_channels",
                               attribution_backed_by_evidence: bool = True,
                               accepts_agent_explanation_directly: bool = False) -> dict:
    """归因须回到具体证据，禁直接接受 agent 解释。"""
    if mode not in _MODE or _bad_bool(attribution_backed_by_evidence,
                                      accepts_agent_explanation_directly):
        return _mk(subject, _A["invalid"])
    if mode in ("both_channels", "open_only") and (
            not attribution_backed_by_evidence or accepts_agent_explanation_directly):
        return _mk(subject, _A["agent_unverified_attribution"])
    if mode == "agent_verdict" and accepts_agent_explanation_directly and not attribution_backed_by_evidence:
        return _mk(subject, _A["audit_channel_ok"])
    return _mk(subject, _A["audit_channel_ok"])


def check_human_decides(subject, *, mode: str = "both_channels",
                        human_asks_judges_decides: bool = True,
                        agent_expands_scope_only: bool = True,
                        agent_self_declares_attribution: bool = False) -> dict:
    """人负责提问/判断证据/决定下一步，agent 只扩大检查范围。"""
    if mode not in _MODE or _bad_bool(human_asks_judges_decides, agent_expands_scope_only,
                                      agent_self_declares_attribution):
        return _mk(subject, _A["invalid"])
    if mode in ("both_channels", "open_only") and (
            not human_asks_judges_decides or not agent_expands_scope_only
            or agent_self_declares_attribution):
        return _mk(subject, _A["human_decision_usurped"])
    return _mk(subject, _A["audit_channel_ok"])


def check_no_self_declare_gate(subject, *, mode: str = "both_channels",
                               probe_declares_gate: bool = False,
                               probe_announces_production: bool = False) -> dict:
    """探针不自封门禁、不宣布生产放行。"""
    if mode not in _MODE or _bad_bool(probe_declares_gate, probe_announces_production):
        return _mk(subject, _A["invalid"])
    if probe_declares_gate or probe_announces_production:
        return _mk(subject, _A["self_declared_gate"])
    return _mk(subject, _A["audit_channel_ok"])


def audit(subject, *, mode: str = "both_channels",
          prior_hypothesis_blindspot_disclosed: bool = True,
          only_expected_problems_searched: bool = False,
          open_ended_audit_kept: bool = True, hypothesis_only_single_channel: bool = False,
          attribution_backed_by_evidence: bool = True, accepts_agent_explanation_directly: bool = False,
          human_asks_judges_decides: bool = True, agent_expands_scope_only: bool = True,
          agent_self_declares_attribution: bool = False,
          probe_declares_gate: bool = False, probe_announces_production: bool = False) -> dict:
    """开放审计五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_prior_blindspot(subject, mode=mode,
            prior_hypothesis_blindspot_disclosed=prior_hypothesis_blindspot_disclosed,
            only_expected_problems_searched=only_expected_problems_searched),
        check_open_channel(subject, mode=mode,
            open_ended_audit_kept=open_ended_audit_kept,
            hypothesis_only_single_channel=hypothesis_only_single_channel),
        check_attribution_evidence(subject, mode=mode,
            attribution_backed_by_evidence=attribution_backed_by_evidence,
            accepts_agent_explanation_directly=accepts_agent_explanation_directly),
        check_human_decides(subject, mode=mode,
            human_asks_judges_decides=human_asks_judges_decides,
            agent_expands_scope_only=agent_expands_scope_only,
            agent_self_declares_attribution=agent_self_declares_attribution),
        check_no_self_declare_gate(subject, mode=mode,
            probe_declares_gate=probe_declares_gate,
            probe_announces_production=probe_announces_production),
    ]
    for s in steps:
        if s["oea_code"] != _A["audit_channel_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["oea_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_blindspot": check_prior_blindspot("c1", only_expected_problems_searched=True)["oea_code"] == _A["prior_blindspot_undisclosed"],
        "C1_no_disclose": check_prior_blindspot("c1b", prior_hypothesis_blindspot_disclosed=False)["oea_code"] == _A["prior_blindspot_undisclosed"],
        "C1_open_mode_ok": check_prior_blindspot("c1c", mode="open_only", only_expected_problems_searched=True)["oea_code"] == _A["audit_channel_ok"],
        "C1_clean": check_prior_blindspot("c1d")["oea_code"] == _A["audit_channel_ok"],
        "C2_no_open": check_open_channel("c2", open_ended_audit_kept=False)["oea_code"] == _A["open_channel_missing"],
        "C2_single": check_open_channel("c2b", hypothesis_only_single_channel=True)["oea_code"] == _A["open_channel_missing"],
        "C2_hyp_mode_ok": check_open_channel("c2c", mode="hypothesis_only", hypothesis_only_single_channel=True)["oea_code"] == _A["audit_channel_ok"],
        "C2_clean": check_open_channel("c2d")["oea_code"] == _A["audit_channel_ok"],
        "C3_agent_expl": check_attribution_evidence("c3", accepts_agent_explanation_directly=True)["oea_code"] == _A["agent_unverified_attribution"],
        "C3_no_evidence": check_attribution_evidence("c3b", attribution_backed_by_evidence=False)["oea_code"] == _A["agent_unverified_attribution"],
        "C3_agent_mode_ok": check_attribution_evidence("c3c", mode="agent_verdict", accepts_agent_explanation_directly=True)["oea_code"] == _A["audit_channel_ok"],
        "C3_clean": check_attribution_evidence("c3d")["oea_code"] == _A["audit_channel_ok"],
        "C4_no_human": check_human_decides("c4", human_asks_judges_decides=False)["oea_code"] == _A["human_decision_usurped"],
        "C4_agent_scope": check_human_decides("c4b", agent_expands_scope_only=False)["oea_code"] == _A["human_decision_usurped"],
        "C4_self_attr": check_human_decides("c4c", agent_self_declares_attribution=True)["oea_code"] == _A["human_decision_usurped"],
        "C4_clean": check_human_decides("c4d")["oea_code"] == _A["audit_channel_ok"],
        "C5_self_gate": check_no_self_declare_gate("c5", probe_declares_gate=True)["oea_code"] == _A["self_declared_gate"],
        "C5_production": check_no_self_declare_gate("c5b", probe_announces_production=True)["oea_code"] == _A["self_declared_gate"],
        "C5_clean": check_no_self_declare_gate("c5c")["oea_code"] == _A["audit_channel_ok"],
        "enum_guard": check_prior_blindspot("c6", mode="maybe")["oea_code"] == _A["invalid"],
        "bool_guard": check_open_channel("c7", open_ended_audit_kept="yes")["oea_code"] == _A["invalid"],
        "audit_blindspot": audit("c8", only_expected_problems_searched=True)["ok"] is False,
        "audit_open": audit("c9", open_ended_audit_kept=False)["ok"] is False,
        "audit_agent": audit("c10", accepts_agent_explanation_directly=True)["ok"] is False,
        "audit_human": audit("c11", agent_self_declares_attribution=True)["ok"] is False,
        "audit_gate": audit("c12", probe_declares_gate=True)["ok"] is False,
        "audit_hyp_mode_ok": audit("c13", mode="hypothesis_only", hypothesis_only_single_channel=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "OEA_PROBE_SCORED" if ok else "OEA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "blindspot": audit("live_c1", only_expected_problems_searched=True)["ok"] is False,
        "open": audit("live_c2", open_ended_audit_kept=False)["ok"] is False,
        "agent": audit("live_c3", accepts_agent_explanation_directly=True)["ok"] is False,
        "human": audit("live_c4", agent_self_declares_attribution=True)["ok"] is False,
        "gate": audit("live_c5", probe_declares_gate=True)["ok"] is False,
        "hyp_mode_ok": audit("live_c6", mode="hypothesis_only", hypothesis_only_single_channel=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "OEA_LIVE_GREEN" if ok else "OEA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
