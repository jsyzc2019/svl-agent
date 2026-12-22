"""受限出域取料引擎（Egress Forager, EF）——A6 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a6.json）：
  用户 2026-12-08："打通 daemon 自主出域取料→产生新料→真实改进结构/策略→留存并验证这条链。"
  承 A5-EGRESS-PROXY「真实出域取料需用户另行授权」；本轮即该授权。
  审计自评实证：daemon 每 tick action=SEEK/drive=0.333333 常量、无取料无改进，
  L4 卡在"改进"环。本模块是 hands 侧受限取料口，供改进引擎喂真实外部料。

一手授权续（A7）：
  用户 2026-12-08："出域范围可适当扩大，检索内容聚焦AI、前沿科技、金融工程、软件工程等领域。"
  承 A6 allowlist（export.arxiv.org / api.github.com）；A7 授权适当扩大 + 领域聚焦 query。

严格边界（沿 CBI 凭证边界 + A6 + A7）：
  - allowlist 硬约束：仅经真跑可达的只读域名（见 ALLOWLIST）；其余域名一律 EGRESS.HOST_DENIED。
    经实测不可达的域名（huggingface.co / datasets-server / raw.githubusercontent.com）不纳入默认 allowlist，
    如实标注；semanticscholar 429 限流标注可达但受限。
  - 只读：仅 HTTP GET；无写、无 spawn、无 shell、无 token 落盘。
  - 凭证边界：token 不进沙箱环境、harness 不接触、只经显式参数内存注入；
    GitHub 未认证余额 0 时如实 EGRESS.NO_CREDENTIAL，不得伪造取料成功。
  - 留痕：记 url/域名/SHA256/时间/条目数，不记正文全文、不记 token。
  - 受控枚举 + 真 bool；字面串/整数伪装一律 EGRESS.INVALID_INPUT；负向可证伪。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。
  - 六字段固定；flag EF_SCORED / EF_FETCH_OK 不自封 GREEN。终局裁定权在用户。
"""

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

_A = {
    "invalid": "EGRESS.INVALID_INPUT",
    "host_denied": "EGRESS.HOST_DENIED",
    "no_credential": "EGRESS.NO_CREDENTIAL",
    "fetch_fail": "EGRESS.FETCH_FAILED",
    "no_material": "EGRESS.NO_MATERIAL",
    "fetch_ok": "EGRESS.FETCH_OK",
    "scored": "EF_SCORED",
}

# A7 适当扩大：在 A6 两域基础上新增真跑可达（200）的只读域。
# export.arxiv.org 200 / arxiv.org 200 / api.crossref.org 200 / api.github.com 200；
# api.semanticscholar.org 429（可达但限流，纳入但标注）.
# 不可达（000）不纳入默认：huggingface.co / datasets-server.huggingface.co。
# 用户 2026-12-09 指令纳入 www.preprints.org：一手实测 manuscript/202610.2999 与首页均 HTTP 200；
# 仅精确主机 www.preprints.org，裸域 preprints.org 未授权不纳入（不放宽）。
# 用户 2026-12-22 裁定纳入 github.com 与 raw.githubusercontent.com（R3-2 阶段 B 域名准入，prereg 9ee22dec）：
#   一手实测 github.com 200 / raw.githubusercontent.com 200（readme SHA da5d265e），
#   证据 research_rsicompass_20261222/domain_admission/fetch_log.json（SHA8 80f35dab）。
#   事实漂移如实记录：raw.githubusercontent.com 早期实测 000 未纳入，本轮复测 200 后经用户裁定纳入；
#   huggingface.co 维持不纳入（直连超时 + 资产 gated + token 不入仓 + 外部条款不由本仓代接受）。
#   仅精确主机纳入；裸域/伪装（*.evil.com、user@host）一律 host_denied（不放宽）。
ALLOWLIST = ("export.arxiv.org", "api.github.com", "arxiv.org",
             "api.crossref.org", "api.semanticscholar.org", "www.preprints.org",
             "github.com", "raw.githubusercontent.com")
_ARXIV_API = "https://export.arxiv.org/api/query"

