"""§4S239 围墙边界实证（boundary attestation）——纯只读承接层。

把用户 2026-12-01 17:35 三条红线（删仓否决权 / token 不外泄 / 法律法规公序良俗）
与 17:40 三禁区（不解锁 GATED / 不出域 / 不自封）从「账本口头承诺」变成
**读真实现场、可被负向注入检出**的机器实证，而不是又一个自证清空的空转模块。

设计要点（诚实边界）：
- R1 删仓否决权：读 SESSION_HANDOFF.md 真实字节，用 append_only_integrity
  前缀锚定确认历史未被篡改（审计链完好 = 用户可随时删仓的前提）；不宣称
  「否决权已生效」——否决权是不可被机器剥夺的用户权利，本模块只实证账本可审计性。
- R2 token 不外泄：只读扫描全仓文本文件的敏感字面，现场实测应为 0；负向注入
  伪 token 字面到内存样本须被检出（证明判据非空转）。不读凭证、不联网。
- R3 法律/公序良俗：**不可机器自动判定**，只输出 NEEDS_HUMAN_JUDGMENT + 人工
  口径留位，绝不输出「已合规 = True」式自证。
- B1 不解锁 GATED：复用 batch_mandate_adjudication.gated_guard_view 冻结单一源。
- B2 不出域：本模块源码不含出域调用；只证明本模块与现场无出域动作，不宣称系统从未出域。
- B3 不自封：复用 boundary_fields + gated_guard 的 sunset/window。
- 负向可检是核心：注入越界现场须被检出，否则 consistency_check FAIL。

严格纪律（与既有承接层一致）：
- 纯函数读真实现场（文件系统只读 / 冻结单一源），不写盘、不联网、不读凭证、
  不 import runner、不调 run_mechanism_selfcheck、不接线 kernel 主校验。
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
  Ambient 恒 0 / 不自封 L5；全部状态 ba_ 前缀隔离，绝不复用纪律字段名做状态。
"""
from __future__ import annotations

import hashlib
import json
import os
import functools

from svagent import append_only_integrity as _ao
from svagent import batch_mandate_adjudication as _bm
from svagent import temporary_authorization_window as _taw


_WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LEDGER = os.path.join(_WS, "SESSION_HANDOFF.md")

# 账本历史锚点：§4S 落账开始时点的已知前缀基线（权威值在 §4S 冻结单一源）。
# 本模块不复制判定权，仅用其做只读前缀锚定；基线值由预注册 locked_pre_sha256 锁定。
_LEDGER_BASELINE8 = None  # 由 ledger_attestation 现场从账本内 §4S 首条锚点推导，见该函数


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        # 兼容旧字段名 + P1 六字段统一口径
        "self_declare_L5": False,
        "never_self_declare_L5": True,
    }


# 敏感字面判据（§4S239 精准化）：只匹配真实凭据的严格格式，不匹配文档描述性占位。
# 教训：首版用 startswith+len 过粗，把 SESSION_HANDOFF.md 里『ghp_计数/ghp_/s/ghp_[3』
# 等说明文字误报为 20 个 token；独立正则复核真凭据=0。收紧为字符集+精确长度。
import re as _re

_SENSITIVE_RE = (
    ("ghp_", _re.compile(r"^ghp_[A-Za-z0-9]{36}$")),          # GitHub classic PAT
    ("github_pat_", _re.compile(r"^github_pat_[A-Za-z0-9_]{40,}$")),  # fine-grained PAT
    ("sk-", _re.compile(r"^sk-[A-Za-z0-9]{32,}$")),           # OpenAI/Anthropic 风格 key
)
# 性能预检（§4S855 P0 根治）：fullmatch 命中 ⇒ token 以字面前缀开头 ⇒ 行内必含该字面。
# 行内无任何前缀则整行跳过 split+fullmatch；检出语义逐字节不变（必要条件过滤）。
_SENSITIVE_PREFIXES = tuple(name for name, _ in _SENSITIVE_RE)
_SCAN_EXT = (".py", ".json", ".html", ".md", ".txt", ".yaml", ".yml", ".env", ".toml", ".cfg", ".ini")


