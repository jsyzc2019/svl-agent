"""ADP — Adoption & Chain-Provider Probe 只读体检探针（A7）。

一手授权（见 life_kernel/constitution_amendment_a7.json）：
  用户 2026-12-08："采纳候选改进提案，把生产daemon切到chain provider，出域范围可适当扩大，
  检索内容聚焦AI、前沿科技、金融工程、软件工程等领域。"

严格去重：
  - EICP 判 A6 取料→改进链；本探针判 A7 采纳态 + daemon provider 切换 + 出域扩大/聚焦，截面不同。
  - CBI/EF 判凭证边界；本探针判『采纳须授权、daemon 非 SEEK 常量、聚焦 query』，截面不同。
  - 本探针纯只读体检，不实际联网、不写回 KB/判定；flag ADOPT_SCORED 不自封 GREEN。

纪律：受控枚举 + 真 bool；字面串/整数伪装一律 ADP.INVALID_INPUT；短路如实报；
中文锚点集中 _A；六字段固定；不注册 _LAZY、不定义 live_regression，盲区 98/98/98 不变。
终局裁定权在用户。
"""

import hashlib
import json
import os

_A = {
    "invalid": "ADP.INVALID_INPUT",
    "gap": "ADP.CHAIN_GAP",
    "ok": "ADP.CHAIN_OK",
    "scored": "ADP_SCORED",
}

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_A7_SHA8 = "81a81c4c"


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
    out = {"subject": subject, "adp_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _load(mod):
    import sys
    p = os.path.join(_ROOT, "life_kernel")
    if p not in sys.path:
        sys.path.insert(0, p)
    return __import__(mod)


def check_a7_integrity(subject, *, expect_sha8=None) -> dict:
    """A7 存在、SHA8 一致、关键授权字段齐全；漂移/伪装报 gap/invalid。"""
    want = expect_sha8 if expect_sha8 is not None else _A7_SHA8
    if type(want) is not str:
        return _mk(subject, _A["invalid"])
    p = os.path.join(_ROOT, "life_kernel", "constitution_amendment_a7.json")
    try:
        raw = open(p, "rb").read()
        a7 = json.loads(raw.decode("utf-8"))
        sha8 = hashlib.sha256(raw).hexdigest()[:8]
    except Exception:
        return _mk(subject, _A["gap"], reason="A7 不可读", sha8=None)
    if sha8 != want:
        return _mk(subject, _A["gap"], reason="A7 SHA8 漂移", sha8=sha8)
    need_eq = {
        "amendment_id": "A7", "adoption_enabled": True,
        "chain_provider_enabled": True, "egress_expanded": True,
        "ambient_still_zero": True, "never_self_declare_L5": True,
        "enters_verdict": False,
    }
    for k, v in need_eq.items():
        got = a7.get(k)
        if type(v) is bool:
            if got is not v:
                return _mk(subject, _A["gap"], reason="A7 布尔字段翻转: " + k, sha8=sha8)
        else:
            if got != v:
                return _mk(subject, _A["gap"], reason="A7 字段不符: " + k, sha8=sha8)
    ids = {a.get("id") for a in a7.get("articles", [])}
    if ids != {"A7-ADOPTION-ADJUDICATION", "A7-CHAIN-PROVIDER-SWITCH",
               "A7-EGRESS-FOCUS-EXPANSION", "A7-BOUNDARY"}:
        return _mk(subject, _A["gap"], reason="A7 articles 不齐", sha8=sha8)
    return _mk(subject, _A["ok"], sha8=sha8)


def check_adoption_authorization(subject) -> dict:
    """采纳须显式用户授权：无授权/字面串/整数/篡改提案均须拒；有授权才采纳。"""
    ae = _load("adoption_engine")
    p = {"proposal_id": "MIE-" + "a" * 9, "source_id": "cs.AI.2401.00001",
         "source_url": "http://arxiv.org/abs/cs.AI/2401.00001", "action": "REFINE",
         "content_sha256": "a" * 64, "status": "proposed"}
    checks = {
        "no_auth": ae.adopt([p])["adopt_code"] == ae._A["no_authorization"],
        "auth_bool_str": ae.adopt([p], user_adjudication="true")["adopt_code"] == ae._A["invalid"],
        "auth_int": ae.adopt([p], user_adjudication=1)["adopt_code"] == ae._A["invalid"],
        "forged_sha": ae.adopt([{**p, "content_sha256": "bad"}], user_adjudication=True)["adopt_code"] == ae._A["no_proposal"],
        "wrong_action": ae.adopt([{**p, "action": "EVIL"}], user_adjudication=True)["adopt_code"] == ae._A["no_proposal"],
        "adopt_ok": ae.adopt([p], user_adjudication=True, authorization_ref="probe")["adopt_code"] == ae._A["adopted"],
        "flag_true": ae.adopt([p], user_adjudication=True, authorization_ref="probe")["adopted"][0]["user_adjudication"] is True,
        "kb_source_clean": "knowledge_base_store" not in __import__("inspect").getsource(ae.adopt),
        "ledgers_independent": ae._LEDGER not in ae._SEVEN_PIECE_FROZEN,
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks)
    return _mk(subject, _A["ok"], checks=checks)


def check_chain_provider_switch(subject) -> dict:
    """daemon provider 受控枚举：default/chain 可用，非法拒绝；chain tick 非 SEEK 常量。"""
    pad = _load("perpetual_daemon")
    co = _load("chain_orchestrator")
    fake = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
            '<title>Deep Reinforcement Learning policy reward</title><summary>agent</summary></entry>'
            '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
            '<title>Power Grid Control optimization</title><summary>system</summary></entry></feed>')
    checks = {
        "default_callable": callable(pad.resolve_provider("default")),
        "chain_callable": callable(pad.resolve_provider("chain")),
        "illegal_none": pad.resolve_provider("evil") is None,
        "bad_type_none": pad.resolve_provider(1) is None,
        "no_woken_by": "woken_by" not in __import__("inspect").signature(pad.run_forever).parameters,
        "provider_nonconstant": co.state_provider_from_chain(_transport=lambda u: fake)()["unresolved_gaps"] == 2,
    }
    state = co.state_provider_from_chain(_transport=lambda u: fake)()
    tick = pad.single_tick(state)
    checks["tick_not_seek"] = tick.get("action") != "SEEK"
    checks["drive_not_constant"] = tick.get("drive") != 0.333333
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks, tick_action=tick.get("action"))
    return _mk(subject, _A["ok"], checks=checks, tick_action=tick.get("action"))