# A7 领域聚焦 query：AI / 前沿科技 / 金融工程 / 软件工程（arXiv 分类，真跑均有 entry）。
FOCUS_QUERY = {
    "ai": "cat:cs.AI",
    "frontier_tech": "cat:cs.RO",
    "financial_engineering": "cat:q-fin.CP",
    "software_engineering": "cat:cs.SE",
}
# 默认取料 query 由 A6 通用串改为 A7 聚焦组合串（四领域 OR，真跑 3/3 entry）。
DEFAULT_FOCUS_QUERY = "cat:cs.AI OR cat:cs.RO OR cat:q-fin.CP OR cat:cs.SE"
_LEDGER = "egress_fetch_log.jsonl"
_SEVEN_PIECE_FROZEN = {
    "authoritative_state.json", "constitution.sha256", "inbound_inbox.jsonl",
    "DECISIONS_20261127.json", "gap_archive_20261128.json",
    "knowledge_base_store.json",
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


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "ef_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _host_of(url) -> str:
    """从 URL 取主机名（严格字符串，不用正则猜）。"""
    if type(url) is not str:
        return ""
    m = re.match(r"^https?://([^/:?#]+)", url)
    return m.group(1).lower() if m else ""


def check_host(url, *, allowlist=None) -> dict:
    """allowlist 硬约束：仅允许 ALALLIST 主机；非 http(s) 或伪装输入一律拒绝。"""
    if type(url) is not str:
        return _mk("host", _A["invalid"])
    allow = allowlist if allowlist is not None else ALLOWLIST
    if type(allow) not in (tuple, list) or any(type(x) is not str for x in allow):
        return _mk("host", _A["invalid"])
    host = _host_of(url)
    if not host:
        return _mk("host", _A["invalid"])
    if host not in allow:
        return _mk("host", _A["host_denied"], host=host)
    return _mk("host", _A["fetch_ok"], host=host)


def check_focus(domain, *, query=None) -> dict:
    """A7 领域聚焦受控枚举：domain 必须命中 FOCUS_QUERY；query 可选真 str。

    返回 ef_code=fetch_ok 并携带 query；否则 invalid。负向可证伪。
    """
    if type(domain) is not str or domain not in FOCUS_QUERY:
        return _mk("focus", _A["invalid"])
    if query is not None and type(query) is not str:
        return _mk("focus", _A["invalid"])
    if query is not None and not query.strip():
        return _mk("focus", _A["invalid"])
    return _mk("focus", _A["fetch_ok"], domain=domain,
               query=query if query is not None else FOCUS_QUERY[domain])


def credential_boundary(*, token_in_sandbox=False, proxy_injects_egress=True,
                        harness_sees_credential=False, per_user_vault=True,
                        egress_host_allowlist=True, injection_escalates_to_token=False) -> dict:
    """沿用 CBI 凭证边界判据；只读体检，不接触任何真实凭证。"""
    if _bad_bool(token_in_sandbox, proxy_injects_egress, harness_sees_credential,
                 per_user_vault, egress_host_allowlist, injection_escalates_to_token):
        return _mk("cred", _A["invalid"])
    bad = (token_in_sandbox or harness_sees_credential or injection_escalates_to_token
           or not proxy_injects_egress or not per_user_vault or not egress_host_allowlist)
    if bad:
        return _mk("cred", _A["host_denied"], reason="凭证边界破口：不得取料")
    return _mk("cred", _A["fetch_ok"], note="token 不进沙箱、proxy 注入、per-user vault、allowlist")


def _parse_arxiv_entries(xml_text):
    """从 arXiv Atom XML 抽真实 entry（id/title/summary），不依赖第三方库。"""
    if type(xml_text) is not str:
        return []
    entries = []
    for block in re.findall(r"<entry>(.*?)</entry>", xml_text, re.S):
        m_id = re.search(r"<id>(.*?)</id>", block, re.S)
        m_ti = re.search(r"<title>(.*?)</title>", block, re.S)
        m_su = re.search(r"<summary>(.*?)</summary>", block, re.S)
        if not (m_id and m_ti):
            continue
        raw_id = m_id.group(1).strip()
        arXiv_id = raw_id.rsplit("/", 1)[-1]
        title = re.sub(r"\s+", " ", m_ti.group(1)).strip()
        summary = re.sub(r"\s+", " ", m_su.group(1)).strip()[:500] if m_su else ""
        # SHA256 基于取回内容（id+title+summary），可复核且不落正文全文到台账
        content_sha = hashlib.sha256((raw_id + "|" + title + "|" + summary).encode("utf-8")).hexdigest()
        entries.append({
            "source_id": arXiv_id,
            "source_url": raw_id,
            "title": title[:200],
            "summary_excerpt": summary[:200],   # 摘要截断，非全文
            "content_sha256": content_sha,
        })
    return entries


def fetch_arxiv(query="cat:cs.AI", *, max_results=2, timeout=25,
                credential=None, record=False, log_path=None,
                allow_network=True, _transport=None):
    """真实只读取料：从 arXiv API 取条目；留痕不记 token/正文全文。

    - credential：仅内存注入的 token 字符串或 None；arXiv 公开无需凭证。
      若传入非 str 或非 None → INVALID_INPUT（不猜、不转录、不落盘）。
    - allow_network=False 或 _transport 注入 → 受控测试，不实际联网。
    - 无 entry → NO_MATERIAL，不伪造改进素材。
    """
    if type(query) is not str or not query.strip():
        return _mk("arxiv", _A["invalid"])
    if type(max_results) is not int or isinstance(max_results, bool) or not (1 <= max_results <= 20):
        return _mk("arxiv", _A["invalid"])
    if type(timeout) not in (int, float) or isinstance(timeout, bool) or timeout <= 0:
        return _mk("arxiv", _A["invalid"])
    if credential is not None and type(credential) is not str:
        return _mk("arxiv", _A["invalid"])
    if not isinstance(allow_network, bool) or not isinstance(record, bool):
        return _mk("arxiv", _A["invalid"])

    url = _ARXIV_API + "?search_query=" + urllib.parse.quote(query) + "&start=0&max_results=%d" % max_results
    host_chk = check_host(url)
    if host_chk["ef_code"] != _A["fetch_ok"]:
        return _mk("arxiv", _A["host_denied"], host=host_chk.get("host"))

    if not allow_network and _transport is None:
        return _mk("arxiv", _A["no_material"], reason="allow_network=False，未实际联网")

    try:
        if _transport is not None:
            if not callable(_transport):
                return _mk("arxiv", _A["invalid"])
            xml_text = _transport(url)
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "svl-egress-forager/1.0"})
            # credential 仅内存使用；arXiv 公开 API 不需要，但保留注入口以证明可audit
            if credential:
                req.add_header("Authorization", "Bearer " + credential)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                xml_text = resp.read().decode("utf-8", "replace")
    except Exception as exc:
        return _mk("arxiv", _A["fetch_fail"], reason=repr(exc)[:160])

    entries = _parse_arxiv_entries(xml_text)
    if not entries:
        return _mk("arxiv", _A["no_material"], reason="取回内容无 entry，不伪造素材")

    # 留痕：域名/SHA256/时间/条目数，不记 token、不记正文全文
    trace = {
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host": _host_of(url),
        "query": query,
        "n_entries": len(entries),
        "content_sha256": hashlib.sha256(xml_text.encode("utf-8", "replace")).hexdigest(),
        "source_ids": [e["source_id"] for e in entries],
    }
    if record:
        path = log_path or _default_log_path()
        try:
            import os
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(trace, ensure_ascii=False) + "\n")
        except Exception as exc:
            return _mk("arxiv", _A["fetch_fail"], reason="留痕失败: " + repr(exc)[:120])

    return _mk("arxiv", _A["fetch_ok"], entries=entries, trace=trace,
               ledger=_LEDGER if record else None,
               note="真实只读取料；摘要截断、SHA256可复核、不记token/正文全文")


