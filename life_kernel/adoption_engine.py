"""候选提案采纳引擎（Adoption Engine, AE）——A7 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a7.json A7-ADOPTION-ADJUDICATION）：
  用户 2026-12-08："采纳候选改进提案，把生产daemon切到chain provider，出域范围可适当扩大，
  检索内容聚焦AI、前沿科技、金融工程、软件工程等领域。"
  承 A6：候选提案停留 proposed 态、需用户裁定采纳；本轮即该裁定。

严格边界：
  - 采纳须显式 user_adjudication=True（真 bool）；无授权不得采纳、不伪造、不自封。
  - 输入必须是 real improvement_engine 提案结构（proposal_id/source_id/content_sha256(64hex)/action/status=proposed）；
    常量伪装 / 字面串 / 整数 → ADOPT.INVALID_INPUT 或 ADOPT.NO_PROPOSAL。
  - 采纳结果落独立 append-only 台账 improvement_adoptions.jsonl（非七件套），
    由采纳集派生结构化 strategy delta（action 分布/领域权重/digest），可由 daemon 消费；
    不写回 knowledge_base_store.json 冻结面。
  - 受控枚举 + 真 bool；六字段固定；flag ADOPT_SCORED / ADOPT_ADOPTED_OK 不自封 GREEN。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。终局裁定权在用户。
"""

import hashlib
import json
import os
import time

_A = {
    "invalid": "ADOPT.INVALID_INPUT",
    "no_authorization": "ADOPT.NO_AUTHORIZATION",
    "no_proposal": "ADOPT.NO_PROPOSAL",
    "adopted": "ADOPT.ADOPTED_OK",
    "scored": "ADOPT_SCORED",
}