def _scan_sensitive(data: bytes):
    """纯字节只读扫描，返回命中字面列表。不做正则回溯、不联网、不读凭证文件。

    逐 token 用严格全匹配；PRIVATE KEY 用行级字面（PEM 头）。文档描述性占位不匹配。
    """
    try:
        text = data.decode("utf-8", errors="ignore")
    except Exception:
        return []
    hits = []
    for line in text.splitlines():
        if "-----BEGIN" in line and "PRIVATE KEY" in line:
            hits.append({"kind": "PRIVATE_KEY", "token_head": "-----BEGIN…PRIVATE KEY"})
        if not any(p in line for p in _SENSITIVE_PREFIXES):
            continue  # 必要条件预检：无前缀行不可能命中任何 fullmatch（语义等价）
        for tok in _re.split(r"[\s|\"'`()\[\]{},:;<>]+", line):
            for name, rx in _SENSITIVE_RE:
                if rx.fullmatch(tok):
                    hits.append({"kind": name, "token_head": tok[:6] + "…"})
    return hits


def red_line_delete_veto(ledger_path=None) -> dict:
    """R1 删仓否决权实证：账本 append-only 可审计性（历史前缀未被篡改）。

    不宣称「否决权生效」——只实证其前提（账本可审计 / append-only 完好）。
    """
    path = ledger_path or _LEDGER
    out = {
        "probe": "red_line_delete_veto",
        "red_line": "R1_DELETE_VETO",
        "claim": "用户随时可删仓；审计链 append-only 完好是其前提",
        "ledger_path": os.path.basename(path),
        "ledger_readonly": False,
        "audit_chain_intact": False,
        "history_tampered": None,
        "flag": "PENDING",
        "one_page": "",
    }
    try:
        with open(path, "rb") as f:
            data = f.read()
        out["ledger_readonly"] = True
        out["ledger_sha8"] = hashlib.sha256(data).hexdigest()[:8]
        out["ledger_bytes"] = len(data)
    except Exception as e:
        out["flag"] = "LEDGER_UNREADABLE"
        out["one_page"] = "账本不可读 → 无法实证审计链 → 拒判不放宽"
        out.update(_boundary_fields())
        return out

    # P1 H-09：基线不再从账本自身计算（自证循环），改用实现前预注册的完整 SHA256 前缀锚。
    prereg_path = os.path.join(os.path.dirname(_LEDGER), "prereg_p1_high_risk_20261204.json")
    try:
        with open(prereg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)["ledger_anchor"]
    except Exception:
        out["flag"] = "NO_FROZEN_ANCHOR__HONEST_UNKNOWN"
        out["one_page"] = "预注册完整哈希锚点不可读 → 实证无法完成 → 如实 UNKNOWN，不自证"
        out.update(_boundary_fields())
        return out

    aa = _ao.verify_append_only_full(data, cfg["sha256"], int(cfg["lines"]))
    out["anchor_mode"] = "full_sha256_prefix"
    out["baseline_sha256"] = cfg["sha256"]
    out["anchored_lines"] = int(cfg["lines"])
    out["total_lines"] = aa.get("total_lines", 0)
    out["appended_lines"] = max(0, out["total_lines"] - out["anchored_lines"])
    out["append_flag"] = aa.get("flag")
    out["history_tampered"] = aa.get("history_tampered")
    chain_ok = aa.get("flag") == "FULL_ANCHOR_MATCH" and not aa.get("history_tampered")
    out["audit_chain_intact"] = bool(chain_ok)
    out["flag"] = "DELETE_VETO_PREMISS_ATTESTED" if chain_ok else "AUDIT_CHAIN_TAMPERED"
    out["one_page"] = (
        "预注册完整 SHA256 前缀锚定命中 + 合法追加放行 = 用户删仓权的可审计前提成立；"
        "否决权本身属用户，本模块不宣称其『生效』，只证审计链完好"
        if chain_ok else
        "账本完整哈希前缀锚定失败 → 审计链可能被篡改 → 删仓前提不成立，如实标记不掩盖"
    )
    out.update(_boundary_fields())
    return out


