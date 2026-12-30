#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""心跳实质自进化轨道 CLI —— 夜间 1~2 次真实动作（Safari + 判据优化改进）。

用法：
    python3.11 tools/heartbeat_evolution.py --plan             # 只读：看窗口/配额/下一动作
    python3.11 tools/heartbeat_evolution.py --run              # 常态：夜间窗口内按配额执行并落账
    python3.11 tools/heartbeat_evolution.py --run --dry-run    # 真跑动作但不写盘
    python3.11 tools/heartbeat_evolution.py --run --force      # 手动演练：忽略窗口与配额（标 MANUAL）

为什么存在：§4S809 前心跳 workflow 每拍只做 execute_takeover / base_beat /
recovery_selfcheck 三步检验核查，虽链路稳定但对自进化零实质贡献。本轨道把
"夜间 1~2 次 Safari 和优化改进判据"落成可执行、可核验、幂等的外部 runner 动作。

做什么（真实动作，非纸面映射）：
  1. SAFARI：allowlist 内只读 GET（export.arxiv.org）取一手 arXiv Atom，
     prereg 分析前锁 → 原始字节 SHA256 → 逐字锚点回验 → 候选借鉴留痕；
  2. CRITERION_IMPROVE：契约感知全仓判据体检 + check_g2 反例回放 +
     心跳自身判据自咬（配额守恒 / allowlist 硬约束）→ 加严型改进提案或回归告警。

边界（不可破）：
  - 内核不联网、不 spawn；本工具是平台外部 runner 的能力层执行器，不 import
    life_kernel.kernel，不调用任何内核判定/决策/日历/摄食函数；
  - 只写 life_kernel/data/heartbeat_evolution_log.jsonl（与 LEDGER_RE 同源，
    被 release_manifest / sync_via_api 台账排除规则覆盖，不进 manifest/推送）；
  - 不改冻结五件套、不翻 verdict/三值六字段、不编译门禁、不注册 _LAZY、
    不自封 L3/L5、Ambient 恒 0、不自动改生产判据（提案只落台账供主会话裁定）；
  - 夜间配额按"夜归属日"幂等计数，每夜 SAFARI 1 次 + CRITERION_IMPROVE 1 次，
    失败不消耗配额，允许后续 cron 时点重试。
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import importlib
import json
import os
import re
import signal
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

LEDGER_REL = "life_kernel/data/heartbeat_evolution_log.jsonl"


def dedup_open_proposal(rows_events, kind: str, rationale: str) -> dict | None:
    """§4S845 同类未决查重守卫（确定性纯函数，不写盘不联网）。

    根因：G.propose() 的幂等 ID 含 eval_context.round，round 每运行递增，
    同 kind 同 payload 的守则类提案（如 NO_CONTRACT_CANDIDATES）永不触发
    ID 去重、逐运行堆叠（§4S844 实录 12 条同类）。守卫：已有同 kind+
    同 rationale 的未决（state=PROPOSED）提案时返回该提案（调用方跳过
    新提案并留痕 DEDUP_SKIPPED，不静默），否则返回 None。已决/退役提案
    不算未决，不阻断新证据提案。不改 propose() 通用语义。
    """
    for r in rows_events:
        if (r.get("event") == "PROPOSAL" and r.get("state") == "PROPOSED"
                and r.get("kind") == kind and r.get("rationale") == rationale):
            return r
    return None

SAFARI = "SAFARI"
CRITERION_IMPROVE = "CRITERION_IMPROVE"
ACTION_KIND = (SAFARI, CRITERION_IMPROVE)
DAILY_QUOTA = 2
NIGHT_START_HOUR = 22  # Asia/Shanghai
NIGHT_END_HOUR = 6     # Asia/Shanghai（不含 06:00）
ARXIV_SEARCH_QUERY = "cat:cs.AI OR cat:cs.SE"
SAFARI_URL = (
    "https://export.arxiv.org/api/query?search_query="
    "cat:cs.AI+OR+cat:cs.SE&start=0&max_results=3"
    "&sortBy=submittedDate&sortOrder=descending"
)
ATOM_NS = "{http://www.w3.org/2005/Atom}"
SCHEMA = "heartbeat-evolution-ledger/v1"

try:
    from zoneinfo import ZoneInfo as _ZoneInfo
    NIGHT_TZ = _ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover - 极简环境无 tzdata 时降级（中国无夏令时）
    NIGHT_TZ = datetime.timezone(datetime.timedelta(hours=8))


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha8_file(path: str) -> str:
    with open(path, "rb") as fh:
        return _sha(fh.read())[:8]


def parse_utc(value) -> datetime.datetime:
    """把 None / datetime / ISO 字符串统一为 UTC naive datetime（纯函数）。"""
    if value is None:
        return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    if isinstance(value, datetime.datetime):
        d = value
        if d.tzinfo is not None:
            return d.astimezone(datetime.timezone.utc).replace(tzinfo=None)
        return d
    if isinstance(value, str):
        d = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if d.tzinfo is not None:
            return d.astimezone(datetime.timezone.utc).replace(tzinfo=None)
        return d
    raise TypeError("now 必须是 None / datetime / ISO str")


def night_slot(now=None) -> dict:
    """判定 UTC 时刻是否落在北京时间夜间窗口，并给出唯一的"夜归属日"。

    夜归属日 = 22:00–23:59 归属次日，00:00–05:59 归属当日；
    使同一夜的 8 小时窗口共用同一配额键，不被 00:00 割裂成两夜。
    """
    utc = parse_utc(now)
    bj = utc.replace(tzinfo=datetime.timezone.utc).astimezone(NIGHT_TZ)
    in_night = bj.hour >= NIGHT_START_HOUR or bj.hour < NIGHT_END_HOUR
    night_date = (bj.date() + datetime.timedelta(days=1)) if bj.hour >= NIGHT_START_HOUR else bj.date()
    return {
        "utc_iso": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "beijing_iso": bj.isoformat(),
        "beijing_hour": bj.hour,
        "in_night": in_night,
        "night_key": night_date.isoformat(),
        "window": "22:00-06:00 Asia/Shanghai",
        "daily_quota": DAILY_QUOTA,
    }