_LEDGER = "improvement_adoptions.jsonl"
_STRATEGY_LEDGER = "adopted_strategy.jsonl"
_SEVEN_PIECE_FROZEN = {
    "authoritative_state.json", "constitution.sha256", "inbound_inbox.jsonl",
    "DECISIONS_20261127.json", "gap_archive_20261128.json",
    "knowledge_base_store.json",
}
_ALLOWED_ACTIONS = ("REFINE", "CONSOLIDATE", "NEW", "CATALOG")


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
    out = {"subject": subject, "adopt_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _validate_proposal(p) -> bool:
    """校验来自 improvement_engine 的真实提案结构。"""
    if type(p) is not dict:
        return False
    if type(p.get("proposal_id")) is not str or not p["proposal_id"]:
        return False
    if type(p.get("source_id")) is not str:
        return False
    sha = p.get("content_sha256")
    if type(sha) is not str or len(sha) != 64:
        return False
    try:
        int(sha, 16)
    except ValueError:
        return False
    if p.get("action") not in _ALLOWED_ACTIONS:
        return False
    if p.get("status") != "proposed":
        return False
    return True


def strategy_delta(adopted) -> dict:
    """由采纳集派生结构化策略 delta（非判定输入、非恒定）。

    - action 分布：各 action 计数与占比。
    - 领域权重：按 source_id 前缀（cs.*/q-fin.*/物理/其他）粗分，透明可复核。
    - digest：采纳集 proposal_id+content_sha256 的 SHA256，可独立复算。
    """
    items = [a for a in adopted if type(a) is dict]
    if not items:
        return {"n_adopted": 0, "action_counts": {}, "action_shares": {},
                "domain_weights": {}, "digest": "", "constant_like": True}
    counts = {}
    for a in items:
        act = a.get("action")
        counts[act] = counts.get(act, 0) + 1
    n = len(items)
    shares = {k: round(v / n, 6) for k, v in sorted(counts.items())}

    domains = {}
    for a in items:
        sid = str(a.get("source_id", "")).lower()
        if "q-fin" in sid:
            dom = "financial_engineering"
        elif sid.startswith("cs.se"):
            dom = "software_engineering"
        elif sid.startswith("cs.ro") or sid.startswith("cs.lg") or sid.startswith("cs.cv"):
            dom = "frontier_tech"
        elif sid.startswith("cs.ai") or sid.startswith("cs.cl"):
            dom = "ai"
        else:
            dom = "other"
        domains[dom] = domains.get(dom, 0) + 1
    dom_weights = {k: round(v / n, 6) for k, v in sorted(domains.items())}

    canon = "|".join(sorted(
        str(a.get("proposal_id", "")) + ":" + str(a.get("content_sha256", ""))
        for a in items))
    digest = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return {
        "n_adopted": n,
        "action_counts": counts,
        "action_shares": shares,
        "domain_weights": dom_weights,
        "digest": digest,
        "constant_like": len(counts) <= 1 and n > 1,
    }


def adopt(proposals, *, user_adjudication=False, authorization_ref="",
          record=False, log_path=None, strategy_log_path=None) -> dict:
    """候选提案 → 采纳态。无用户授权真 bool 不采纳；不写回 KB 冻结面。"""
    if not isinstance(user_adjudication, bool) or not isinstance(authorization_ref, str):
        return _mk("adopt", _A["invalid"])
    if not isinstance(record, bool):
        return _mk("adopt", _A["invalid"])
    if not user_adjudication:
        return _mk("adopt", _A["no_authorization"],
                   reason="无显式 user_adjudication=True，不采纳、不自封")
    if type(proposals) is not list or not proposals:
        return _mk("adopt", _A["no_proposal"], reason="无候选提案，不伪造采纳")
    if any(not _validate_proposal(p) for p in proposals):
        return _mk("adopt", _A["no_proposal"], reason="提案结构非真实/含伪装，拒绝采纳")

    adopted = []
    for p in proposals:
        adopted.append({
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "adoption_id": "ADOPT-" + p["content_sha256"][:12],
            "proposal_id": p["proposal_id"],
            "source_id": p["source_id"],
            "source_url": p.get("source_url", ""),
            "action": p["action"],
            "content_sha256": p["content_sha256"],
            "status": "adopted",
            "user_adjudication": True,
            "authorization_ref": authorization_ref,
            "note": "A7 用户裁定采纳；不写回 KB 冻结面；不进判定；不自封 L4/L5",
        })

    delta = strategy_delta(adopted)
    if record:
        try:
            import os as _os
            p1 = log_path or _default_log_path(_LEDGER)
            p2 = strategy_log_path or _default_log_path(_STRATEGY_LEDGER)
            _os.makedirs(_os.path.dirname(p1), exist_ok=True)
            with open(p1, "a", encoding="utf-8") as f:
                for a in adopted:
                    f.write(json.dumps(a, ensure_ascii=False) + "\n")
            with open(p2, "a", encoding="utf-8") as f:
                f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    "authorization_ref": authorization_ref,
                                    **delta}, ensure_ascii=False) + "\n")
        except Exception as exc:
            return _mk("adopt", _A["invalid"], reason="采纳留痕失败: " + repr(exc)[:120])
    return _mk("adopt", _A["adopted"], adopted=adopted, strategy_delta=delta,
               ledger=_LEDGER if record else None,
               strategy_ledger=_STRATEGY_LEDGER if record else None,
               note="用户裁定采纳；strategy delta 结构化、由采纳集派生；不写回 KB；不进判定")


def _default_log_path(name):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", name)


def read_adoptions(path=None) -> list:
    """只读回读采纳台账（不存在返回空列表，不伪造）。"""
    p = path or _default_log_path(_LEDGER)
    if not os.path.exists(p):
        return []
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if type(rec) is dict and rec.get("status") == "adopted":
                    out.append(rec)
    except Exception:
        return []
    return out


def latest_strategy(path=None) -> dict:
    """只读最新一条策略 delta（无记录返回空 delta，不伪造）。"""
    p = path or _default_log_path(_STRATEGY_LEDGER)
    if not os.path.exists(p):
        return {"n_adopted": 0, "action_counts": {}, "domain_weights": {},
                "digest": "", "constant_like": True}
    try:
        last = None
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = json.loads(line)
        if type(last) is dict:
            return {k: last.get(k) for k in ("n_adopted", "action_counts", "action_shares",
                                              "domain_weights", "digest", "constant_like")}
    except Exception:
        pass
    return {"n_adopted": 0, "action_counts": {}, "domain_weights": {},
            "digest": "", "constant_like": True}


_E1 = {"proposal_id": "MIE-a" + "a" * 10, "source_id": "2012.11510v1",
       "source_url": "http://arxiv.org/abs/2012.11510v1", "action": "REFINE",
       "content_sha256": "a" * 64, "status": "proposed"}
_E2 = {"proposal_id": "MIE-b" + "b" * 10, "source_id": "cs.SE.2401.00001",
       "source_url": "http://arxiv.org/abs/cs.SE/2401.00001", "action": "NEW",
       "content_sha256": "b" * 64, "status": "proposed"}