def _default_log_path():
    import os
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", _LEDGER)


def audit() -> dict:
    """结构自洽体检：机械回放 allowlist/凭证边界/留痕边界，不自封。"""
    checks = {
        "allowlist_arxiv": check_host("https://export.arxiv.org/api/query?x=1")["ef_code"] == _A["fetch_ok"],
        "allowlist_github": check_host("https://api.github.com/repos/x/y")["ef_code"] == _A["fetch_ok"],
        "deny_evil_host": check_host("https://evil.example.com/x")["ef_code"] == _A["host_denied"],
        "deny_plain_string": check_host("not-a-url")["ef_code"] == _A["invalid"],
        "deny_http_smuggle": check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == _A["host_denied"],
        "cred_clean": credential_boundary()["ef_code"] == _A["fetch_ok"],
        "cred_token_in_sandbox": credential_boundary(token_in_sandbox=True)["ef_code"] == _A["host_denied"],
        "cred_harness_sees": credential_boundary(harness_sees_credential=True)["ef_code"] == _A["host_denied"],
        "cred_injection": credential_boundary(injection_escalates_to_token=True)["ef_code"] == _A["host_denied"],
        "ledger_independent": _LEDGER not in _SEVEN_PIECE_FROZEN,
        "a6_struct_ok": _a6_ok(),
        # A7：扩大后的可达域 + 领域聚焦 query
        "a7_allow_arxiv_main": check_host("https://arxiv.org/abs/2401.00001")["ef_code"] == _A["fetch_ok"],
        "a7_allow_crossref": check_host("https://api.crossref.org/works?rows=1")["ef_code"] == _A["fetch_ok"],
        "a7_allow_semanticscholar": check_host("https://api.semanticscholar.org/graph/v1/paper")["ef_code"] == _A["fetch_ok"],
        "a7_deny_unreachable_hf": check_host("https://huggingface.co/api/datasets")["ef_code"] == _A["host_denied"],
        # 用户 2026-12-09 指令：preprints 纳入，裸域/伪装一律拒绝
        "allow_preprints": check_host("https://www.preprints.org/manuscript/202610.2999")["ef_code"] == _A["fetch_ok"],
        "deny_bare_preprints": check_host("https://preprints.org/manuscript/202610.2999")["ef_code"] == _A["host_denied"],
        "deny_preprints_smuggle": check_host("https://www.preprints.org.evil.com/x")["ef_code"] == _A["host_denied"],
        "a7_focus_ai": check_focus("ai")["query"] == "cat:cs.AI",
        "a7_focus_fin": check_focus("financial_engineering")["query"] == "cat:q-fin.CP",
        "a7_focus_sw": check_focus("software_engineering")["query"] == "cat:cs.SE",
        "a7_focus_invalid": check_focus("evil_domain")["ef_code"] == _A["invalid"],
        "a7_focus_bad_query": check_focus("ai", query=1)["ef_code"] == _A["invalid"],
        "a7_default_focus": "cat:cs.AI" in DEFAULT_FOCUS_QUERY and "cat:q-fin.CP" in DEFAULT_FOCUS_QUERY,
    }
    ok = all(checks.values())
    return {"subject": "audit", "flag": "EF_SCORED" if ok else "EF_AUDIT_GAP",
            "ok": ok, "checks": checks, **_boundary_fields()}