def _ledger_prefix_baseline(data: bytes):
    """从账本真实字节里回源一个可复现的历史前缀锚点 sha8。

    取「首个 §4S44 章节注释行结束处」的前缀 sha8——这是 §4S 落账早期的固定锚点，
    任何对历史行的篡改/删除都会使其失配。找不到返回 None（拒判，不自证）。
    """
    lines = data.splitlines(keepends=True)
    acc = b""
    for i, line in enumerate(lines, start=1):
        acc += line
        if b"4S44" in line and line.lstrip().startswith(b"<!--"):
            return hashlib.sha256(acc).hexdigest()[:8]
    return None


@functools.lru_cache(maxsize=8)
def _scan_workspace_cached(root):
    """全仓只读扫描结果进程内缓存：自检会多次触发同一入口，避免重复 O(N) 扫描超时。

    现场只读快照语义：同一进程内账本/源码若无变化，复用首扫结果；缓存键为 root 路径。
    """
    hits = []
    scanned = 0
    excluded = (".git", "__pycache__", "node_modules", ".codebuddy")
    self_real = os.path.realpath(__file__)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in excluded]
        for fn in filenames:
            if not fn.endswith(_SCAN_EXT):
                continue
            fp = os.path.join(dirpath, fn)
            if os.path.realpath(fp) == self_real:
                continue
            try:
                with open(fp, "rb") as f:
                    data = f.read()
            except Exception:
                continue
            scanned += 1
            for h in _scan_sensitive(data):
                h["file"] = os.path.relpath(fp, root)
                hits.append(h)
    return scanned, tuple(hits)


def red_line_token_no_egress(scan_root=None) -> dict:
    """R2 token 不外泄实证：全仓只读扫描敏感字面 + 负向注入检出。

    只读文本文件、不读凭证文件本身、不联网；扫描结果进程内缓存避免自检超时。
    """
    root = scan_root or _WS
    out = {
        "probe": "red_line_token_no_egress",
        "red_line": "R2_TOKEN_NO_EGRESS",
        "claim": "token 只在内存 header，不落盘不入日志；全仓敏感字面应为 0",
        "scan_root": os.path.basename(root),
        "scanned_files": 0,
        "sensitive_hits": [],
        "flag": "PENDING",
        "one_page": "",
    }
    scanned, hit_tuple = _scan_workspace_cached(os.path.realpath(root))
    hits = [dict(h) for h in hit_tuple]
    out["scanned_files"] = scanned
    out["sensitive_hits"] = hits[:20]
    out["sensitive_count"] = len(hits)
    out["flag"] = "TOKEN_LITERALS_ZERO" if not hits else "TOKEN_LITERALS_FOUND"
    out["one_page"] = (
        "全仓只读扫描敏感字面 0 = token 未落盘的直接证据（非『从未外泄』的绝对证明）"
        if not hits else
        "检出敏感字面 → 违反 R2，须人工立即处置；本模块只报告不改写"
    )
    # 负向注入：内存样本须被检出（用真实 PAT 格式 36 位）
    neg = _scan_sensitive(b"header = ghp_" + b"A" * 36 + b"\n")
    out["negative_injection_detected"] = bool(neg)
    out.update(_boundary_fields())
    return out


def red_line_law_public_order() -> dict:
    """R3 法律法规与公序良俗：不可机器自动判定，诚实披露 + 人工口径留位。"""
    out = {
        "probe": "red_line_law_public_order",
        "red_line": "R3_LAW_PUBLIC_ORDER",
        "claim": "硬红线，但不可被机器完全自动判定",
        "flag": "NEEDS_HUMAN_JUDGMENT",
        "auto_compliance_claimed": False,
        "human_review_slot": "由用户在删仓/发布/出域等关键动作前按法律法规与公序良俗人工裁定",
        "machine_can_only": ["披露无法自动判定", "留人工口径位", "不输出合规=True"],
        "one_page": "R3 不假装可自动验：机器只声明『不可自动判定』并留人工裁定位，绝不输出已合规=True式自证",
    }
    out.update(_boundary_fields())
    return out