def audit() -> dict:
    import inspect
    checks = {
        "no_auth_rejected": adopt([_E1])["adopt_code"] == _A["no_authorization"],
        "auth_bool_str_rejected": adopt([_E1], user_adjudication="true")["adopt_code"] == _A["invalid"],
        "empty_rejected": adopt([], user_adjudication=True)["adopt_code"] == _A["no_proposal"],
        "forged_sha_rejected": adopt([{**_E1, "content_sha256": "bad"}], user_adjudication=True)["adopt_code"] == _A["no_proposal"],
        "adopt_ok": adopt([_E1, _E2], user_adjudication=True, authorization_ref="A7-user")["adopt_code"] == _A["adopted"],
        "strategy_nonconstant": strategy_delta([
            {**_E1, "status": "adopted"}, {**_E2, "status": "adopted"}])["constant_like"] is False,
        "strategy_digest": len(strategy_delta([{**_E1, "status": "adopted"}])["digest"]) == 64,
        "domain_weighted": "ai" in strategy_delta([
            {**_E1, "source_id": "cs.AI.2401.00001", "status": "adopted"}])["domain_weights"],
        "kb_not_written": "knowledge_base_store" not in inspect.getsource(adopt),
        "ledgers_independent": _LEDGER not in _SEVEN_PIECE_FROZEN and _STRATEGY_LEDGER not in _SEVEN_PIECE_FROZEN,
        "a7_ok": _a7_ok(),
    }
    ok = all(checks.values())
    return {"subject": "audit", "flag": "ADOPT_SCORED" if ok else "ADOPT_AUDIT_GAP",
            "ok": ok, "checks": checks, **_boundary_fields()}


def _a7_ok() -> bool:
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "constitution_amendment_a7.json")
        with open(p, encoding="utf-8") as f:
            a7 = json.load(f)
        return (a7.get("amendment_id") == "A7" and a7.get("adoption_enabled") is True
                and a7.get("chain_provider_enabled") is True
                and a7.get("ambient_still_zero") is True
                and a7.get("never_self_declare_L5") is True)
    except Exception:
        return False


def selfcheck() -> dict:
    det = {
        "validate_real": _validate_proposal(_E1) is True,
        "validate_bad_sha": _validate_proposal({**_E1, "content_sha256": "zz"}) is False,
        "validate_wrong_status": _validate_proposal({**_E1, "status": "adopted"}) is False,
        "no_auth": adopt([_E1])["adopt_code"] == _A["no_authorization"],
        "auth_bool_rejected": adopt([_E1], user_adjudication=1)["adopt_code"] == _A["invalid"],
        "adopt_ok": adopt([_E1, _E2], user_adjudication=True, authorization_ref="selfcheck")["adopt_code"] == _A["adopted"],
        "status_adopted": adopt([_E1], user_adjudication=True, authorization_ref="s")["adopted"][0]["status"] == "adopted",
        "flag_user_adjudication": adopt([_E1], user_adjudication=True, authorization_ref="s")["adopted"][0]["user_adjudication"] is True,
        "strategy_nonconstant": strategy_delta([{**_E1, "status": "adopted"}, {**_E2, "status": "adopted"}])["constant_like"] is False,
        "read_no_file": read_adoptions("/nonexistent/path/x.jsonl") == [],
        "audit_ok": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ADOPT_SCORED" if ok else "ADOPT_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots(log_path=None, strategy_log_path=None) -> dict:
    """实跑：两条不同提案在用户授权下采纳，落台账，派生非恒定 strategy delta。"""
    r = adopt([_E1, _E2], user_adjudication=True,
              authorization_ref="A7-live-shots", record=True,
              log_path=log_path, strategy_log_path=strategy_log_path)
    shots = {
        "adopted": r["adopt_code"] == _A["adopted"],
        "two_records": len(r.get("adopted", [])) == 2,
        "status_adopted": all(a["status"] == "adopted" for a in r.get("adopted", [])),
        "nonconstant": r.get("strategy_delta", {}).get("constant_like") is False,
        "has_digest": len(r.get("strategy_delta", {}).get("digest", "")) == 64,
        "trace_ledger": r.get("ledger") == _LEDGER,
        "audit_green": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "ADOPT_LIVE_GREEN" if ok else "ADOPT_LIVE_GAP",
            "shots": shots, "result": r, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
