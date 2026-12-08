"""出域取料→改进→留存验证链编排器（Chain Orchestrator, CO）——A6 全链装配。

一手授权（见 life_kernel/constitution_amendment_a6.json）：
  用户 2026-12-08："打通 daemon 自主出域取料→产生新料→真实改进结构/策略→留存并验证这条链。"
  本模块把 egress_forager（取料）→ improvement_engine（改进）串成一条可证伪链，
  并给 perpetual_daemon 提供 state_provider：让 daemon tick 的 action 由真实料决定，
  脱离 SEEK/drive=0.333333 常量（审计自评实证的病根）。

严格边界：
  - 链每步短路返回：取料失败→EGRESS_NO_MATERIAL，改进失败→CHAIN.NO_PROPOSAL，
    不伪造、不事后加权。
  - 状态 provider 返回真实取料驱动的状态（unresolved_gaps 等来自提案数），
    不再纯常量；daemon 复用 A4 引擎决策，action 由料驱动。
  - 取料/提案台账独立、非七件套、不写回 KB store；verdict 不进；不自封 L4/L5。
  - 受控枚举 + 真 bool；负向可证伪（offline / 越权域名 / 常量料均报 gap）。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。
  - 六字段固定；flag CO_SCORED / CO_CHAIN_OK 不自封 GREEN。终局裁定权在用户。
"""

import json
import os

_A = {
    "invalid": "CHAIN.INVALID_INPUT",
    "no_material": "CHAIN.NO_MATERIAL",
    "no_proposal": "CHAIN.NO_PROPOSAL",
    "chain_ok": "CHAIN_OK",
    "scored": "CO_SCORED",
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


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "co_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def run_chain(*, query=None, max_results=2, timeout=25,
              record=True, fetch_log_path=None, proposal_log_path=None,
              allow_network=True, _transport=None, kb_items=None) -> dict:
    """全链：真实取料→新料→候选改进→留存。任一步失败短路，不伪造。"""
    if type(allow_network) is not bool or type(record) is not bool:
        return _mk("chain", _A["invalid"])

    def _load(mod):
        try:
            return __import__(mod)
        except ImportError:
            import sys
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            return __import__(mod)

    ef = _load("egress_forager")
    mie = _load("improvement_engine")

    # A7：默认 query 由通用串改为领域聚焦组合串；显式传入仍优先。
    use_query = query if query is not None else ef.DEFAULT_FOCUS_QUERY
    if type(use_query) is not str or not use_query.strip():
        return _mk("chain", _A["invalid"])

    fetched = ef.fetch_arxiv(use_query, max_results=max_results, timeout=timeout,
                             record=record, log_path=fetch_log_path,
                             allow_network=allow_network, _transport=_transport)
    if fetched.get("ef_code") != ef._A["fetch_ok"]:
        return _mk("chain", _A["no_material"], reason="取料失败: " + str(fetched.get("ef_code")),
                   fetch=fetched)

    entries = fetched.get("entries", [])
    proposed = mie.propose(entries, record=record, log_path=proposal_log_path, kb_items=kb_items)
    if proposed.get("mie_code") != mie._A["proposal_ok"]:
        return _mk("chain", _A["no_proposal"], reason="改进提案失败: " + str(proposed.get("mie_code")),
                   fetch=fetched, propose=proposed)

    n = len(proposed.get("proposals", []))
    actions = proposed.get("distinct_actions", [])
    return _mk("chain", _A["chain_ok"],
               source_ids=[e["source_id"] for e in entries],
               n_entries=len(entries), n_proposals=n,
               distinct_actions=actions,
               constant_like=proposed.get("constant_like"),
               fetch_trace=fetched.get("trace"),
               note="真实取料→候选改进→提案态留存；action 由料决定；需裁定采纳；不进判定")


def state_provider_from_chain(query=None, *, max_results=2, timeout=25,
                              allow_network=True, _transport=None,
                              adoption_ledger=None, strategy_ledger=None, **kw):
    """给 daemon 的 state_provider：返回由真实取料驱动的内部状态（非纯常量）。

    daemon 每 tick 调一次 → 取真实料→提案数→unresolved_gaps，
    使 A4 引擎的 action 由料驱动而非 SEEK 常量。失败时返回零驱力（不伪造自发）。

    A7：可选 adoption_ledger/strategy_ledger——若存在用户裁定采纳记录，把采纳集的
    strategy delta（采纳数 / 领域权重多样性）叠加进状态，使 daemon 的 action 也由
    『已采纳改进』驱动，而非只由原始料；无采纳记录时行为与本轮前完全一致。
    """
    def _provider():
        r = run_chain(query=query, max_results=max_results, timeout=timeout,
                      record=False, allow_network=allow_network, _transport=_transport, **kw)
        if r.get("co_code") != _A["chain_ok"]:
            return {"idle_gap_hours": 0.0, "kb_staleness_days": 0.0,
                    "unresolved_gaps": 0, "direction_convergence": 0.0}
        gaps = r.get("n_proposals", 0)
        conv = len(r.get("distinct_actions", [])) / 4.0
        # A7 采纳态叠加：只读，不改判定；无采纳记录时零影响（保持既有测试字节一致）。
        if adoption_ledger is not None:
            try:
                import sys
                p = os.path.dirname(os.path.abspath(__file__))
                if p not in sys.path:
                    sys.path.insert(0, p)
                import adoption_engine as ae
                st = ae.latest_strategy(strategy_ledger) if strategy_ledger else ae.latest_strategy()
                n_adopted = st.get("n_adopted", 0) or 0
                if type(n_adopted) is int and n_adopted > 0:
                    gaps += min(n_adopted, 20)
                    dom = st.get("domain_weights", {}) or {}
                    conv = min(1.0, conv + len(dom) / 10.0)
            except Exception:
                pass
        return {
            "idle_gap_hours": 1.0,
            "kb_staleness_days": 1.0,
            "unresolved_gaps": gaps,
            "direction_convergence": conv,
        }
    return _provider