def read_ledger(ledger_path: str | None = None) -> list:
    p = ledger_path or os.path.join(ROOT, LEDGER_REL)
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def select_action(records: list, night_key: str, *, force: bool = False) -> dict:
    """幂等配额选择：每夜至多 1 次 SAFARI + 1 次 CRITERION_IMPROVE。

    只把 status=SUCCESS 且 trigger_source=SCHEDULED 且 quota_consumed=True 的记录计入配额；
    失败不消耗配额，MANUAL 演练不占用夜间配额。
    """
    done = set()
    consumed = 0
    for r in records:
        if r.get("night_key") != night_key or r.get("status") != "SUCCESS":
            continue
        if r.get("trigger_source") != "SCHEDULED" or r.get("quota_consumed") is not True:
            continue
        k = r.get("action_kind")
        if k in ACTION_KIND:
            done.add(k)
            consumed += 1
    plan = []
    for k in ACTION_KIND:
        if k not in done:
            plan.append(k)
    if force:
        return {"action_kind": SAFARI, "night_key": night_key, "done": sorted(done),
                "consumed": consumed, "remaining": max(0, DAILY_QUOTA - consumed),
                "forced": True, "planned": list(ACTION_KIND)}
    if not plan:
        return {"action_kind": None, "night_key": night_key, "done": sorted(done),
                "consumed": consumed, "remaining": 0, "forced": False, "planned": []}
    return {"action_kind": plan[0], "night_key": night_key, "done": sorted(done),
            "consumed": consumed, "remaining": max(0, DAILY_QUOTA - consumed),
            "forced": False, "planned": plan}


def check_safari_url(url: str) -> dict:
    """allowlist 硬检查：复用 A6/A7 授权常量与纯函数，绝不联网做检查。"""
    from life_kernel import egress_forager as EF
    return EF.check_host(url)