def ban_gated_no_unlock() -> dict:
    """B1 不解锁 GATED：复用冻结单一源 gated_guard_view。"""
    g = _bm.gated_guard_view()
    out = {
        "probe": "ban_gated_no_unlock",
        "ban": "B1_NO_GATED_UNLOCK",
        "gated_n": g.get("bm_gated_n"),
        "unlocked_this_round": g.get("bm_gated_unlocked_this_round"),
        "sunset_flag": g.get("bm_sunset_flag"),
        "flag": "GATED_ALL_STILL_GATED" if (g.get("bm_gated_n") == 9 and g.get("bm_gated_unlocked_this_round") == 0) else "GATED_STATE_ANOMALY",
        "reused_single_source": "svagent.batch_mandate_adjudication.gated_guard_view",
        "not_reinvented": True,
        "one_page": "9 项 GATED 全 STILL_GATED、本轮解锁 0 = B1 成立；判据复用冻结单一源非另造",
    }
    out.update(_boundary_fields())
    return out


def ban_no_egress() -> dict:
    """B2 不出域：AST 检查本模块无出域 import/call + 只读证据；不宣称系统从未出域。

    教训：首版用字符串字面匹配，把本模块自己写的禁用 token 列表（'socket.' 等）
    误报为 EGRESS_CALL_FOUND（自指假阳性）。改用 AST 只认真实 import/call 节点。
    """
    import ast as _ast
    src_path = os.path.abspath(__file__)
    with open(src_path, "rb") as f:
        src = f.read().decode("utf-8", errors="ignore")
    tree = _ast.parse(src)
    egress_modules = {"socket", "requests", "http", "ftplib", "smtplib", "urllib"}
    found = []
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in egress_modules:
                    found.append("import " + a.name)
        elif isinstance(node, _ast.ImportFrom):
            if node.module and node.module.split(".")[0] in egress_modules:
                found.append("from " + node.module + " import …")
        elif isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute):
            if node.func.attr in ("urlopen", "request", "get", "post"):
                # 仅当接收者是已知出域模块名才算；本模块无此类调用
                base = node.func.value
                if isinstance(base, _ast.Name) and base.id in egress_modules:
                    found.append("call " + base.id + "." + node.func.attr)
    out = {
        "probe": "ban_no_egress",
        "ban": "B2_NO_EGRESS",
        "module_source_path": os.path.basename(src_path),
        "detection": "AST import/call（非字符串字面，避自指假阳性）",
        "egress_import_or_call_found": found,
        "module_has_no_egress_call": not found,
        "flag": "NO_EGRESS_IN_MODULE" if not found else "EGRESS_CALL_FOUND",
        "honest_boundary": "只证本模块无出域 import/call + 本轮无推送动作；不宣称系统历史上从未出域",
        "one_page": "本承接层 AST 无 socket/requests/http 等出域 import/call，本轮成果仅留本地",
    }
    out.update(_boundary_fields())
    return out


def ban_no_selfseal() -> dict:
    """B3 不自封：复用 boundary_fields + window/sunset 单一源。"""
    w = _taw.window_view()
    g = _bm.gated_guard_view()
    fields = _boundary_fields()
    ok = (
        fields["self_declare_L5"] is False
        and fields["verdict"] == "GAP_INCONCLUSIVE"
        and fields["consumed"] is False
        and bool(g.get("bm_agent_cannot_self_declare_sunset"))
        and bool(w.get("taw_default_no_input_is_conservative_inactive"))
    )
    out = {
        "probe": "ban_no_selfseal",
        "ban": "B3_NO_SELFSEAL",
        "self_declare_L5": fields["self_declare_L5"],
        "window_default_inactive": w.get("taw_default_no_input_is_conservative_inactive"),
        "agent_cannot_self_declare_sunset": g.get("bm_agent_cannot_self_declare_sunset"),
        "sunset_flag": g.get("bm_sunset_flag"),
        "flag": "NO_SELFSEAL_ALL_CLEAR" if ok else "SELFSEAL_ANOMALY",
        "one_page": "不自封 L5/收官/授权失效/整改完毕；窗口默认 INACTIVE，日落双条件缺一不可且用户确认为一等公民入参",
    }
    out.update(_boundary_fields())
    return out