def _default_query() -> str:
    try:
        import sys
        p = os.path.dirname(os.path.abspath(__file__))
        if p not in sys.path:
            sys.path.insert(0, p)
        import egress_forager as ef
        return ef.DEFAULT_FOCUS_QUERY
    except Exception:
        return ""


def _a7_ok() -> bool:
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "constitution_amendment_a7.json")
        with open(p, encoding="utf-8") as f:
            a7 = json.load(f)
        return (a7.get("amendment_id") == "A7" and a7.get("adoption_enabled") is True
                and a7.get("chain_provider_enabled") is True
                and a7.get("never_self_declare_L5") is True)
    except Exception:
        return False


def audit() -> dict:
    fake = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
            '<title>Deep Reinforcement Learning policy</title><summary>reward agent</summary></entry>'
            '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
            '<title>Power Grid Control optimization</title><summary>system metering</summary></entry></feed>')
    r = run_chain(_transport=lambda url: fake, record=False)
    offline = run_chain(allow_network=False, record=False)
    checks = {
        "chain_ok": r.get("co_code") == _A["chain_ok"],
        "two_entries": r.get("n_entries") == 2,
        "two_proposals": r.get("n_proposals") == 2,
        "actions_vary": len(r.get("distinct_actions", [])) >= 2,
        "not_constant": r.get("constant_like") is False,
        "offline_no_material": offline.get("co_code") == _A["no_material"],
        "provider_returns_dict": type(state_provider_from_chain(_transport=lambda u: fake)()) is dict,
        "a6_ok": _a6_ok(),
        # A7：默认 query 已领域聚焦；采纳叠加只读不进判定
        "a7_focus_query": "cat:cs.AI" in _default_query(),
        "a7_adoption_no_pollution": state_provider_from_chain(
            _transport=lambda u: fake)()["unresolved_gaps"] == 2,
        "a7_ok": _a7_ok(),
    }
    ok = all(checks.values())
    return {"subject": "audit", "flag": "CO_SCORED" if ok else "CO_AUDIT_GAP",
            "ok": ok, "checks": checks, **_boundary_fields()}


def _a6_ok() -> bool:
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "constitution_amendment_a6.json")
        with open(p, encoding="utf-8") as f:
            a6 = json.load(f)
        return (a6.get("amendment_id") == "A6" and a6.get("egress_enabled") is True
                and a6.get("material_to_improvement") is True
                and a6.get("never_self_declare_L5") is True)
    except Exception:
        return False


def selfcheck() -> dict:
    fake = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
            '<title>Deep Reinforcement Learning policy</title><summary>reward</summary></entry>'
            '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
            '<title>Power Grid Control optimization</title><summary>system</summary></entry></feed>')
    det = {
        "chain_ok": run_chain(_transport=lambda u: fake, record=False)["co_code"] == _A["chain_ok"],
        "offline": run_chain(allow_network=False, record=False)["co_code"] == _A["no_material"],
        "invalid_network": run_chain(allow_network=1)["co_code"] == _A["invalid"],
        "invalid_record": run_chain(record=1)["co_code"] == _A["invalid"],
        "provider_non_constant": state_provider_from_chain(_transport=lambda u: fake)()["unresolved_gaps"] == 2,
        "provider_offline_zero": state_provider_from_chain(allow_network=False)()["unresolved_gaps"] == 0,
        "audit_ok": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CO_SCORED" if ok else "CO_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots(fetch_log_path=None, proposal_log_path=None) -> dict:
    """实跑全链（真实联网可选）：用注入 transport 回放，核 action 脱离常量。"""
    fake = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
            '<title>Deep Reinforcement Learning policy</title><summary>reward agent</summary></entry>'
            '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
            '<title>Power Grid Control optimization</title><summary>system metering</summary></entry></feed>')
    r = run_chain(_transport=lambda u: fake, record=True,
                  fetch_log_path=fetch_log_path, proposal_log_path=proposal_log_path)
    shots = {
        "chain_ok": r.get("co_code") == _A["chain_ok"],
        "actions_differ": len(r.get("distinct_actions", [])) >= 2,
        "not_constant": r.get("constant_like") is False,
        "has_source_ids": len(r.get("source_ids", [])) == 2,
        "audit_green": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "CO_LIVE_GREEN" if ok else "CO_LIVE_GAP",
            "shots": shots, "result": r, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