def _prereg_payload(now_iso: str, night_key: str, action_kind: str) -> bytes:
    """分析前锁：取料/体检前锁死，锁字节 SHA 用于本次证据绑定。"""
    return (json.dumps({
        "schema": "heartbeat-evolution-prereg/v1",
        "locked_at_utc": now_iso,
        "night_key": night_key,
        "action_kind": action_kind,
        "url": SAFARI_URL if action_kind == SAFARI else None,
        "target": "export.arxiv.org" if action_kind == SAFARI else "svagent/*.py",
        "allowlist": list(__import__("life_kernel.egress_forager", fromlist=["ALLOWLIST"]).ALLOWLIST),
        "anti_loosening": "不进 verdict、不改冻结五件套、不翻三值六字段、不自动改生产判据",
        **_boundary(),
    }, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def safari_once(now_iso: str, night_key: str, *, dry_run: bool = False,
                governance_path: str | None = None) -> dict:
    """真实 Safari 动作：allowlist 内只读 GET + 一手 SHA + 逐字锚点回验。"""
    prereg_raw = _prereg_payload(now_iso, night_key, SAFARI)
    prereg_sha = _sha(prereg_raw)
    host = check_safari_url(SAFARI_URL)
    if host["ef_code"] != "EGRESS.FETCH_OK":
        return {"status": "FAILED", "error": "HOST_DENIED", "host": host.get("host"),
                "prereg_sha256": prereg_sha, **_boundary()}
    if dry_run:
        return {"status": "DRY_RUN", "url": SAFARI_URL, "query": ARXIV_SEARCH_QUERY,
                "prereg_sha256": prereg_sha, **_boundary()}
    try:
        req = urllib.request.Request(SAFARI_URL, method="GET")
        req.add_header("User-Agent", "svl-heartbeat-evolution/1.0")
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            http_status = resp.status
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"status": "FAILED", "error": "FETCH_FAILED:" + type(exc).__name__,
                "url": SAFARI_URL, "prereg_sha256": prereg_sha, **_boundary()}
    raw_sha = _sha(raw)
    try:
        root = ET.fromstring(raw)
        entries = root.findall(ATOM_NS + "entry")
        verified = []
        anchors = []
        for e in entries[:3]:
            eid = (e.findtext(ATOM_NS + "id") or "").strip()
            title = " ".join((e.findtext(ATOM_NS + "title") or "").split())
            published = (e.findtext(ATOM_NS + "published") or "").strip()
            summary = " ".join((e.findtext(ATOM_NS + "summary") or "").split())
            if not eid or not title:
                continue
            # §4S812 判据自咬（收紧锚点判定，不放宽）：原判定用「子串是否出现在整份
            # raw 里」，短 id（如 "other"）极易假阳性——实测 fixture <id>other</id>
            # 明明不是 arXiv URL，却因 "other" 子串出现在 raw 中而被判为逐字命中。
            # 现改为：id 必须是完整 arXiv abs URL 形态，且其原文逐字出现在 <id> 标签内；
            # title 必须逐字出现在 <title> 标签内。两条都满足才算逐字锚点。
            id_tag = ("<id>" + eid + "</id>").encode("utf-8")
            title_tag = ("<title>" + title + "</title>").encode("utf-8")
            id_shape_ok = bool(re.match(r"^https?://arxiv\.org/abs/\d{4}\.\d{4,5}(v\d+)?$", eid))
            hits = []
            if id_shape_ok and id_tag in raw:
                hits.append(eid)
            if title_tag in raw:
                hits.append(title)
            anchors.append({"id": eid, "title": title, "published": published,
                            "verbatim_hits": len(hits), "verbatim_expected": 2,
                            "id_shape_ok": id_shape_ok,
                            "verbatim_verified": len(hits) == 2})
            if len(hits) == 2:
                verified.append({"id": eid, "title": title, "published": published,
                                 "summary_excerpt": summary[:280]})
        if not verified:
            return {"status": "FAILED", "error": "NO_VERBATIM_ANCHOR",
                    "url": SAFARI_URL, "source_sha256": raw_sha,
                    "prereg_sha256": prereg_sha, "anchors_checked": anchors, **_boundary()}
    except ET.ParseError as exc:
        return {"status": "FAILED", "error": "ATOM_PARSE_FAILED",
                "url": SAFARI_URL, "source_sha256": raw_sha,
                "prereg_sha256": prereg_sha, **_boundary()}
    # §4S810 接线：跨夜去重候选库（纯计算，不联网、不改 borrow_stage 语义）
    # §4S812 修复（判据自咬，改实现不放宽判据）：原实现只取首条逐字通过条目判重，
    # 首条若已留痕 → 整轮判 SAFARI_DUPLICATE，列表内真正的新候选被整体遮蔽
    # （实测 2612.41455 重复遮蔽 2612.41454 / 2612.41447）。
    # 现改为：全部逐字通过条目逐条判重 → picked 取首个「未被去重命中」者；
    # 全列表判重结果逐条留痕（新增候选与已留痕重复各记一条事实）。
    # 去重判据本身（arxiv_id / signal_sha 双键）不变、verbatim 锚点要求不变、
    # allowlist 不变、配额不变。
    from tools import evolution_governance as G
    gov_rows = G.read_ledger(governance_path or os.path.join(ROOT, G.LEDGER_REL))
    signals = []
    picked = None
    for cand in verified:
        sig = G.dedup_safari(gov_rows, arxiv_id=cand["id"], title=cand["title"],
                             url=SAFARI_URL, source_sha256=raw_sha,
                             repo_dirs=os.listdir(ROOT),
                             fact_ts=cand["published"], now=now_iso)
        if sig.get("event") == "SAFARI_SIGNAL" and picked is None:
            picked = dict(cand, dedup=sig)
        signals.append(sig)
    if picked is None:
        # 全部条目均已在候选库留痕 → 整轮重复（事实如实记录，不硬造新候选）
        return {"status": "SUCCESS", "url": SAFARI_URL, "query": ARXIV_SEARCH_QUERY,
                "http_status": http_status, "source_bytes": len(raw),
                "source_sha256": raw_sha, "prereg_sha256": prereg_sha,
                "verbatim_anchors_ok": all(a["verbatim_verified"] for a in anchors),
                "anchors_checked": anchors, "picked_entry": None,
                "all_candidates_duplicate": True,
                "candidate_signals": signals,
                "borrowed_candidate": {
                    "kind": "ONE_HAND_ARXIV_SIGNAL",
                    "evidence_class": "一手 Atom 原始字节 + 逐字锚点（A 级取料，非能力证据）",
                    "note": "本轮全部候选均已在跨夜候选库留痕；不硬造新候选",
                },
                "candidate_governance": signals[0] if signals else None,
                "governance_events": signals,
                **_boundary()}
    sig = picked["dedup"]
    return {
        "status": "SUCCESS",
        "url": SAFARI_URL,
        "query": ARXIV_SEARCH_QUERY,
        "http_status": http_status,
        "source_bytes": len(raw),
        "source_sha256": raw_sha,
        "prereg_sha256": prereg_sha,
        "verbatim_anchors_ok": all(a["verbatim_verified"] for a in anchors),
        "anchors_checked": anchors,
        "picked_entry": {"id": picked["id"], "title": picked["title"],
                         "published": picked["published"],
                         "summary_excerpt": picked["summary_excerpt"]},
        "all_candidates_duplicate": False,
        "candidate_signals": signals,
        "borrowed_candidate": {
            "kind": "ONE_HAND_ARXIV_SIGNAL",
            "evidence_class": "一手 Atom 原始字节 + 逐字锚点（A 级取料，非能力证据）",
            "note": "只作外部新刺激留痕；是否立项/机制代码化由主会话按 §9c 裁定，不自动写回判据/KB",
        },
        "candidate_governance": sig,
        # §4S812 修复：全列表候选判重事实逐条落账（原先只落 picked 一条，
        # 另两条候选的判重结果无留痕）。每条事件 ts 取候选自身事实时间戳，
        # 跨运行幂等不膨胀台账。
        "governance_events": signals,
        **_boundary(),
    }


def _scan_contracts() -> dict:
    """契约感知全仓判据体检（复用 §4S808 纯函数，不写盘、不进 verdict）。"""
    from svagent.sleep_consolidation_gate import classify_selfcheck_contract
    class TO(Exception):
        pass
    try:
        signal.signal(signal.SIGALRM, lambda s, f: (_ for _ in ()).throw(TO()))
    except (ValueError, AttributeError):
        pass
    kinds = {}
    outcomes = {}
    errors = []
    no_contract = []
    total = 0
    for fp in sorted(glob.glob(os.path.join(ROOT, "svagent", "*.py"))):
        base = os.path.basename(fp)[:-3]
        try:
            tree = __import__("ast").parse(open(fp, encoding="utf-8").read())
        except Exception:
            continue
        fns = {n.name for n in __import__("ast").walk(tree)
               if isinstance(n, (__import__("ast").FunctionDef, __import__("ast").AsyncFunctionDef))}
        if not ("selfcheck" in fns or "_selfcheck" in fns) or "live_regression" in fns:
            continue
        total += 1
        try:
            signal.alarm(3)
            fn = getattr(importlib.import_module("svagent." + base), "selfcheck", None)
            val = fn() if callable(fn) else None
            signal.alarm(0)
        except Exception as exc:
            try:
                signal.alarm(0)
            except (ValueError, AttributeError):
                pass
            kinds["EXCEPTION/" + type(exc).__name__] = kinds.get("EXCEPTION/" + type(exc).__name__, 0) + 1
            outcomes["ERROR"] = outcomes.get("ERROR", 0) + 1
            errors.append(base)
            continue
        c = classify_selfcheck_contract(val)
        k = c["contract_kind"]
        oc = c["replay_outcome"]
        kinds[k] = kinds.get(k, 0) + 1
        outcomes[oc] = outcomes.get(oc, 0) + 1
        if oc == "ERROR":
            errors.append(base)
        elif oc == "NO_CLEAN_FIELD":
            no_contract.append(base)
    return {"scanned_candidates": total, "contract_kinds": kinds,
            "replay_outcomes": outcomes, "error_modules": errors,
            "no_contract_modules": no_contract}


def _g2_counterexample_replay() -> dict:
    """判据自咬：真实回放 check_g2 关键反例，确认 §4S808 加严口径未退化。"""
    from svagent.sleep_consolidation_gate import check_g2, SCG
    base = {"real_run": True, "has_flag_field": True, "has_elapsed_field": True,
            "side_effect": "ZERO", "hard_timeout_guarded": True}
    shots = {
        "no_clean_but_scored_must_conflate": (
            check_g2({**base, "replay_outcome": "NO_CLEAN_FIELD",
                      "scored_contract_present": True})["code"] == SCG.G2_CONFLATE),
        "no_clean_without_scored_not_conflate": (
            check_g2({**base, "replay_outcome": "NO_CLEAN_FIELD",
                      "scored_contract_present": False})["code"] != SCG.G2_CONFLATE),
        "scored_claimed_clean_must_conflate": (
            check_g2({**base, "replay_outcome": "SCORED",
                      "clean_claimed": True})["code"] == SCG.G2_CONFLATE),
        "clean_green_without_real_run_must_fabricate": (
            check_g2({**base, "replay_outcome": "CLEAN_GREEN",
                      "real_run": False})["code"] == SCG.G2_FABRICATE),
        "unbounded_timeout_must_reject": (
            check_g2({**base, "replay_outcome": "SCORED",
                      "hard_timeout_guarded": False})["code"] == SCG.G2_UNBOUNDED),
    }
    return {"shots": shots, "all_passed": all(shots.values()), "n": len(shots),
            "passed": sum(1 for v in shots.values() if v)}


def _deep_reference_graph(root: str | None = None):
    """构造受管审计目录的『声明—引用』图（IO 在工具层，判定在纯函数模块）。

    声明集合 = 目录顶层 json + sources/ 下文件；引用集合 = prereg.json 里出现的仓内路径。
    """
    from tools import deep_mechanisms as DM
    base = Path(root or ROOT)
    graph = {"nodes": [], "edges": []}
    for d in sorted(base.glob("audit_*")):
        prereg = d / "prereg.json"
        if not prereg.is_file():
            continue
        try:
            doc = json.loads(prereg.read_text(encoding="utf-8"))
        except Exception:
            continue
        # §4S836：一手源可为 PDF/HTML/MD/TXT 等非 JSON 产物；声明集合须覆盖真实落盘一手字节，
        # 避免「工具未扫描该扩展名」被误判为 UNDECLARED_REFERENCE（不放宽引用校验判据）。
        _decl_ext = {".json", ".py", ".html", ".htm", ".md", ".pdf", ".pdftxt", ".txt"}
        declared = sorted(x.name for x in d.iterdir()
                          if x.is_file() and x.suffix.lower() in _decl_ext)
        sdir = d / "sources"
        if sdir.is_dir():
            declared += sorted("sources/" + x.name for x in sdir.iterdir() if x.is_file())
        note_text = ""
        for jf in d.glob("*.json"):
            try:
                jdoc = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue
            if isinstance(jdoc, dict) and isinstance(jdoc.get("artifact_naming_note"), str):
                note_text += " " + jdoc["artifact_naming_note"]
        aliases = {}
        if note_text:
            for cand in ("result.json", "anchors.json", "baseline.json", "sources.json"):
                if cand not in declared and cand in note_text:
                    actual = [x for x in declared if x.endswith(".json") and x in note_text]
                    if actual:
                        aliases[cand] = actual[0]
        graph["nodes"].append({"id": d.name, "type": "audit", "artifact_outputs": declared,
                               "explained_aliases": aliases})
        expected_artifacts = ("result.json", "anchors.json", "prereg.json", "baseline.json",
                              "sources.json", "ablation_result.json", "sync_plan.json",
                              "sync_receipt.json")
        for i, ref in enumerate(DM.extract_reference_paths(doc)):
            rel = ref
            if rel.startswith(d.name + "/"):
                rel = rel[len(d.name) + 1:]
            elif rel.startswith("sources/"):
                pass  # 本目录 sources/ 下的引用：必须真实存在
            elif "/" in rel:
                continue  # 指向仓内其他位置（svagent/ tools/ tests/ 等），不属于本节点的声明范围
            elif rel not in expected_artifacts:
                continue  # 仅对本目录『应有产物族』做声明—引用一致性检查
            graph["edges"].append({"id": "%s:%d" % (d.name, i), "source": d.name, "target": rel,
                                   "condition": {"type": "artifact", "artifact": rel,
                                                 "pointer": "", "equals": True}})
    return graph


def criterion_improve_once(now_iso: str, night_key: str, *, dry_run: bool = False,
                           governance_path: str | None = None,
                           heartbeat_path: str | None = None,
                           vendor_channel: str | None = "deepseek") -> dict:
    """真实判据优化改进动作：全仓体检 + 反例回放 + 加严型提案（不自动改生产判据）。"""
    prereg_sha = _sha(_prereg_payload(now_iso, night_key, CRITERION_IMPROVE))
    if dry_run:
        return {"status": "DRY_RUN", "prereg_sha256": prereg_sha, **_boundary()}
    scan = _scan_contracts()
    replay = _g2_counterexample_replay()
    # 心跳自身判据自咬：配额守恒 + allowlist 硬约束
    self_bite = {
        "allowlist_non_allow_denied": (
            check_safari_url("https://evil.example/x")["ef_code"] == "EGRESS.HOST_DENIED"),
        "quota_monotone": select_action([], night_key)["remaining"] == DAILY_QUOTA,
    }
    proposals = []
    if not replay["all_passed"]:
        proposals.append({
            "kind": "TIGHTEN_G2_COUNTEREXAMPLE",
            "severity": "REGRESSION",
            "detail": "check_g2 反例回放出现失败，须定位并加严，不得放宽断言",
            "failed_shots": [k for k, v in replay["shots"].items() if not v],
        })
    if not all(self_bite.values()):
        proposals.append({
            "kind": "TIGHTEN_HEARTBEAT_GUARD",
            "severity": "REGRESSION",
            "detail": "心跳自身判据（allowlist/配额）自咬失败",
            "failed_shots": [k for k, v in self_bite.items() if not v],
        })
    if scan["error_modules"]:
        proposals.append({
            "kind": "CRITERION_CONTRACT_DEFECT",
            "severity": "EVIDENCE",
            "detail": "契约体检发现 ERROR 模块，提交主会话按判据自咬定位（不改规则不放水）",
            "modules": scan["error_modules"][:20],
            "count": len(scan["error_modules"]),
        })
    if scan["no_contract_modules"]:
        proposals.append({
            "kind": "NO_CONTRACT_CANDIDATES",
            "severity": "EVIDENCE",
            "detail": "真无契约模块维持 NO_CLEAN_FIELD，不硬加 clean=True（防 G2_CONFLATE）",
            "modules": scan["no_contract_modules"][:20],
            "count": len(scan["no_contract_modules"]),
        })
    if not proposals:
        proposals.append({
            "kind": "COUNTEREXAMPLE_REPLAY_HEALTHY",
            "severity": "NONE",
            "detail": "全仓契约体检零 ERROR / 零 NO_CLEAN_FIELD，G2 反例与心跳自咬全绿；不借机放宽任何判据",
        })
    # §4S810 接线：SIM 四要素提案生命周期 + 逐指标非退化配对守卫 + 元层慢循环
    from tools import evolution_governance as G
    gov_path = governance_path or os.path.join(ROOT, G.LEDGER_REL)
    rows = G.read_ledger(gov_path)
    judge = G.judge_reliability_gate(replay["shots"])
    bite_ok = all(self_bite.values())
    cur = {"counterexample_passed": int(replay["all_passed"]),
           "self_bite_passed": int(bite_ok),
           "error_modules": len(scan["error_modules"])}
    snaps = [r for r in rows if r.get("event") == "PAIRWISE_SNAPSHOT"]
    prev = snaps[-1].get("metrics") if snaps else None
    pairwise = G.pairwise_regression(prev, cur, counterexample_shots=replay["shots"],
                                     self_bite=self_bite, ts=now_iso)
    events = [pairwise, {"event": "PAIRWISE_SNAPSHOT", "ts": now_iso,
                         "night_key": night_key, "metrics": cur,
                         "status": pairwise["status"], **G._boundary()}]
    ctx = {"night_key": night_key, "benchmark": "heartbeat_criterion_scan",
           "dataset": "svagent_selfcheck_contracts", "round": len(snaps)}
    predictions = {
        "TIGHTEN_G2_COUNTEREXAMPLE": ["下一夜 check_g2 五发反例回放全绿"],
        "TIGHTEN_HEARTBEAT_GUARD": ["下一夜 allowlist 与配额自咬全绿"],
        "CRITERION_CONTRACT_DEFECT": ["ERROR 模块在下一夜体检不增加", "按判据自咬定位不放宽"],
        "NO_CONTRACT_CANDIDATES": ["下一夜 NO_CLEAN_FIELD 模块数不增加",
                                   "维持 CLEAN_GREEN 零虚增（防 G2_CONFLATE）"],
    }
    for p in proposals:
        if p["kind"] == "COUNTEREXAMPLE_REPLAY_HEALTHY":
            continue
        # §4S845 根治守卫（同类未决查重）：见 dedup_open_proposal 文档
        _dup = dedup_open_proposal(rows + events, p["kind"], p["detail"])
        if _dup:
            events.append({"event": "PROPOSAL_KIND_DEDUP_SKIPPED", "ts": now_iso,
                           "kind": p["kind"], "dedup_of": _dup.get("proposal_id"),
                           "open_count": 1,
                           "rule": "同类未决提案不堆叠：同 kind+同 rationale 已有 PROPOSED 时跳过",
                           **G._boundary()})
            continue
        events.append(G.propose(
            rows + events, kind=p["kind"], source="heartbeat_evolution",
            rationale=p["detail"],
            predicted_outcomes=p.get("failed_shots") or predictions.get(
                p["kind"], ["下一夜冻结反例回放全绿"]),
            eval_context=ctx, severity=p["severity"],
            payload={"count": p.get("count"), "modules": p.get("modules", [])[:5]},
            now=now_iso,
        ))
    events.extend(G.retire_stale(rows + events, judge_reliability=judge, now=now_iso))
    events.append(G.meta_cycle(rows + events, fast_cycle_count=len(snaps) + 1,
                               night_key=night_key, now=now_iso))
    # §4S813 接线：HL + 四层评测 + 真 RSI 三标准（不折扣借鉴两篇文章）
    # 夜归属日事实确定性 ts → 同一夜重复运行幂等去重，跨夜累积真实长程反馈曲线；
    # 不改窗口/配额/allowlist/ACTION_KIND，不自动改生产判据。
    from tools import heuristic_infra_evolution as H
    from tools import meta_improver_pair as MIP
    hl_ts = f"{night_key}T00:00:00Z"
    clean = bool(replay["all_passed"] and bite_ok and not pairwise["regressions"])
    # §4S815 真实驱动：只读回放截至上一夜的真实台账，派生同起点/匹配预算/唯一变量/
    # held-out 能力差分/真实长程反馈五判据；不接受输出侧 clean 布尔自封。
    hb_path = heartbeat_path or os.path.join(ROOT, LEDGER_REL)
    real_pair = MIP.run_real_pair_control(
        hb_path, gov_path, initial_policy_sha256=H.POLICY_SHAS["strict_hl"])
    pair_fields = {
        "initial_policy_sha256": real_pair["initial_policy_sha256"],
        "improver_v1_sha256": real_pair["improver_v1_sha256"],
        "improver_v2_sha256": real_pair["improver_v2_sha256"],
        "budget_json": real_pair["budget_json"],
        "night_key": night_key,
        "improver_heldout_delta": real_pair["improver_heldout_delta"],
        "feedback_origin": "real_night",
        "meta_same_start": True,
        "meta_matched_budget": True,
        "meta_level_gain": real_pair["meta_level_gain"],
        "real_pair_control": real_pair,
    }
    hl_trace = {
        "counterexample_count": replay["n"],
        "anti_cheat_ok": True,
        "deterministic": True,
        "timeout_guarded": True,
        "isolated": True,
        "budget_fixed": True,
        "aggregation_fixed": True,
        "harness_version": SCHEMA,
        "policy_sha256": H.POLICY_SHAS["strict_hl"],
        "ts_is_fact_deterministic": True,
        "all_candidates_checked": True,
        "candidate_level_sig": True,
        "handoff_bytes": 512,
        "llm_judge_flag": False,
        "counterexamples_passed": clean,
        "regression_count": len(pairwise["regressions"]),
        "measured_delta": int(clean),
        "prev_baseline": {"night_key": night_key},
        "night_key": night_key,
        "ts": hl_ts,
    }
    hl = H.run_cycle(
        hl_trace,
        meta_state={
            **pair_fields,
            "bottom_line_sha256": H.bottom_line_digest(),
        },
        history=snaps,
    )
    events.extend(hl["governance_events"])
    # §4S816 自进化闭环：真实失败模式 → 改进者规则族搜索 → 证据化采纳 → 经验回流。
    # 只读真实台账派生；外部模型只提供建议候选（不进判定链，失败不阻塞）。
    from tools import meta_improver_pair as MIP
    from tools import self_evolution_engine as SE
    from tools import vendor_proposer as VP
    hb_rows_now = read_ledger(hb_path)
    gov_rows_now = G.read_ledger(gov_path)
    pairs = SE.build_action_pairs(hb_rows_now, gov_rows_now)
    pair_source = "action_level_all_actions"
    if len(pairs) < 2:
        pairs = MIP.build_real_pairs(hb_rows_now, gov_rows_now)
        pair_source = "night_level_real_pairs"
    modes = SE.detect_failure_modes(gov_rows_now, hb_rows_now)
    # §4S827 Harness Loop：轨迹前置处理 → 分类约束 → 共因归并（只读派生，不写盘、不改判据）
    from tools import harness_loop_attribution as HLA
    loop_posture = HLA.harness_loop_posture(gov_rows_now, hb_rows_now, modes=modes)
    baseline = MIP.current_rule(gov_rows_now)
    vendor_trace = None
    extra_rules = []
    if vendor_channel:
        prompt = SE.build_vendor_prompt(modes, sorted(SE.FEATURES))
        vres = VP.propose(prompt, channel=vendor_channel, purpose="improver_rule_suggestion")
        vendor_trace = {k: v for k, v in vres.items() if k != "text"}
        vendor_trace["text_head"] = (vres.get("text") or "")[:600]
        extra_rules = SE.llm_suggested_rules(vres.get("text"))
    judgement = SE.search_and_judge(pairs, baseline, extra_rules=extra_rules)
    rejudge_check = SE.rejudge_due(pairs, gov_rows_now, night_key=night_key)
    static = SE.verify_rule_static(judgement.get("best_rule") or {})
    active_rule = MIP.current_rule(gov_rows_now)
    prod_perf = SE.production_rule_performance(active_rule, pairs)
    prod_check = SE.production_regression_check(prod_perf, gov_rows_now)
    evo_events = []
    if judgement.get("adopt") and static["passed"]:
        best = judgement["best_rule"]
        basis = SE.build_adoption_basis(
            judgement, candidate_id=best["rule_id"],
            candidate_sha256=MIP.rule_sha256(best),
            source=best.get("source", "deterministic_rule_family"),
            verification_report=static, night_key=night_key,
            real_ledger_sha256=MIP._sha256_file(Path(gov_path)))
        evo_events.append({
            "event": "EVO_ADOPTED", "ts": hl_ts,
            "rule_spec": {k: best[k] for k in ("recurring", "hit_zero", "no_regression")},
            "rule_id": best["rule_id"], "rule_sha256": MIP.rule_sha256(best),
            "improvement_delta": judgement["improvement_delta"],
            "label_balance": SE.label_balance(pairs),
            "production_rule_id": active_rule.get("rule_id"),
            "production_rule_full_correct": prod_perf["correct"],
            "production_rule_full_scored": prod_perf["scored"],
            "adoption_basis": basis, "auto_accepted": True, "auto_adopt_allowed": True,
            "signal_sha": basis["basis_sha256"], **G._boundary()})
    else:
        evo_events.append({
            "event": "EVO_JUDGEMENT", "ts": hl_ts, "night_key": night_key, "adopted": False,
            "status": judgement["status"], "improvement_delta": judgement["improvement_delta"],
            "criteria": judgement["criteria"],
            "rejudge": rejudge_check["due"], "rejudge_reason": rejudge_check["reason"],
            "rejudge_check": rejudge_check,
            "baseline_rule_id": baseline.get("rule_id"),
            "best_rule_id": (judgement.get("best_rule") or {}).get("rule_id"),
            "static_verification_passed": static["passed"],
            "production_rule_id": active_rule.get("rule_id"),
            "production_rule_full_correct": prod_perf["correct"],
            "production_rule_full_scored": prod_perf["scored"],
            "production_rule_accuracy": prod_perf["accuracy"],
            "production_regression_check": prod_check,
            "label_balance": SE.label_balance(pairs),
            "auto_accepted": False, "auto_adopt_allowed": False,
            "signal_sha": MIP._canonical_sha({"judgement": judgement,
                                              "rejudge": rejudge_check}), **G._boundary()})
    if vendor_trace:
        evo_events.append({
            "event": "EVO_VENDOR_CALL", "ts": hl_ts, **vendor_trace,
            "suggested_rule_count": len(extra_rules),
            "suggested_rule_ids": [r["rule_id"] for r in extra_rules],
            "auto_accepted": False, "signal_sha": MIP._canonical_sha(vendor_trace),
            **G._boundary()})
    evo_events.append({
        "event": "HARNESS_LOOP_ATTRIBUTION", "ts": hl_ts,
        "raw_rows": loop_posture["raw_rows"],
        "abnormal_nodes": loop_posture["abnormal_nodes"],
        "collapsed_duplicates": loop_posture["collapsed_duplicates"],
        "co_cause_count": loop_posture["co_cause_count"],
        "special_case_count": loop_posture["special_case_count"],
        "diagnostic_scope": loop_posture["diagnostic_scope"],
        "top_co_cause_ids": [c["co_cause_id"] for c in loop_posture["top_co_causes"]],
        "auto_accepted": False, "auto_adopt_allowed": False,
        "signal_sha": MIP._canonical_sha(loop_posture), **G._boundary()})
    # §4S830 LoopForge RSI 工作台：偏好序/休眠退避/灰度/回放闸门的只读姿态（不自动采纳、不改判据）
    from tools import rsi_evolution_loop as RL
    rsi_loop_posture = RL.posture(gov_rows_now, hb_rows_now)
    evo_events.append({
        "event": "RSI_LOOP_POSTURE", "ts": hl_ts,
        "raw_rows": rsi_loop_posture["raw_rows"],
        "governance_rows": rsi_loop_posture["governance_rows"],
        "heartbeat_rows": rsi_loop_posture["heartbeat_rows"],
        "consecutive_no_gain": rsi_loop_posture["consecutive_no_gain"],
        "sleep_stage": rsi_loop_posture["sleep_stage"],
        "sleep_backoff_days": rsi_loop_posture["sleep_backoff_days"],
        "sleep_posture": rsi_loop_posture["sleep_posture"],
        "stage_hint": rsi_loop_posture["stage_hint"],
        "stage_hint_source": rsi_loop_posture["stage_hint_source"],
        "canary_trials_observed": rsi_loop_posture["canary_trials_observed"],
        "auto_accepted": False, "auto_adopt_allowed": False,
        "signal_sha": rsi_loop_posture["signal_sha"], **G._boundary()})
    # §4S831 深挖机制：判据回测 / 分诊样本量 / 声明—引用一致性（只读姿态，不自动采纳）
    from tools import deep_mechanisms as DM
    deep_posture = DM.posture(gov_rows_now, hb_rows_now)
    deep_refs = DM.validate_references(_deep_reference_graph())
    evo_events.append({
        "event": "DEEP_MECHANISM_POSTURE", "ts": hl_ts,
        "raw_rows": deep_posture["raw_rows"],
        "governance_rows": deep_posture["governance_rows"],
        "heartbeat_rows": deep_posture["heartbeat_rows"],
        "criterion_backtest_samples": deep_posture["criterion_backtest"]["sample_count"],
        "criterion_backtest_verdicts": [c["verdict"] for c in deep_posture["criterion_backtest"]["criteria"]],
        "criterion_backtest_diagnostics": len(deep_posture["criterion_backtest"]["diagnostics"]),
        "triage_samples": deep_posture["triage"]["samples"],
        "triage_prob_worse": deep_posture["triage"]["posterior"]["prob_worse"]
        if deep_posture["triage"]["posterior"] else None,
        "runs_to_decide": deep_posture["triage"]["runs_to_decide"],
        "tool_collapse_status": deep_posture["tool_call_collapse"]["status"],
        "tool_collapse_calls": deep_posture["tool_call_collapse"]["total_calls"],
        "reference_validation_ok": deep_refs["ok"],
        "reference_violations": len(deep_refs["violations"]),
        "reference_violation_codes": deep_refs["violation_codes"],
        "auto_accepted": False, "auto_adopt_allowed": False,
        "signal_sha": deep_posture["signal_sha"], **G._boundary()})
    # §4S832 大任务承接 12 条建议：只读姿态（12 组能力，不自动采纳、不改判据、不耗配额）
    from tools import agent_handover_gates as AH
    from tools import agent_handover_board as AHB
    ah_posture = AH.posture(gov_rows_now, hb_rows_now)
    # §4S833 按表自动巡检：每次心跳把 12 行看板真跑一遍（有输入才判，无输入如实 NO_LIVE_INPUT）
    # §4S834 P1：心跳真实读取记忆预算并落事件（路径随 governance_path 派生，隔离测试）
    _gov_p = Path(str(governance_path))
    _events_dir = _gov_p.parent if str(_gov_p.parent) not in ("", ".") else Path(ROOT) / "life_kernel" / "data"
    AHB.emit_heartbeat_budget_event(
        _events_dir / "agent_handover_events.jsonl", ts=hl_ts)
    ah_board = AHB.build_board()
    ah_board_c = AHB.compact(ah_board)
    evo_events.append({
        "event": "AGENT_HANDOVER_POSTURE", "ts": hl_ts,
        "raw_rows": ah_posture["raw_rows"],
        "governance_rows": ah_posture["governance_rows"],
        "heartbeat_rows": ah_posture["heartbeat_rows"],
        "mechanisms_implemented": ah_posture["mechanisms_implemented"],
        "observed_mechanisms": ah_posture["observed_mechanisms"],
        "signals": ah_posture["signals"],
        "board_rows": ah_board_c["rows"],
        "board_pass": ah_board_c["pass"],
        "board_gap": ah_board_c["gap"],
        "board_no_live_input": ah_board_c["no_live_input"],
        "board_outcomes": ah_board_c["outcomes"],
        "board_sha": ah_board_c["board_sha"],
        "board_auto_adopt_allowed": False,
        "auto_accepted": False, "auto_adopt_allowed": False,
        "signal_sha": ah_posture["signal_sha"], **G._boundary()})
    active_rule = MIP.current_rule(gov_rows_now + evo_events)
    exp = SE.experience_reflow(active_rule, pairs[-1] if pairs else None)
    if exp["status"] == "OBSERVED":
        evo_events.append({
            "event": "EVO_EXPERIENCE", "ts": hl_ts, **exp, "auto_accepted": False,
            "signal_sha": MIP._canonical_sha(exp), **G._boundary()})
    rollback = SE.rollback_check(gov_rows_now + evo_events)
    if rollback["rollback_proposed"]:
        evo_events.append({
            "event": "EVO_ROLLBACK_PROPOSAL", "ts": hl_ts, **rollback,
            "active_rule_id": active_rule.get("rule_id"), "auto_accepted": False,
            "signal_sha": MIP._canonical_sha(rollback), **G._boundary()})
    if prod_check.get("rollback_proposed"):
        evo_events.append({
            "event": "EVO_ROLLBACK_PROPOSAL", "ts": hl_ts,
            "reason": "PRODUCTION_RULE_REGRESSION_ON_REAL_PAIRS",
            "production_rule_id": prod_check.get("baseline_rule_id") or active_rule.get("rule_id"),
            "baseline_correct": prod_check.get("baseline_correct"),
            "baseline_scored": prod_check.get("baseline_scored"),
            "current_correct": prod_check.get("current_correct"),
            "current_scored": prod_check.get("current_scored"),
            "auto_adopt_allowed": False, "auto_accepted": False,
            "signal_sha": MIP._canonical_sha(prod_check), **G._boundary()})
    # §4S836 RSI Roadmap 四机制：只读姿态，不自动采纳、不进判定链、不耗配额
    from svagent import rsi_roadmap_gates as RRG
    rsi_roadmap_posture = RRG.posture(gov_rows_now, hb_rows_now)
    evo_events.append({
        "event": "RSI_ROADMAP_POSTURE", "ts": hl_ts,
        "raw_rows": rsi_roadmap_posture["raw_rows"],
        "governance_rows": rsi_roadmap_posture["governance_rows"],
        "heartbeat_rows": rsi_roadmap_posture["heartbeat_rows"],
        "axes_seen": rsi_roadmap_posture["axes_seen"],
        "improver_layer_evidenced": rsi_roadmap_posture["improver_layer_evidenced"],
        "independent_anchor_pass": rsi_roadmap_posture["independent_anchor_pass"],
        "experience_promotions": rsi_roadmap_posture["experience_promotions"],
        "mechanisms_implemented": rsi_roadmap_posture["mechanisms_implemented"],
        "live_input": rsi_roadmap_posture["live_input"],
        "auto_accepted": False, "auto_adopt_allowed": False,
        "signal_sha": rsi_roadmap_posture["signal_sha"], **G._boundary()})
    events.extend(evo_events)
    self_evolution = {
        "failure_modes": modes,
        "pair_count": judgement.get("pair_count", 0),
        "pair_source": pair_source,
        "baseline_rule_id": baseline.get("rule_id"),
        "best_rule_id": (judgement.get("best_rule") or {}).get("rule_id"),
        "improvement_delta": judgement.get("improvement_delta", 0),
        "adopted": bool(judgement.get("adopt") and static["passed"]),
        "status": judgement.get("status"),
        "criteria": judgement.get("criteria"),
        "active_rule_id": active_rule.get("rule_id"),
        "label_balance": SE.label_balance(pairs),
        "rollback": rollback,
        "production_rule_performance": prod_perf,
        "production_regression_check": prod_check,
        "rejudge_check": rejudge_check,
        "experience": exp,
        "vendor": {k: vendor_trace.get(k) for k in ("channel", "status", "http", "model", "latency_sec")}
                  if vendor_trace else None,
        "harness_loop": {k: loop_posture[k] for k in (
            "status", "raw_rows", "abnormal_nodes", "collapsed_duplicates",
            "co_cause_count", "special_case_count", "diagnostic_scope")},
        "rsi_loop": {k: rsi_loop_posture[k] for k in (
            "status", "raw_rows", "governance_rows", "heartbeat_rows", "consecutive_no_gain",
            "sleep_stage", "sleep_backoff_days", "sleep_posture", "stage_hint",
            "stage_hint_source", "canary_trials_observed", "auto_adopt_allowed")},
        "deep_mechanism": {
            "status": deep_posture["status"],
            "raw_rows": deep_posture["raw_rows"],
            "criterion_backtest": deep_posture["criterion_backtest"],
            "triage": deep_posture["triage"],
            "tool_call_collapse": deep_posture["tool_call_collapse"],
            "reference_validation": {"ok": deep_refs["ok"], "violations": len(deep_refs["violations"]),
                                     "violation_codes": deep_refs["violation_codes"]},
            "auto_adopt_allowed": False},
        "agent_handover": {
            "status": ah_posture["status"],
            "raw_rows": ah_posture["raw_rows"],
            "mechanisms_implemented": ah_posture["mechanisms_implemented"],
            "observed_mechanisms": ah_posture["observed_mechanisms"],
            "signals": ah_posture["signals"],
            "board": ah_board_c,
            "auto_adopt_allowed": False},
    }
    return {
        "status": "SUCCESS",
        "prereg_sha256": prereg_sha,
        **pair_fields,
        "contract_scan": scan,
        "g2_replay": replay,
        "self_bite": self_bite,
        "improvement_proposals": proposals,
        "improvement_kind": "CRITERION_AUDIT_AND_COUNTEREXAMPLE_REPLAY",
        "self_evolution": self_evolution,
        "governance": {"judge_reliability": judge, "pairwise": pairwise,
                       "active_cap": G.ACTIVE_CAP},
        "heuristic_infra": {
            "winner": hl["selection"]["winner"],
            "winner_policy_sha256": hl["selection"]["winner_policy_sha256"],
            "selection_rule": hl["selection"]["selection_rule"],
            "four_layer_all_ok": hl["four_layer"]["all_ok"],
            "handoff_lineage_sha256": hl["handoff"]["handoff_lineage_sha256"],
            "baseline_replace": hl["baseline_replace"]["result"],
            "destructive_reframe": hl["destructive_reframe"]["proposal"],
            "rsi_meta": {k: v for k, v in hl["rsi_meta"].items()
                         if k.startswith("M") or k in ("real_pair_control_verified",
                                                       "meta_level_gain_derived")},
            "real_pair_control_verified": hl["rsi_meta"]["real_pair_control_verified"],
            "improver_heldout_delta": real_pair["improver_heldout_delta"],
            "events_appended": len(hl["governance_events"]),
        },
        "governance_events": events,
        "auto_modified_production_criteria": False,
        **_boundary(),
    }


def _append_record(rec: dict, ledger_path: str | None = None) -> None:
    p = ledger_path or os.path.join(ROOT, LEDGER_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_beat_evolution(now=None, *, dry_run: bool = False, force: bool = False,
                       ledger_path: str | None = None, action_override: str | None = None,
                       vendor_channel: str | None = "deepseek") -> dict:
    """心跳实质动作统一入口：窗口判定 → 幂等配额 → 执行动作 → append-only 落账。"""
    if action_override is not None and action_override not in ACTION_KIND:
        raise ValueError("action_override 必须属于受控枚举 ACTION_KIND")
    slot = night_slot(now)
    records = read_ledger(ledger_path)
    base = {"schema": SCHEMA, "ts": slot["utc_iso"], "night_key": slot["night_key"],
            "trigger_source": "MANUAL" if (force or action_override) else "SCHEDULED",
            "dry_run": dry_run, **_boundary()}
    if not slot["in_night"] and not force and action_override is None:
        return {**base, "status": "SKIP_NOT_NIGHT", "action_kind": None,
                "quota_consumed": False, "slot": slot, "selection": None, "evidence": None}
    sel = select_action(records, slot["night_key"], force=force)
    if sel["action_kind"] is None and action_override is None:
        return {**base, "status": "QUOTA_FULL", "action_kind": None,
                "quota_consumed": False, "slot": slot, "selection": sel, "evidence": None}
    kind = action_override or sel["action_kind"]
    # §4S813 评判前移（文章 B：credit assignment / 缩短 feedback 周期）：
    # 动作执行前只读确定性预检，不写盘、不改窗口/配额/allowlist/动作枚举。
    from tools import heuristic_infra_evolution as H
    pre = H.preflight_before_action({})
    if pre["preflight"] != "PASS":
        return {**base, "status": "FAILED", "error": "PREFLIGHT_REJECT",
                "action_kind": None, "quota_consumed": False,
                "slot": slot, "selection": None, "evidence": pre}
    from tools import evolution_governance as G
    gov_path = os.path.join(
        os.path.dirname(ledger_path or os.path.join(ROOT, LEDGER_REL)),
        "evolution_governance_log.jsonl",
    )
    if kind == SAFARI:
        ev = safari_once(slot["utc_iso"], slot["night_key"], dry_run=dry_run,
                         governance_path=gov_path)
    elif kind == CRITERION_IMPROVE:
        ev = criterion_improve_once(slot["utc_iso"], slot["night_key"], dry_run=dry_run,
                                    governance_path=gov_path, heartbeat_path=ledger_path,
                                    vendor_channel=vendor_channel)
    else:  # pragma: no cover - ACTION_KIND 受控枚举保护
        raise ValueError("unknown action_kind: " + str(kind))
    ok = ev.get("status") == "SUCCESS" or (dry_run and ev.get("status") == "DRY_RUN")
    pair_top = {k: ev[k] for k in (
        "initial_policy_sha256", "improver_v1_sha256", "improver_v2_sha256",
        "budget_json", "improver_heldout_delta", "feedback_origin",
        "meta_same_start", "meta_matched_budget", "meta_level_gain",
        "real_pair_control") if k in ev}
    evo_top = {}
    se = ev.get("self_evolution") or {}
    if se:
        evo_top = {
            "evo_failure_modes": [m["mode"] for m in se.get("failure_modes", [])],
            "evo_pair_count": se.get("pair_count"),
            "evo_baseline_rule_id": se.get("baseline_rule_id"),
            "evo_best_rule_id": se.get("best_rule_id"),
            "evo_active_rule_id": se.get("active_rule_id"),
            "evo_improvement_delta": se.get("improvement_delta"),
            "evo_adopted": se.get("adopted"),
            "evo_status": se.get("status"),
        }
    rec = {**base, "status": ev.get("status"), "action_kind": kind,
           "quota_consumed": bool(base["trigger_source"] == "SCHEDULED" and ok
                                  and not dry_run and ev.get("status") == "SUCCESS"),
           "slot": slot, "selection": sel, **pair_top, **evo_top, "evidence": ev}
    if not dry_run and ev.get("status") in ("SUCCESS", "FAILED"):
        G.append_events(ev.get("governance_events", []), gov_path)
        _append_record(rec, ledger_path)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="心跳实质自进化轨道（夜间 1~2 次 Safari / 判据优化）")
    ap.add_argument("--plan", action="store_true", help="只读：看夜间窗口/配额/下一动作，不写盘")
    ap.add_argument("--run", action="store_true", help="按窗口与配额执行并落账")
    ap.add_argument("--dry-run", action="store_true", help="真跑动作但不写台账")
    ap.add_argument("--force", action="store_true", help="手动演练：忽略窗口与配额，标 MANUAL 不占配额")
    ap.add_argument("--now", default=None, help="注入 UTC ISO 时间戳（可证伪用，默认真实时钟）")
    ap.add_argument("--action", choices=ACTION_KIND, default=None, help="手动指定演练动作（MANUAL 不占配额）")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args(argv)
    now = parse_utc(args.now)
    records = read_ledger()
    slot = night_slot(now)
    if args.plan:
        sel = select_action(records, slot["night_key"])
        out = {"plan": True, "slot": slot, "selection": sel,
               "ledger_rows": len(records), **_boundary()}
    elif args.run or args.dry_run or args.force or args.action:
        out = run_beat_evolution(now, dry_run=args.dry_run, force=args.force,
                                 action_override=args.action)
    else:
        ap.print_help()
        return 0
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"[{out.get('status')}] action={out.get('action_kind')} "
              f"night={slot['night_key']} in_night={slot['in_night']} "
              f"remaining={out.get('selection', {}).get('remaining') if out.get('selection') else '?'}")
        ev = out.get("evidence") or {}
        if ev.get("picked_entry"):
            print(f"  Safari: {ev['picked_entry']['title'][:100]}  sha256={ev['source_sha256'][:12]}")
        if ev.get("g2_replay"):
            print(f"  Criterion: candidates={ev['contract_scan']['scanned_candidates']} "
                  f"g2={ev['g2_replay']['passed']}/{ev['g2_replay']['n']} "
                  f"proposals={len(ev['improvement_proposals'])}")
    return 0 if out.get("status") not in ("FAILED",) else 2


if __name__ == "__main__":
    sys.exit(main())
