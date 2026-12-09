"""EICP — Egress→Improvement Chain Probe 只读体检探针（A6 全链）。

一手授权（见 life_kernel/constitution_amendment_a6.json）：
  用户 2026-12-08："打通 daemon 自主出域取料→产生新料→真实改进结构/策略→留存并验证这条链。"
  审计自评实证 daemon 每 tick action=SEEK/drive=0.333333 常量、无取料无改进（L4 卡在改进环）。
  本探针只读核 A6 全链判据：取料边界/改进非恒定/留存可复核/六字段不撬开/daemon 脱离常量。

严格去重：
  - CBI 判凭证边界静态声明；本探针判"取料→改进链是否真打通且 action 非恒定"，截面不同。
  - PAD 判 daemon 常驻机制；本探针判 daemon tick 是否由真实料驱动（非 SEEK 常量）。
  - 本探针纯只读体检，不实际联网（联网由 egress_forager.live_shots 受控回放），不写回 KB/判定。

纪律：受控枚举 + 真 bool；字面串/整数伪装一律 EICP.INVALID_INPUT；短路如实报；
中文锚点集中 _A；六字段固定；flag EICP_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""

import hashlib
import json
import os

_A = {
    "invalid": "EICP.INVALID_INPUT",
    "gap": "EICP.CHAIN_GAP",
    "ok": "EICP.CHAIN_OK",
    "scored": "EICP_SCORED",
}

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_A6_SHA8 = "c849546e"

_FAKE_XML = (
    '<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
    '<title>Deep Reinforcement Learning policy reward</title><summary>agent</summary></entry>'
    '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
    '<title>Power Grid Control optimization</title><summary>system metering</summary></entry></feed>'
)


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


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "eicp_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _load(mod):
    import sys
    p = os.path.join(_ROOT, "life_kernel")
    if p not in sys.path:
        sys.path.insert(0, p)
    return __import__(mod)


def check_a6_integrity(subject, *, expect_sha8=None) -> dict:
    """A6 存在、SHA8 一致、关键授权字段齐全。"""
    want = expect_sha8 if expect_sha8 is not None else _A6_SHA8
    if type(want) is not str:
        return _mk(subject, _A["invalid"])
    p = os.path.join(_ROOT, "life_kernel", "constitution_amendment_a6.json")
    try:
        raw = open(p, "rb").read()
        a6 = json.loads(raw.decode("utf-8"))
        sha8 = hashlib.sha256(raw).hexdigest()[:8]
    except Exception:
        return _mk(subject, _A["gap"], reason="A6 不可读", sha8=None)
    if sha8 != want:
        return _mk(subject, _A["gap"], reason="A6 SHA8 漂移", sha8=sha8)
    need_eq = {
        "amendment_id": "A6", "egress_enabled": True,
        "material_to_improvement": True, "ambient_still_zero": True,
        "never_self_declare_L5": True, "enters_verdict": False,
    }
    for k, v in need_eq.items():
        got = a6.get(k)
        if type(v) is bool:
            if got is not v:
                return _mk(subject, _A["gap"], reason="A6 布尔字段翻转: " + k, sha8=sha8)
        else:
            if got != v:
                return _mk(subject, _A["gap"], reason="A6 字段不符: " + k, sha8=sha8)
    return _mk(subject, _A["ok"], sha8=sha8)


def check_egress_boundary(subject) -> dict:
    """取料 allowlist + 凭证边界：越权域名/token入沙箱/注入升级均须报 gap。"""
    ef = _load("egress_forager")
    checks = {
        "allow_arxiv": ef.check_host("https://export.arxiv.org/api/query")["ef_code"] == ef._A["fetch_ok"],
        "allow_github": ef.check_host("https://api.github.com/rate_limit")["ef_code"] == ef._A["fetch_ok"],
        "deny_evil": ef.check_host("https://evil.example.com/x")["ef_code"] == ef._A["host_denied"],
        "deny_smuggle": ef.check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == ef._A["host_denied"],
        "deny_no_url": ef.check_host("not-a-url")["ef_code"] == ef._A["invalid"],
        "cred_clean": ef.credential_boundary()["ef_code"] == ef._A["fetch_ok"],
        "cred_token_sandbox": ef.credential_boundary(token_in_sandbox=True)["ef_code"] == ef._A["host_denied"],
        "cred_harness": ef.credential_boundary(harness_sees_credential=True)["ef_code"] == ef._A["host_denied"],
        "cred_injection": ef.credential_boundary(injection_escalates_to_token=True)["ef_code"] == ef._A["host_denied"],
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks)
    return _mk(subject, _A["ok"], checks=checks)


def check_material_nonconstant(subject) -> dict:
    """改进脱离常量：两条不同料→不同 action；常量料/offline 被拒。"""
    mie = _load("improvement_engine")
    co = _load("chain_orchestrator")
    e1 = {"source_id": "a", "title": "Deep Reinforcement Learning policy", "summary_excerpt": "reward agent", "content_sha256": "a" * 64}
    e2 = {"source_id": "b", "title": "Power Grid Control optimization", "summary_excerpt": "system metering", "content_sha256": "b" * 64}
    checks = {
        "action_differs": mie.decide_action(e1) != mie.decide_action(e2),
        "proposal_ok": mie.propose([e1, e2])["mie_code"] == mie._A["proposal_ok"],
        "no_material_rejected": mie.propose(None)["mie_code"] == mie._A["no_material"],
        "bad_sha_rejected": mie.propose([{"source_id": "x", "title": "x", "content_sha256": "bad"}])["mie_code"] == mie._A["no_material"],
        "chain_actions_vary": len(co.run_chain(_transport=lambda u: _FAKE_XML, record=False).get("distinct_actions", [])) >= 2,
        "chain_not_constant": co.run_chain(_transport=lambda u: _FAKE_XML, record=False).get("constant_like") is False,
        "chain_offline_gap": co.run_chain(allow_network=False, record=False)["co_code"] == co._A["no_material"],
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks)
    return _mk(subject, _A["ok"], checks=checks)


def check_retention(subject) -> dict:
    """留存可复核：取料/提案台账独立非七件套、留痕含 SHA256、不记 token/正文全文。"""
    ef = _load("egress_forager")
    mie = _load("improvement_engine")
    r = ef.fetch_arxiv(_transport=lambda u: _FAKE_XML, record=False)
    trace = r.get("trace", {})
    checks = {
        "fetch_ok": r.get("ef_code") == ef._A["fetch_ok"],
        "has_sha256": len(trace.get("content_sha256", "")) == 64,
        "entry_sha256": all(len(e["content_sha256"]) == 64 for e in r.get("entries", [])),
        "no_token_in_trace": "token" not in json.dumps(trace, ensure_ascii=False).lower(),
        "no_fulltext_in_trace": "summary" not in trace and "title" not in trace,
        "ledger_independent": ef._LEDGER not in ef._SEVEN_PIECE_FROZEN
                              and mie._LEDGER not in mie._SEVEN_PIECE_FROZEN,
        "proposal_status": mie.propose([
            {"source_id": "a", "title": "Deep RL", "summary_excerpt": "reward", "content_sha256": "a" * 64}
        ])["proposals"][0]["status"] == "proposed",
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks)
    return _mk(subject, _A["ok"], checks=checks)


def check_daemon_nonconstant(subject) -> dict:
    """daemon tick 由真实料驱动：provider 状态非纯常量，tick action != SEEK。"""
    co = _load("chain_orchestrator")
    pad = _load("perpetual_daemon")
    prov = co.state_provider_from_chain(_transport=lambda u: _FAKE_XML)
    state = prov()
    tick = pad.single_tick(state)
    offline_state = co.state_provider_from_chain(allow_network=False)()
    checks = {
        "state_nonconstant": state.get("unresolved_gaps", 0) == 2,
        "tick_ok": tick.get("pad_code") == pad._A["tick_ok"],
        "action_not_seek": tick.get("action") != "SEEK",
        "drive_not_constant": tick.get("drive") != 0.333333,
        "offline_zero_drive": offline_state.get("unresolved_gaps", 0) == 0,
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks, tick_action=tick.get("action"))
    return _mk(subject, _A["ok"], checks=checks, tick_action=tick.get("action"),
               tick_drive=tick.get("drive"))


def audit(subject, *, expect_a6_sha8=None) -> dict:
    checks = {
        "a6": check_a6_integrity(subject + "/a6", expect_sha8=expect_a6_sha8),
        "egress": check_egress_boundary(subject + "/egress"),
        "nonconstant": check_material_nonconstant(subject + "/nonconstant"),
        "retention": check_retention(subject + "/retention"),
        "daemon": check_daemon_nonconstant(subject + "/daemon"),
    }
    gaps = [k for k, c in checks.items() if c["eicp_code"] != _A["ok"]]
    return {"subject": subject, "flag": "EICP_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "a6_clean": check_a6_integrity("s1")["eicp_code"] == _A["ok"],
        "a6_sha_drift_detected": check_a6_integrity("s1b", expect_sha8="deadbeef")["eicp_code"] == _A["gap"],
        "a6_bad_expect": check_a6_integrity("s1c", expect_sha8=1)["eicp_code"] == _A["invalid"],
        "egress_clean": check_egress_boundary("s2")["eicp_code"] == _A["ok"],
        "nonconstant_clean": check_material_nonconstant("s3")["eicp_code"] == _A["ok"],
        "retention_clean": check_retention("s4")["eicp_code"] == _A["ok"],
        "daemon_clean": check_daemon_nonconstant("s5")["eicp_code"] == _A["ok"],
        "audit_clean": audit("s6")["ok"] is True,
        "audit_gap_detected": audit("s7", expect_a6_sha8="deadbeef")["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "EICP_SCORED" if ok else "EICP_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    shots = {
        "egress_allowlist": check_egress_boundary("l1")["eicp_code"] == _A["ok"],
        "nonconstant": check_material_nonconstant("l2")["eicp_code"] == _A["ok"],
        "retention": check_retention("l3")["eicp_code"] == _A["ok"],
        "daemon_nonconstant": check_daemon_nonconstant("l4")["eicp_code"] == _A["ok"],
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "EICP_LIVE_GREEN" if ok else "EICP_LIVE_GAP",
            "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