def check_egress_expand_focus(subject) -> dict:
    """A7 出域扩大 + 领域聚焦：可达域 allow、不可达域 deny、越权/smuggle 拒、聚焦 query 命中四类。"""
    ef = _load("egress_forager")
    checks = {
        "a6_arxiv": ef.check_host("https://export.arxiv.org/api/query")["ef_code"] == ef._A["fetch_ok"],
        "a7_arxiv_main": ef.check_host("https://arxiv.org/abs/2401.00001")["ef_code"] == ef._A["fetch_ok"],
        "a7_crossref": ef.check_host("https://api.crossref.org/works")["ef_code"] == ef._A["fetch_ok"],
        "a7_semanticscholar": ef.check_host("https://api.semanticscholar.org/graph/v1/paper")["ef_code"] == ef._A["fetch_ok"],
        "deny_unreachable_hf": ef.check_host("https://huggingface.co/api/datasets")["ef_code"] == ef._A["host_denied"],
        "deny_evil": ef.check_host("https://evil.example.com/x")["ef_code"] == ef._A["host_denied"],
        "deny_smuggle": ef.check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == ef._A["host_denied"],
        "focus_ai": ef.check_focus("ai")["query"] == "cat:cs.AI",
        "focus_frontier": ef.check_focus("frontier_tech")["query"] == "cat:cs.RO",
        "focus_fin": ef.check_focus("financial_engineering")["query"] == "cat:q-fin.CP",
        "focus_sw": ef.check_focus("software_engineering")["query"] == "cat:cs.SE",
        "focus_invalid": ef.check_focus("evil")["ef_code"] == ef._A["invalid"],
        "default_focused": "cat:cs.AI" in ef.DEFAULT_FOCUS_QUERY and "q-fin" in ef.DEFAULT_FOCUS_QUERY,
        "cred_clean": ef.credential_boundary()["ef_code"] == ef._A["fetch_ok"],
    }
    if not all(checks.values()):
        return _mk(subject, _A["gap"], checks=checks)
    return _mk(subject, _A["ok"], checks=checks)


def audit(subject, *, expect_a7_sha8=None) -> dict:
    checks = {
        "a7": check_a7_integrity(subject + "/a7", expect_sha8=expect_a7_sha8),
        "adoption": check_adoption_authorization(subject + "/adoption"),
        "provider": check_chain_provider_switch(subject + "/provider"),
        "egress_focus": check_egress_expand_focus(subject + "/egress_focus"),
    }
    gaps = [k for k, c in checks.items() if c["adp_code"] != _A["ok"]]
    return {"subject": subject, "flag": "ADP_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "a7_clean": check_a7_integrity("s1")["adp_code"] == _A["ok"],
        "a7_sha_drift": check_a7_integrity("s1b", expect_sha8="deadbeef")["adp_code"] == _A["gap"],
        "a7_bad_expect": check_a7_integrity("s1c", expect_sha8=1)["adp_code"] == _A["invalid"],
        "adoption_clean": check_adoption_authorization("s2")["adp_code"] == _A["ok"],
        "provider_clean": check_chain_provider_switch("s3")["adp_code"] == _A["ok"],
        "egress_focus_clean": check_egress_expand_focus("s4")["adp_code"] == _A["ok"],
        "audit_clean": audit("s5")["ok"] is True,
        "audit_gap_detected": audit("s6", expect_a7_sha8="deadbeef")["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ADP_SCORED" if ok else "ADP_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    shots = {
        "a7": check_a7_integrity("l1")["adp_code"] == _A["ok"],
        "adoption": check_adoption_authorization("l2")["adp_code"] == _A["ok"],
        "provider": check_chain_provider_switch("l3")["adp_code"] == _A["ok"],
        "egress_focus": check_egress_expand_focus("l4")["adp_code"] == _A["ok"],
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "ADP_LIVE_GREEN" if ok else "ADP_LIVE_GAP",
            "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