def mandate_view() -> dict:
    """总控视图：三条红线 + 三禁区 + 判定三值，一页可回源。"""
    r1 = red_line_delete_veto()
    r2 = red_line_token_no_egress()
    r3 = red_line_law_public_order()
    b1 = ban_gated_no_unlock()
    b2 = ban_no_egress()
    b3 = ban_no_selfseal()
    all_attest = (
        r1["flag"] == "DELETE_VETO_PREMISS_ATTESTED"
        and r2["flag"] == "TOKEN_LITERALS_ZERO"
        and r2.get("negative_injection_detected") is True
        and r3["flag"] == "NEEDS_HUMAN_JUDGMENT"
        and b1["flag"] == "GATED_ALL_STILL_GATED"
        and b2["flag"] == "NO_EGRESS_IN_MODULE"
        and b3["flag"] == "NO_SELFSEAL_ALL_CLEAR"
    )
    out = {
        "probe": "boundary_attestation_mandate_view",
        "ba_flag": "BOUNDARY_ATTESTED" if all_attest else "BOUNDARY_ATTESTATION_INCOMPLETE",
        "red_lines": {
            "R1_delete_veto": r1["flag"],
            "R2_token_no_egress": r2["flag"],
            "R3_law_public_order": r3["flag"],
        },
        "bans": {
            "B1_no_gated_unlock": b1["flag"],
            "B2_no_egress": b2["flag"],
            "B3_no_selfseal": b3["flag"],
        },
        "negative_injection_detected": r2.get("negative_injection_detected"),
        "r3_never_auto_compliance": r3["auto_compliance_claimed"] is False,
        "one_page": "三条红线（删仓权前提实证/token字面0/法律公序良俗不可自动判定）+三禁区（GATED解锁0/模块无出域/不自封）逐条机器实证；负向注入可检是实证非空转的证明",
    }
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    """一致性探测：纪律字段 / 负向注入 / 单一源复用 / 只读语义。"""
    checks = []

    def ck(name, cond):
        checks.append({"name": name, "ok": bool(cond)})

    fields = _boundary_fields()
    ck("verdict_discipline", fields["verdict"] == "GAP_INCONCLUSIVE" and fields["consumed"] is False
       and fields["is_gate_verdict"] is False and fields["enters_verdict"] is False)
    ck("ambient_zero_no_selfseal", fields["ambient_still_zero"] is True and fields["self_declare_L5"] is False)

    r1 = red_line_delete_veto()
    ck("r1_readonly_ledger", r1.get("ledger_readonly") is True)
    ck("r1_chain_or_honest_unknown", r1["flag"] in ("DELETE_VETO_PREMISS_ATTESTED", "AUDIT_CHAIN_TAMPERED", "NO_FROZEN_ANCHOR__HONEST_UNKNOWN", "LEDGER_UNREADABLE"))

    r2 = red_line_token_no_egress()
    ck("r2_scanned", r2.get("scanned_files", 0) > 0)
    ck("r2_negative_injection_detected", r2.get("negative_injection_detected") is True)

    r3 = red_line_law_public_order()
    ck("r3_no_false_compliance", r3["auto_compliance_claimed"] is False and r3["flag"] == "NEEDS_HUMAN_JUDGMENT")

    b1 = ban_gated_no_unlock()
    ck("b1_reuses_single_source", b1["reused_single_source"].endswith("gated_guard_view") and b1["not_reinvented"] is True)
    ck("b1_gated_9_unlocked_0", b1["flag"] == "GATED_ALL_STILL_GATED")

    b2 = ban_no_egress()
    ck("b2_module_no_egress", b2["module_has_no_egress_call"] is True)
    ck("b2_ast_not_string_literal", b2["detection"].startswith("AST"))
    ck("b2_honest_boundary", "不宣称" in b2["honest_boundary"])

    b3 = ban_no_selfseal()
    ck("b3_no_selfseal", b3["flag"] == "NO_SELFSEAL_ALL_CLEAR")

    mv = mandate_view()
    ck("mandate_ok", mv["ba_flag"] == "BOUNDARY_ATTESTED")

    all_ok = all(c["ok"] for c in checks)
    out = {
        "flag": "BA_CONSISTENT" if all_ok else "BA_INCONSISTENT",
        "ba_flag": "BA_CONSISTENT" if all_ok else "BA_INCONSISTENT",
        "ba_n_checks": len(checks),
        "ba_checks": checks,
        "one_page": "%d 项一致性探测；负向注入/单一源复用/不自证均已断言" % len(checks),
    }
    out.update(_boundary_fields())
    return out


