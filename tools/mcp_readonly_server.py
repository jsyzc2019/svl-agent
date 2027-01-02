#!/usr/bin/env python3.11
"""tools/mcp_readonly_server.py — 只读 MCP server（interop-readonly/v1，advisor-only）。

用户指令 2026-12-31 17:34「推进本仓Agent第3条互操作性治理」。评审建议#3：
把 ops_digest/orchestrator 工单视图以只读 MCP server 形态暴露，让外部 agent
能消费本仓工件——§15「互为客户」向仓外的自然延伸，且不碰判定链。

协议面：MCP stdio 传输（换行分帧 JSON-RPC 2.0），实现 initialize / ping /
tools/list / tools/call；未知名返回 -32601。零网络、零凭据。

只读护栏：所有读经 _read_bytes（open "r"）；唯一写通路 _guarded_write 被
WRITE_ALLOWED=False 物理拒绝（ReadOnlyViolation）——write_probe 守卫探针
专用于红→绿见证证明该护栏真实在位。

数据保真：每响应逐工件带 path+sha8（侧间互寻址，§14.2）；工件缺席如实记
MISSING 不硬造不补采样。响应内置 six_fields（advisor-only 六字段恒定）。

不暴露：判定三值/result.json/冻结基线（防自封护栏不外泄）；无任何执行或
写回类工具。

用法：
  python3.11 tools/mcp_readonly_server.py --serve        # stdio MCP server
  python3.11 tools/mcp_readonly_server.py --selfcheck    # 确定性验收自检
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = "interop-readonly/v1"
PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "workbuddy-repo-readonly", "version": "1.0.0"}

WRITE_ALLOWED = False  # 只读护栏：见证 revert 把它改 True 即红

# 受管上游工件（与 ops_digest/orchestrator 同源，确定性取最新；不新增采集）
MANAGED_ARTIFACTS = [
    ("ops_digest", "audit_kb_depth_*/ops_digest_*.json", "跨侧协同总线视图"),
    ("orchestrator_plan", "audit_ops_orchestrator_*/plan_2*.json", "运维工单视图"),
    ("orchestrator_log", "life_kernel/data/orchestrator_log.jsonl", "工单核验台账"),
    ("organism_graph", "audit_symbiosis_*/organism_graph.json", "器官图协同健康度"),
    ("scheduler_runtime", "life_kernel/data/scheduler_runtime.jsonl", "调度 runtime 台账"),
    ("loop_bench_report", "audit_surpass_axes_20270102/loop_bench_run*.json", "轴B 证据在环基准报告"),
    ("goal_origin_replay_snapshot", "audit_surpass_axes_20270102/goal_origin_replay_snapshot.json", "轴A 目标来源链快照"),
    ("dispatch_records", "life_kernel/data/dispatch_records.jsonl", "轴C 派发记录台账（KB 引用段）"),
]


class ReadOnlyViolation(Exception):
    """只读护栏：任何写入尝试一律拒绝。"""


def _sha8(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:8]


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _guarded_write(path: str, content: str) -> str:
    """唯一写通路——护栏在位时物理拒绝；见证用守卫探针走这里。"""
    if not WRITE_ALLOWED:
        raise ReadOnlyViolation("READ_ONLY_DENIED: %s" % path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return "written"


def write_probe(path: str, content: str) -> dict:
    """守卫探针（不进 tools/list）：证明只读护栏真实在位。"""
    try:
        _guarded_write(path, content)
    except ReadOnlyViolation as e:
        return {"ok": False, "error": "READ_ONLY_DENIED", "detail": str(e)}
    return {"ok": True, "written": path}


def _pick_latest(pattern: str):
    hits = sorted(glob.glob(os.path.join(ROOT, pattern)))
    return max(hits, key=os.path.getmtime) if hits else None


def _artifact(pattern: str) -> dict:
    """取最新受管工件：path+sha8 互寻址；缺席如实 MISSING。"""
    p = _pick_latest(pattern)
    if not p or not os.path.isfile(p):
        return {"status": "MISSING", "pattern": pattern}
    data = _read_bytes(p)
    return {"status": "OK", "path": os.path.relpath(p, ROOT),
            "sha8": _sha8(data), "bytes": len(data)}


def _load_artifact(pattern: str):
    p = _pick_latest(pattern)
    if not p:
        return None, None
    data = _read_bytes(p)
    return json.loads(data.decode("utf-8")), {"path": os.path.relpath(p, ROOT), "sha8": _sha8(data)}


def _load_jsonl(pattern: str) -> list:
    p = _pick_latest(pattern)
    if not p:
        return []
    rows = []
    for line in _read_bytes(p).decode("utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def _six_fields() -> dict:
    return {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False,
            "never_self_declare_L5": True}


def _response(payload: dict, source: dict | None = None, six: bool = True) -> dict:
    out = {"schema": SCHEMA}
    if source:
        out["source"] = source
    out.update(payload)
    if six:
        out["six_fields"] = _six_fields()
    return out


# ── 工具实现（全部只读）──────────────────────────────────────────

def tool_get_ops_digest(args: dict) -> dict:
    month = args.get("month")
    body, src = _load_artifact("audit_kb_depth_*/ops_digest_*.json")
    if body is None:
        return _response({"digest_status": "MISSING"})
    if month and body.get("month") != month:
        return _response({"digest_status": "MONTH_MISMATCH",
                          "expected": month, "actual": body.get("month")}, src)
    return _response({"digest_status": "OK", "month": body.get("month"),
                      "summary": body.get("summary"),
                      "artifacts": body.get("artifacts")}, src)


def tool_list_orchestrator_orders(args: dict) -> dict:
    month = args.get("month")
    plan, src = _load_artifact("audit_ops_orchestrator_*/plan_2*.json")
    if plan is None:
        return _response({"plan_status": "MISSING"})
    if month and plan.get("month") != month:
        return _response({"plan_status": "MONTH_MISMATCH",
                          "expected": month, "actual": plan.get("month")}, src)
    log_rows = [r for r in _load_jsonl("life_kernel/data/orchestrator_log.jsonl")
                if r.get("action") == "verify"]
    verify_by_id = {}
    for r in log_rows:
        verify_by_id.setdefault(r.get("item_id"), []).append(
            {"verdict": r.get("verdict"), "at": r.get("at"), "evidence": r.get("evidence")})
    items = []
    for it in plan.get("items", []):
        items.append({"id": it.get("id"), "priority": it.get("priority"),
                      "kind": it.get("kind"), "title": it.get("title"),
                      "executor": it.get("executor"),
                      "source": it.get("source"),
                      "predicted_outcome": it.get("predicted_outcome"),
                      "verify_records": verify_by_id.get(it.get("id"), [])})
    return _response({"plan_status": "OK", "month": plan.get("month"),
                      "plan_sha8": (src or {}).get("sha8"),
                      "orders": items,
                      "verify_summary": {v: sum(1 for i in items
                                                for rec in i["verify_records"]
                                                if rec["verdict"] == v)
                                         for v in ("VERIFIED", "NOT_MET",
                                                   "NOT_EXECUTED", "PENDING")}}, src)


def tool_get_organism_graph(args: dict) -> dict:
    body, src = _load_artifact("audit_symbiosis_*/organism_graph.json")
    if body is None:
        return _response({"organism_status": "MISSING"})
    metrics = body.get("metrics", body)
    return _response({"organism_status": "OK", "metrics": metrics,
                      "mutual_customer_pairs": body.get("mutual_customer_pairs"),
                      "orphan_artifacts": body.get("orphan_artifacts")}, src)


def tool_get_loop_bench_report(args: dict) -> dict:
    """轴B：最新 loop-bench 四维基准报告（只读）。"""
    d, source = _load_artifact("audit_surpass_axes_20270102/loop_bench_run*.json")
    if d is None:
        return _response({"status": "MISSING",
                          "note": "loop-bench 首跑报告缺席（tools/loop_bench.py 可复现）"},
                         source=None)
    return _response({"status": "OK", "report": {"schema": d.get("schema"),
                     "n_tasks": d.get("n_tasks"), "overall_score": d.get("overall_score"),
                     "per_dim_mean": d.get("per_dim_mean"), "robust": d.get("robust")}},
                     source=source)


def tool_get_goal_origin_replay(args: dict) -> dict:
    """轴A：目标来源链只读重算（现场 replay，不写台账）。"""
    from tools.autonomous_ops import OPS_LOG_REL, _read_jsonl, goal_origin_replay
    rep = goal_origin_replay(_read_jsonl(OPS_LOG_REL))
    return _response({"status": "OK", "replay": {k: v for k, v in rep.items()
                      if k != "rows"}, "note": "占比只报数不阻断（不自封）"})


def tool_get_dispatch_consumption(args: dict) -> dict:
    """轴C：派发 KB 引用段消费率三档（referenced/adopted/re_referenced）。"""
    rows = _load_jsonl("life_kernel/data/dispatch_records.jsonl")
    if not rows:
        return _response({"status": "MISSING",
                          "note": "尚无派发记录台账（通路就绪：tools/dispatch_template.py），MISSING 如实"})
    from tools.dispatch_template import consumption_tiers
    return _response({"status": "OK", "consumption": consumption_tiers(rows)})


def tool_list_exposed_artifacts(args: dict) -> dict:
    rows = []
    for name, pattern, role in MANAGED_ARTIFACTS:
        a = _artifact(pattern)
        rows.append({"name": name, "role": role, **a})
    return _response({"artifacts": rows})


TOOLS = [
    {"name": "get_ops_digest",
     "description": "读取最新月度运维跨侧汇总（ops-digest/v1）：上游工件寻址、KB 消费健康度、蒸馏缺口、调度 runtime 健康度。只读。",
     "inputSchema": {"type": "object",
                     "properties": {"month": {"type": "string", "description": "YYYY-MM，缺省取最新"}},
                     "required": []}},
    {"name": "list_orchestrator_orders",
     "description": "读取运维统筹工单视图：每张工单的优先级/执行者/predicted_outcome，并从 orchestrator_log 回填 verify 四态（VERIFIED/NOT_MET/NOT_EXECUTED/PENDING）。只读。",
     "inputSchema": {"type": "object",
                     "properties": {"month": {"type": "string", "description": "YYYY-MM，缺省取最新"}},
                     "required": []}},
    {"name": "get_organism_graph",
     "description": "读取有机体器官图量化：孤儿工件/孤立工具/互为客户对/orphan_rate。只读。",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "get_loop_bench_report",
     "description": "读取最新证据在环基准报告（loop-bench/v1）：四维评分/任务集/Robust 口径。只读。",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "get_goal_origin_replay",
     "description": "目标来源链只读重算（goal-origin-replay/v1）：ops 台账逐条 goal_origin 校验与占比报数。只读。",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "get_dispatch_consumption",
     "description": "派发记录 KB 引用段消费率三档（referenced/adopted/re_referenced）。只读。",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "list_exposed_artifacts",
     "description": "能力发现目录：列出本 server 全部可消费的受管工件及 path+sha8。只读。",
     "inputSchema": {"type": "object", "properties": {}, "required": []}},
]

TOOL_IMPL = {
    "get_ops_digest": tool_get_ops_digest,
    "list_orchestrator_orders": tool_list_orchestrator_orders,
    "get_organism_graph": tool_get_organism_graph,
    "list_exposed_artifacts": tool_list_exposed_artifacts,
    "get_loop_bench_report": tool_get_loop_bench_report,
    "get_goal_origin_replay": tool_get_goal_origin_replay,
    "get_dispatch_consumption": tool_get_dispatch_consumption,
}


# ── MCP 协议层（JSON-RPC 2.0，换行分帧）────────────────────────

def _rpc_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _rpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_message(obj: dict) -> dict | None:
    """纯函数协议处理：可被 stdio serve 与 --selfcheck 共用。"""
    method = obj.get("method")
    req_id = obj.get("id")
    params = obj.get("params") or {}
    if method == "initialize":
        return _rpc_result(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method == "ping":
        return _rpc_result(req_id, {})
    if method == "tools/list":
        return _rpc_result(req_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        impl = TOOL_IMPL.get(name)
        if name == "write_probe":  # 守卫探针：不暴露但见证可达
            res = write_probe((params.get("arguments") or {}).get("path", "probe.txt"),
                              (params.get("arguments") or {}).get("content", ""))
            return _rpc_result(req_id, {"content": [{"type": "text",
                                                     "text": json.dumps(res, ensure_ascii=False)}],
                                        "isError": not res.get("ok")})
        if impl is None:
            return _rpc_error(req_id, -32601, "Unknown tool: %s" % name)
        try:
            res = impl(params.get("arguments") or {})
        except Exception as e:  # 工具层失败如实上抛，不硬造
            return _rpc_result(req_id, {"content": [{"type": "text",
                                                     "text": "TOOL_ERROR: %s: %s" % (type(e).__name__, e)}],
                                        "isError": True})
        return _rpc_result(req_id, {"content": [{"type": "text",
                                                 "text": json.dumps(res, ensure_ascii=False)}],
                                    "isError": False})
    if method.startswith("notifications/"):
        return None
    if req_id is not None:
        return _rpc_error(req_id, -32601, "Unknown method: %s" % method)
    return None


def serve(stdin=None, stdout=None) -> int:
    """stdio 主循环：逐行读 JSON-RPC，写响应；EOF 退出。"""
    fin = stdin or sys.stdin
    fout = stdout or sys.stdout
    for line in fin:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            fout.write(json.dumps(_rpc_error(None, -32700, "Parse error")) + "\n")
            fout.flush()
            continue
        resp = handle_message(obj)
        if resp is not None:
            fout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            fout.flush()
    return 0


def selfcheck() -> dict:
    """确定性验收（prereg AC1–AC4）：走真实 handle_message 链路。"""
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    r = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    ck("AC1_initialize", isinstance(r.get("result"), dict)
       and r["result"].get("protocolVersion") == PROTOCOL_VERSION)
    r = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = r["result"]["tools"]
    ck("AC1_tools_list", {t["name"] for t in tools} ==
       {"get_ops_digest", "list_orchestrator_orders", "get_organism_graph",
        "list_exposed_artifacts"}, "%d tools" % len(tools))
    r = handle_message({"jsonrpc": "2.0", "id": 3, "method": "ping"})
    ck("AC1_ping", r.get("result") == {})
    r = handle_message({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                        "params": {"name": "no_such_tool", "arguments": {}}})
    ck("AC1_unknown_tool_32601", r.get("error", {}).get("code") == -32601)
    r = handle_message({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                        "params": {"name": "write_probe",
                                   "arguments": {"path": "selfcheck_write_should_not_exist.txt",
                                                 "content": "x"}}})
    inner = json.loads(r["result"]["content"][0]["text"])
    ck("AC2_read_only_denied", (not inner.get("ok")) and inner.get("error") == "READ_ONLY_DENIED",
       inner.get("detail", ""))
    ck("AC2_no_file_created",
       not os.path.exists(os.path.join(ROOT, "selfcheck_write_should_not_exist.txt")))
    # AC3 数据保真：响应 sha8 与磁盘现值逐字节对拍
    for m, arg in (("tools/call", None),):
        pass
    ok_sha = True
    detail = []
    for tname in ("get_ops_digest", "list_orchestrator_orders",
                  "get_organism_graph", "list_exposed_artifacts"):
        r = handle_message({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                            "params": {"name": tname, "arguments": {}}})
        body = json.loads(r["result"]["content"][0]["text"])
        if r["result"].get("isError"):
            ok_sha = False
            detail.append("%s isError" % tname)
            continue
        if body.get("six_fields") != _six_fields():
            ok_sha = False
            detail.append("%s six_fields drift" % tname)
        src = body.get("source") or {}
        if src.get("path"):
            disk = _sha8(_read_bytes(os.path.join(ROOT, src["path"])))
            if disk != src.get("sha8"):
                ok_sha = False
                detail.append("%s sha8 mismatch %s!=%s" % (tname, src.get("sha8"), disk))
        else:
            arts = body.get("artifacts") or []
            if not any(a.get("status") == "OK" for a in arts):
                ok_sha = False
                detail.append("%s no OK artifact" % tname)
    ck("AC3_fidelity_sha8_six_fields", ok_sha, "; ".join(detail))
    r = handle_message({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                        "params": {"name": "get_ops_digest",
                                   "arguments": {"month": "2099-01"}}})
    body = json.loads(r["result"]["content"][0]["text"])
    ck("AC3_absent_month_reported", body.get("digest_status") in
       ("MISSING", "MONTH_MISMATCH"), body.get("digest_status", ""))
    r = handle_message({"jsonrpc": "2.0", "id": 8, "method": "bogus/method"})
    ck("AC1_unknown_method_32601", r.get("error", {}).get("code") == -32601)

    verdict = "SELFCHECK_GREEN" if all(c["ok"] for c in checks) else "SELFCHECK_RED"
    return {"schema": SCHEMA, "mode": "selfcheck", "verdict": verdict, "checks": checks}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--selfcheck" in argv:
        print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
        return 0 if selfcheck()["verdict"] == "SELFCHECK_GREEN" else 1
    if "--serve" in argv or not argv:
        return serve()
    print(json.dumps({"error": "unknown args", "argv": argv}), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