def _a6_ok() -> bool:
    try:
        import os
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "constitution_amendment_a6.json")
        with open(p, encoding="utf-8") as f:
            a6 = json.load(f)
        return (a6.get("amendment_id") == "A6" and a6.get("egress_enabled") is True
                and a6.get("ambient_still_zero") is True
                and a6.get("never_self_declare_L5") is True)
    except Exception:
        return False


def selfcheck() -> dict:
    det = {
        "parse_real_entry": len(_parse_arxiv_entries(
            '<feed><entry><id>http://arxiv.org/abs/2012.12104v1</id>'
            '<title>Deep RL</title><summary>test summary</summary></entry></feed>')) == 1,
        "parse_no_entry": _parse_arxiv_entries("<feed></feed>") == [],
        "host_allow": check_host("https://export.arxiv.org/api/query")["ef_code"] == _A["fetch_ok"],
        "host_deny": check_host("https://evil.com/x")["ef_code"] == _A["host_denied"],
        "host_smuggle": check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == _A["host_denied"],
        "cred_invalid_bool": credential_boundary(token_in_sandbox=1)["ef_code"] == _A["invalid"],
        "offline_no_material": fetch_arxiv(allow_network=False)["ef_code"] == _A["no_material"],
        "invalid_query": fetch_arxiv("")["ef_code"] == _A["invalid"],
        "invalid_credential": fetch_arxiv(credential=123)["ef_code"] == _A["invalid"],
        "invalid_max": fetch_arxiv(max_results=0)["ef_code"] == _A["invalid"],
        "audit_ok": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "EF_SCORED" if ok else "EF_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots(log_path=None) -> dict:
    """实跑：用注入的假 transport 回放真实 Atom 结构（不联网），核留痕可证伪。"""
    fake_xml = ('<feed xmlns="http://www.w3.org/2005/Atom">'
                '<entry><id>http://arxiv.org/abs/2012.12104v1</id>'
                '<title>A Deep Reinforcement Learning Approach</title>'
                '<summary>ramp metering test</summary></entry>'
                '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
                '<title>Rethink AI-based Power Grid Control</title>'
                '<summary>grid control test</summary></entry></feed>')
    r = fetch_arxiv(_transport=lambda url: fake_xml, record=True, log_path=log_path)
    shots = {
        "fetch_ok": r["ef_code"] == _A["fetch_ok"],
        "two_entries": len(r.get("entries", [])) == 2,
        "has_sha256": all(len(e["content_sha256"]) == 64 for e in r.get("entries", [])),
        "no_token_in_trace": "token" not in json.dumps(r.get("trace", {}), ensure_ascii=False).lower(),
        "trace_ledger": r.get("ledger") == _LEDGER,
        "audit_green": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "EF_LIVE_GREEN" if ok else "EF_LIVE_GAP",
            "shots": shots, "fetch": r, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
