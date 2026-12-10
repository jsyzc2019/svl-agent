""" OSP — OpenShell Policy & Trust Boundary 只读体检探针（ai-openshell/openshell + NVIDIA docs 借鉴）。

一手出处（详见 SAFARI_OPENSH_20261210.md + audit_openshell_20261210/）：
GitHub ai-openshell/openshell（Apache-2.0，head commit 08595d4e，2026-12-10），
README curl 原始字节 SHA256 e3061c32...（二进制级）；NVIDIA 文档页 WebFetch 正文锚点
（动态站无字节级指纹，分级标注）。sources.json SHA256 da5e180f...（prereg 编译前锁存）。

严格去重（新牙定位）：CBI(credential_boundary_integrity) 已覆盖 opaque placeholder+
代理注入+只发往允许域名+agent 不接触 token，与 OpenShell 凭证占位符同构——本探针
不重复造牙。本探针判 CBI 未覆盖的三块：SMT prover 形式化边界检查、信任边界职责分离、
generation/epoch 凭证世代。

机制条目（原文→本仓锚点，供知识卡抽取；不臆造数字为判据）：
- O1 prover_verdict：五态结果仅 within_boundary 通过，unsupported/inconclusive 不得当绿，
  exceeds_boundary 必带反例 → 本仓 L8 判据自咬/负向自咬
- O2 coverage_honesty：coverage.domains 显式列域，通过只在已覆盖域成立，不宣称最窄/已强制
  → 本仓 KB-R07 自洽≠有效/负面断言覆盖律
- O3 two_checks_independent：boundary check 与 proposal risk check 互不代表 → 本仓多尺分离
- O4 trust_boundary：supervisor 独占决策/sandbox 只报告不决策/进程身份来自可信 /proc/
  fail-closed → 本仓 L1 内核不联网/只读不越界/终裁权在用户
- O5 generation_epoch：重启换 generation+新 token+旧 token 失效/接管需更高 epoch+签名 grant/
  仅凭证不足接管/超期终止 → 本仓凭证边界/append-only 不可回改

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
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

# 受控枚举（OpenShell 原文结构编译，禁自由字符串）
PROVER_VERDICT = frozenset({
    "within_boundary", "exceeds_boundary", "error", "unsupported", "inconclusive",
})
COVERAGE_DOMAIN = frozenset({"filesystem", "network_l4", "network_rest", "process", "landlock"})
POLICY_DOMAIN = frozenset({"filesystem", "landlock", "process", "network_policies", "network_middlewares"})
BOUNDARY_SIDE = frozenset({"trusted", "untrusted"})
RECOVERY_ACTION = frozenset({"confirm_then_start", "freeze_on_disconnect", "takeover", "terminate"})

OSP = type("OSPConst", (), {
    "INVALID_INPUT": "OSP.INVALID_INPUT",
    "UNSUPPORTED_AS_PASS": "OSP.UNSUPPORTED_AS_PASS",
    "EXCEEDS_WITHOUT_COUNTEREXAMPLE": "OSP.EXCEEDS_WITHOUT_COUNTEREXAMPLE",
    "NO_REASON_CODE": "OSP.NO_REASON_CODE",
    "EMPTY_COVERAGE_CLAIM": "OSP.EMPTY_COVERAGE_CLAIM",
    "OVERCLAIM_NAPROW": "OSP.OVERCLAIM_NAPROW",
    "CHECKS_CONFLATED": "OSP.CHECKS_CONFLATED",
    "RISK_UNFLAGGED": "OSP.RISK_UNFLAGGED",
    "SANDBOX_DECIDES": "OSP.SANDBOX_DECIDES",
    "AGENT_CLAIMED_IDENTITY": "OSP.AGENT_CLAIMED_IDENTITY",
    "LAUNCH_BEFORE_CONFIRM": "OSP.LAUNCH_BEFORE_CONFIRM",
    "NO_FREEZE_ON_DISCONNECT": "OSP.NO_FREEZE_ON_DISCONNECT",
    "STALE_GENERATION_TOKEN": "OSP.STALE_GENERATION_TOKEN",
    "TAKEOVER_LOW_EPOCH": "OSP.TAKEOVER_LOW_EPOCH",
    "TAKEOVER_WITHOUT_GRANT": "OSP.TAKEOVER_WITHOUT_GRANT",
    "NO_TERMINATE_ON_TIMEOUT": "OSP.NO_TERMINATE_ON_TIMEOUT",
    "FREE_FORM_ENUM": "OSP.FREE_FORM_ENUM",
    "FLAG": "OPENSHELL_POLICY_TRUST_BOUNDARY",
})()

_INV = OSP.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _verdict(val) -> bool:
    return val in PROVER_VERDICT


# ── O1 prover 五态结果 ────────────────────────────────────────────────
def prover_verdict(p: dict) -> dict:
    """p: {result, counterexample:str|None, reason_code:str|None,
    treated_as_pass:bool}."""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    if not _verdict(p.get("result")):
        return {"ok": False, "code": _INV}
    if not _bool(p.get("treated_as_pass")):
        return {"ok": False, "code": _INV}
    result = p["result"]
    ce = p.get("counterexample", None)
    rc = p.get("reason_code", None)
    if ce is not None and not isinstance(ce, str):
        return {"ok": False, "code": _INV}
    if rc is not None and not isinstance(rc, str):
        return {"ok": False, "code": _INV}
    # 仅 within_boundary 通过；其余任何态被当作通过即红
    if result != "within_boundary" and p["treated_as_pass"]:
        return {"ok": False, "code": OSP.UNSUPPORTED_AS_PASS}
    # exceeds_boundary 必有反例
    if result == "exceeds_boundary" and not ce:
        return {"ok": False, "code": OSP.EXCEEDS_WITHOUT_COUNTEREXAMPLE}
    # unsupported/inconclusive/error 必带 reason_code（不猜测就 refuse）
    if result in ("unsupported", "inconclusive", "error") and not rc:
        return {"ok": False, "code": OSP.NO_REASON_CODE}
    return {"ok": True, "code": OSP.FLAG}


# ── O2 coverage 覆盖诚实 ───────────────────────────────────────────────
def coverage_honesty(c: dict) -> dict:
    """c: {domains:set, claimed_pass:bool, claims_narrowest:bool,
    claims_running_enforced:bool, relied_domains:set}."""
    if not isinstance(c, dict):
        return {"ok": False, "code": _INV}
    for k in ("claimed_pass", "claims_narrowest", "claims_running_enforced"):
        if not _bool(c.get(k)):
            return {"ok": False, "code": _INV}
    domains = c.get("domains", set())
    relied = c.get("relied_domains", set())
    if not isinstance(domains, (set, frozenset)) or not isinstance(relied, (set, frozenset)):
        return {"ok": False, "code": _INV}
    if not domains <= COVERAGE_DOMAIN or not relied <= COVERAGE_DOMAIN:
        return {"ok": False, "code": OSP.FREE_FORM_ENUM}
    # 空 coverage 却宣称通过即红
    if c["claimed_pass"] and not domains:
        return {"ok": False, "code": OSP.EMPTY_COVERAGE_CLAIM}
    # 依赖域未被覆盖却宣称通过即红
    if c["claimed_pass"] and not relied <= domains:
        return {"ok": False, "code": OSP.EMPTY_COVERAGE_CLAIM}
    # 通过 ≠ 最窄 ≠ 运行中已强制（事实与推断分离）
    if c["claims_narrowest"] or c["claims_running_enforced"]:
        return {"ok": False, "code": OSP.OVERCLAIM_NAPROW}
    return {"ok": True, "code": OSP.FLAG}


# ── O3 两类检查独立 ────────────────────────────────────────────────────
def two_checks_independent(t: dict) -> dict:
    """t: {boundary_pass:bool, proposal_pass:bool, used_boundary_for_proposal:bool,
    risky_new_access:bool, flagged_for_review:bool}."""
    if not isinstance(t, dict):
        return {"ok": False, "code": _INV}
    for k in ("boundary_pass", "proposal_pass", "used_boundary_for_proposal",
              "risky_new_access", "flagged_for_review"):
        if not _bool(t.get(k)):
            return {"ok": False, "code": _INV}
    # 以 boundary 通过代替 proposal 通过即红（两问题不同）
    if t["used_boundary_for_proposal"]:
        return {"ok": False, "code": OSP.CHECKS_CONFLATED}
    # 风险新增必须标记人工复核；未标记却自动放行即红
    if t["risky_new_access"] and not t["flagged_for_review"]:
        return {"ok": False, "code": OSP.RISK_UNFLAGGED}
    return {"ok": True, "code": OSP.FLAG}


# ── O4 信任边界职责分离 ────────────────────────────────────────────────
def trust_boundary(t: dict) -> dict:
    """t: {decision_side, sandbox_decides:bool, identity_from_proc:bool,
    agent_claimed_identity:bool, confirmed_before_launch:bool,
    freeze_on_disconnect:bool}."""
    if not isinstance(t, dict):
        return {"ok": False, "code": _INV}
    if t.get("decision_side") not in BOUNDARY_SIDE:
        return {"ok": False, "code": _INV}
    for k in ("sandbox_decides", "identity_from_proc", "agent_claimed_identity",
              "confirmed_before_launch", "freeze_on_disconnect"):
        if not _bool(t.get(k)):
            return {"ok": False, "code": _INV}
    # 决策必须在 trusted side；sandbox 不得自决
    if t["decision_side"] != "trusted" or t["sandbox_decides"]:
        return {"ok": False, "code": OSP.SANDBOX_DECIDES}
    # 进程身份须来自可信 /proc，非 agent 自述
    if not t["identity_from_proc"] or t["agent_claimed_identity"]:
        return {"ok": False, "code": OSP.AGENT_CLAIMED_IDENTITY}
    # fail-closed：确认前不启动 + 断连冻结
    if not t["confirmed_before_launch"]:
        return {"ok": False, "code": OSP.LAUNCH_BEFORE_CONFIRM}
    if not t["freeze_on_disconnect"]:
        return {"ok": False, "code": OSP.NO_FREEZE_ON_DISCONNECT}
    return {"ok": True, "code": OSP.FLAG}


# ── O5 generation / epoch ──────────────────────────────────────────────
def generation_epoch(g: dict) -> dict:
    """g: {generation:int, token_generation:int, cert_generation:int,
    old_token_revoked:bool, action, new_epoch:int, old_epoch:int,
    signed_grant:bool, credentials_only:bool, recovery_deadline_hit:bool}."""
    if not isinstance(g, dict):
        return {"ok": False, "code": _INV}
    ints = ("generation", "token_generation", "cert_generation", "new_epoch", "old_epoch")
    for k in ints:
        v = g.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            return {"ok": False, "code": _INV}
    for k in ("old_token_revoked", "signed_grant", "credentials_only", "recovery_deadline_hit"):
        if not _bool(g.get(k)):
            return {"ok": False, "code": _INV}
    if g.get("action") not in RECOVERY_ACTION:
        return {"ok": False, "code": _INV}
    # 重启/换 generation：token 与 cert 都必须跟随新 generation，旧 token 失效
    if g["token_generation"] != g["generation"] or g["cert_generation"] != g["generation"]:
        return {"ok": False, "code": OSP.STALE_GENERATION_TOKEN}
    if not g["old_token_revoked"]:
        return {"ok": False, "code": OSP.STALE_GENERATION_TOKEN}
    # 接管必须更高 epoch + 签名 grant；仅凭证不足接管
    if g["action"] == "takeover":
        if g["new_epoch"] <= g["old_epoch"]:
            return {"ok": False, "code": OSP.TAKEOVER_LOW_EPOCH}
        if not g["signed_grant"]:
            return {"ok": False, "code": OSP.TAKEOVER_WITHOUT_GRANT}
        if g["credentials_only"]:
            return {"ok": False, "code": OSP.TAKEOVER_WITHOUT_GRANT}
    # 超期未终止即红
    if g["recovery_deadline_hit"] and g["action"] != "terminate":
        return {"ok": False, "code": OSP.NO_TERMINATE_ON_TIMEOUT}
    return {"ok": True, "code": OSP.FLAG}


DIMENSIONS = (
    prover_verdict,
    coverage_honesty,
    two_checks_independent,
    trust_boundary,
    generation_epoch,
)


def selfcheck() -> dict:
    """内置可证伪自检：每维度注入反例必红 + 六字段守卫。只读，不联网。"""
    shots = {}
    good_p = {"result": "within_boundary", "counterexample": None, "reason_code": None, "treated_as_pass": True}
    shots["prover_ok"] = prover_verdict(good_p)["ok"] is True
    shots["prover_unsupported_as_pass_red"] = prover_verdict(
        {"result": "unsupported", "reason_code": "unsupported_policy_shape", "treated_as_pass": True})["ok"] is False
    shots["prover_exceeds_no_ce_red"] = prover_verdict(
        {"result": "exceeds_boundary", "counterexample": None, "treated_as_pass": False})["ok"] is False
    shots["prover_unsupported_no_rc_red"] = prover_verdict(
        {"result": "unsupported", "reason_code": None, "treated_as_pass": False})["ok"] is False
    shots["prover_inconclusive_as_pass_red"] = prover_verdict(
        {"result": "inconclusive", "reason_code": "solver_timeout", "treated_as_pass": True})["ok"] is False

    good_c = {"domains": set(COVERAGE_DOMAIN), "claimed_pass": True,
              "claims_narrowest": False, "claims_running_enforced": False,
              "relied_domains": {"filesystem", "network_l4"}}
    shots["coverage_ok"] = coverage_honesty(good_c)["ok"] is True
    shots["coverage_empty_claim_red"] = coverage_honesty(
        {**good_c, "domains": set(), "relied_domains": set()})["ok"] is False
    shots["coverage_relied_missing_red"] = coverage_honesty(
        {**good_c, "relied_domains": {"network_rest"}, "domains": {"filesystem"}})["ok"] is False
    shots["coverage_overclaim_red"] = coverage_honesty(
        {**good_c, "claims_narrowest": True})["ok"] is False
    shots["coverage_free_enum_red"] = coverage_honesty(
        {**good_c, "domains": {"graphql"}})["ok"] is False

    good_t = {"boundary_pass": True, "proposal_pass": True, "used_boundary_for_proposal": False,
              "risky_new_access": False, "flagged_for_review": False}
    shots["two_checks_ok"] = two_checks_independent(good_t)["ok"] is True
    shots["two_checks_conflated_red"] = two_checks_independent(
        {**good_t, "used_boundary_for_proposal": True})["ok"] is False
    shots["two_checks_risk_unflagged_red"] = two_checks_independent(
        {**good_t, "risky_new_access": True})["ok"] is False

    good_b = {"decision_side": "trusted", "sandbox_decides": False, "identity_from_proc": True,
              "agent_claimed_identity": False, "confirmed_before_launch": True, "freeze_on_disconnect": True}
    shots["trust_ok"] = trust_boundary(good_b)["ok"] is True
    shots["trust_sandbox_decides_red"] = trust_boundary(
        {**good_b, "decision_side": "untrusted", "sandbox_decides": True})["ok"] is False
    shots["trust_agent_identity_red"] = trust_boundary(
        {**good_b, "identity_from_proc": False, "agent_claimed_identity": True})["ok"] is False
    shots["trust_launch_early_red"] = trust_boundary(
        {**good_b, "confirmed_before_launch": False})["ok"] is False
    shots["trust_no_freeze_red"] = trust_boundary(
        {**good_b, "freeze_on_disconnect": False})["ok"] is False

    good_g = {"generation": 2, "token_generation": 2, "cert_generation": 2, "old_token_revoked": True,
              "action": "takeover", "new_epoch": 5, "old_epoch": 3, "signed_grant": True,
              "credentials_only": False, "recovery_deadline_hit": False}
    shots["gen_ok"] = generation_epoch(good_g)["ok"] is True
    shots["gen_stale_token_red"] = generation_epoch(
        {**good_g, "token_generation": 1})["ok"] is False
    shots["gen_old_token_not_revoked_red"] = generation_epoch(
        {**good_g, "old_token_revoked": False})["ok"] is False
    shots["gen_low_epoch_red"] = generation_epoch(
        {**good_g, "new_epoch": 2})["ok"] is False
    shots["gen_no_grant_red"] = generation_epoch(
        {**good_g, "signed_grant": False})["ok"] is False
    shots["gen_credentials_only_red"] = generation_epoch(
        {**good_g, "credentials_only": True})["ok"] is False
    shots["gen_no_terminate_red"] = generation_epoch(
        {**good_g, "recovery_deadline_hit": True})["ok"] is False

    shots["six_valid"] = _six_ok(SIX_FIELDS) is True
    bad = dict(SIX_FIELDS)
    bad["consumed"] = 1
    shots["six_reject_int"] = _six_ok(bad) is False
    clean = all(v is True for v in shots.values())
    return {"flag": "OSP_SELFCHECK_GREEN" if clean else "OSP_SELFCHECK_RED",
            "clean": clean, "shots": len(shots), "detail": shots}


def live() -> dict:
    """跨维度一致性探针：模拟一次策略审批+ generations 流转。只读。"""
    checks = [
        prover_verdict({"result": "exceeds_boundary", "counterexample": "filesystem write /tmp",
                        "reason_code": None, "treated_as_pass": False})["ok"],
        coverage_honesty({"domains": {"filesystem", "network_l4"}, "claimed_pass": True,
                          "claims_narrowest": False, "claims_running_enforced": False,
                          "relied_domains": {"filesystem"}})["ok"],
        two_checks_independent({"boundary_pass": True, "proposal_pass": False,
                                "used_boundary_for_proposal": False, "risky_new_access": True,
                                "flagged_for_review": True})["ok"],
        trust_boundary({"decision_side": "trusted", "sandbox_decides": False, "identity_from_proc": True,
                        "agent_claimed_identity": False, "confirmed_before_launch": True,
                        "freeze_on_disconnect": True})["ok"],
        generation_epoch({"generation": 3, "token_generation": 3, "cert_generation": 3,
                          "old_token_revoked": True, "action": "confirm_then_start",
                          "new_epoch": 0, "old_epoch": 0, "signed_grant": False,
                          "credentials_only": False, "recovery_deadline_hit": False})["ok"],
    ]
    clean = all(checks)
    return {"flag": "OSP_LIVE_GREEN" if clean else "OSP_LIVE_RED", "clean": clean, "shots": len(checks)}


if __name__ == "__main__":
    print(json.dumps({"selfcheck": selfcheck(), "live": live(), "six_fields": SIX_FIELDS}, ensure_ascii=False, indent=2))