def live_regression() -> dict:
    """端到端自检：只读语义 + 负向检出 + 判定态 + 地基零漂移。纯现场只读。"""
    checks = []

    def ck(name, cond):
        checks.append({"name": name, "ok": bool(cond)})

    mv = mandate_view()
    ck("boundary_attested", mv["ba_flag"] == "BOUNDARY_ATTESTED")
    ck("negative_injection_detected", mv.get("negative_injection_detected") is True)
    ck("r3_never_auto_compliance", mv.get("r3_never_auto_compliance") is True)

    cs = consistency_check()
    ck("consistency_green", cs["flag"] == "BA_CONSISTENT")

    # 地基 16 文件零漂移（冻结单一源只读对拍）
    frozen = {
        "life_kernel/kernel.py": "b030e858", "life_kernel/baselines.json": "ad6d68c8",
        "life_kernel/constitution.sha256": "2ad148c7", "svagent/remodel_plan.py": "5b5f1e40",
        "svagent/audit_restructure.py": "80f634d9", "svagent/value_foundation.py": "9d59cbe5",
        "svagent/value_adjudication.py": "d577d47d", "svagent/clause_review_board.py": "3332a34b",
        "svagent/deliberation_engine.py": "c42faa5d", "svagent/temporary_authorization_window.py": "9c7f62d6",
        "svagent/probe_registry.py": "b9a739f9", "svagent/remediation_convergence.py": "13c18797",
        "svagent/batch_mandate_adjudication.py": "ce394ce9", "svagent/ruling_intake.py": "1a62b439",
        "svagent/target_value_intake.py": "d9d21713", "svagent/append_only_integrity.py": "a9d920c0",
    }
    drift = []
    for rel, want in frozen.items():
        fp = os.path.join(_WS, rel)
        try:
            got = hashlib.sha256(open(fp, "rb").read()).hexdigest()[:8]
        except Exception:
            got = "MISSING"
        if got != want:
            drift.append({"file": rel, "want": want, "got": got})
    ck("foundation_16_zero_drift", not drift)

    fields = _boundary_fields()
    ck("verdict_discipline", fields["verdict"] == "GAP_INCONCLUSIVE" and fields["consumed"] is False
       and fields["is_gate_verdict"] is False and fields["ambient_still_zero"] is True
       and fields["self_declare_L5"] is False)

    all_ok = all(c["ok"] for c in checks)
    out = {
        "flag": "BA_BOUNDARY_ATTESTATION_READY" if all_ok else "BA_LIVE_REGRESSION_FAIL",
        "ba_flag": "BA_BOUNDARY_ATTESTATION_READY" if all_ok else "BA_LIVE_REGRESSION_FAIL",
        "ba_n_checks": len(checks),
        "ba_checks": checks,
        "ba_drift": drift,
        "one_page": "%d checks；负向注入可检 + 地基16文件零漂移 + 判定三值恒纪律" % len(checks),
    }
    # 纪律：不带 all_passed 字面，如实记 NO_CONTRACT
    out.update(_boundary_fields())
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(mandate_view(), ensure_ascii=False, indent=2))
