"""Takeover 幂等锁『解锁方向』只读论证视图（§承接 BRAIN_CODE_MECHANISM_BORROW 末节）。

授权：用户『可以推进』上一轮只读提案——核验 execute_takeover 幂等锁定是否存在
"旧回执失效/被否决后如何回到可执行态"的显式路径，参照教程 dispatch.is_fallen()
硬拦截与 ReCap sample_actions 拒绝服务两个元模式。

历史论证（接线前，§4S221 / ARGUMENT_READY_NO_BYTE）：
- 幂等锁原是「单向阈值锁」：同 nonce + executed is True → 永久 ALREADY_EXECUTED，
  扫描逻辑只认 executed=True，不读回执的任何"失效/否决/撤销"标记。
- 撤销先例 revoked_nonces 原只存在于 external_attention_policy，与幂等锁不连通。
- nonce 无格式约束：takeover_request/base_beat 接受任意 nonce（含空串）。

接线后（§4S222 / 用户裁定方案A『否决→显式拒绝』，已落地 kernel.py）：
- execute_takeover 幂等去重之前新增否决早退检查：pending nonce ∈ revoked_nonces →
  reason=NONCE_REVOKED / executed=False 显式拒绝，绝不执行、绝不重放（否决只减不增）。

再接线后（§4S223 / 用户裁定方案B/C『失效→可重执行』，已落地 kernel.py）：
- 新增独立失效文件 takeover_invalidation.json（invalidated_nonces），与否决策略来源/权限分离；
  EXEC侧只读不写(防伪造：执行者不能自标失效触发重放)。
- 幂等去重守卫新增 `and pending_nonce not in invalidated_nonces`：被标失效的 nonce 跳过
  ALREADY_EXECUTED、走原白名单+三锁+真实回执路径重执行一次；否决早退在前→否决优先。
- 本探针五视图同步反映接线后真实源码；边界字段与 decision=ARGUMENT_READY_NO_BYTE
  保持不变（只读论证、不进判定、不动字节），仅 lock_kind/connected/接线SHA 等事实字段演进。

五视图：
- lock_direction_view  单向锁/否决门控静态取证
- unlock_path_view     撤销先例连通性核对
- nonce_format_view    nonce 格式与空串路径
- reexec_view          §4S223 失效→可重执行通道取证（第五视图）
- unlock_sop           受控只读 SOP（不执行）

只读纪律：静态扫描 kernel.py 源码文本 + 只读统计 exec_log/inbox；不 import 判定入口
执行、不调用 execute_takeover、不联网、不写业务盘、不读凭证、不改 kernel/权威态/KB/
基线/门禁/flag。verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False /
enters_verdict=False / 不进判定；Ambient 恒 0，不自封 L5。
"""
from __future__ import annotations

import hashlib
import json
import os
import re

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KERNEL = os.path.join(_ROOT, "life_kernel", "kernel.py")
_BASELINES = os.path.join(_ROOT, "life_kernel", "baselines.json")
_EXEC_LOG = os.path.join(_ROOT, "life_kernel", "data", "takeover_exec_log.jsonl")
_INBOX = os.path.join(_ROOT, "life_kernel", "data", "takeover_inbox.jsonl")
_POLICY = os.path.join(_ROOT, "life_kernel", "data", "external_attention_policy.json")
_INVALIDATION = os.path.join(_ROOT, "life_kernel", "data", "takeover_invalidation.json")
_PREREG = os.path.join(_ROOT, "prereg_idempotency_unlock_20261130.json")
_PREREG_WIRE = os.path.join(_ROOT, "prereg_idempotency_unlock_wire_20261201.json")
_PREREG_REEXEC_LEGACY = os.path.join(_ROOT, "prereg_idempotency_reexec_20261201.json")
# P0 合法变更 kernel 后的反向再基线预注册（保留 20261201 历史文件证明预注册链完整）
_PREREG_REEXEC = os.path.join(_ROOT, "prereg_idempotency_reexec_20261204.json")
if not os.path.exists(_PREREG_REEXEC):
    _PREREG_REEXEC = _PREREG_REEXEC_LEGACY


def _sha256(path: str) -> str:
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()
    except OSError:
        return "MISSING"


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _kernel_src() -> str:
    try:
        return open(_KERNEL, encoding="utf-8").read()
    except OSError:
        return ""


def _seven_piece() -> dict:
    try:
        return json.load(open(_BASELINES, encoding="utf-8"))["seven_piece"]
    except (OSError, KeyError, ValueError):
        return {}


def _prereg_lock_ok() -> dict:
    """预注册三层锚点：论证前 → 方案A接线后 → 方案B/C接线后（当前）。

    kernel_unchanged/wire_sha_matched 均降级为历史锚点（接线后 False=预期演进）；
    reexec_sha_matched=当前 kernel SHA 是否等于方案B/C预注册的 locked_post_wire_sha256——
    这是接线完整性判据。pre 锁原值全保留，证明每一步预注册先行。
    """
    try:
        reg = json.load(open(_PREREG, encoding="utf-8"))
        locked_arg = reg.get("locked_pre_sha256", {}).get("life_kernel/kernel.py")
    except (OSError, ValueError):
        reg, locked_arg = {}, None
    try:
        wire = json.load(open(_PREREG_WIRE, encoding="utf-8"))
        locked_post = wire.get("locked_post_wire_sha256", {}).get("life_kernel/kernel.py")
        wire_decision = wire.get("decision")
    except (OSError, ValueError):
        locked_post, wire_decision = None, None
    try:
        reexec = json.load(open(_PREREG_REEXEC, encoding="utf-8"))
        locked_reexec = reexec.get("locked_post_wire_sha256", {}).get("life_kernel/kernel.py")
        pre_reexec = reexec.get("locked_pre_sha256", {}).get("life_kernel/kernel.py")
        reexec_decision = reexec.get("decision")
    except (OSError, ValueError):
        locked_reexec, pre_reexec, reexec_decision = None, None, None
    current = _sha256(_KERNEL)
    return {
        "readable": bool(reg),
        "locked": locked_arg,
        "current": current,
        "kernel_unchanged": locked_arg == current,  # 历史锚点，接线后 False=预期
        "decision_locked": reg.get("decision"),
        "executed_locked": reg.get("executed"),
        "wire_prereg_readable": locked_post is not None,
        "wire_locked_post": locked_post,
        "wire_sha_matched": locked_post == current,  # 历史锚点（方案A后），方案B/C后 False=预期
        "wire_decision": wire_decision,
        "reexec_prereg_readable": locked_reexec is not None,
        "reexec_locked_pre": pre_reexec,
        "reexec_locked_post": locked_reexec,
        "reexec_sha_matched": locked_reexec == current,  # 当前接线完整性判据
        "reexec_decision": reexec_decision,
    }


def lock_direction_view() -> dict:
    """视图1：静态取证幂等锁是单向阈值锁，无解锁方向。不执行 execute_takeover。"""
    src = _kernel_src()
    # 定位 execute_takeover 函数体（到下一个顶层 def）
    start = src.find("def execute_takeover(")
    end = src.find("\ndef ", start + 1) if start >= 0 else -1
    body = src[start:end] if start >= 0 and end > start else ""

    has_already = "ALREADY_EXECUTED" in body
    # 幂等判定条件：同 nonce + executed is True
    pair_check = bool(re.search(
        r"source_nonce[\"']?\s*\)\s*==\s*pending_nonce[\s\S]{0,120}?executed\x27?\s*\)\s*is\s+True"
        r"|prev\.get\(\"executed\"\)\s+is\s+True",
        body,
    ))
    # 解锁方向取证：幂等块内是否出现任何"失效/否决/撤销/解锁"令牌
    unlock_tokens = ["revoked", "revoke", "invalidate", "unlock", "失效", "否决", "撤销", "解锁", "supersede", "stale"]
    found_unlock = [t for t in unlock_tokens if t.lower() in body.lower()]
    # 单向性：只认 executed=True，从不读 executed=False 后重放
    reads_executed_false = bool(re.search(r"executed[\"']?\s*\)\s*is\s+False", body))
    # 接线后：否决门控早退（NONCE_REVOKED 显式拒绝）+ 复用 revoked_nonces 通道
    has_veto_gate = "NONCE_REVOKED" in body and bool(re.search(r"veto_nonce\s+in\s+revoked_nonces", body))
    veto_only_reject = ("否决只减少执行不增加" in body) and ("executed" in body)
    # §4S223 方案B/C：失效→可重执行守卫（幂等去重条件新增 not in invalidated_nonces）
    has_reexec_guard = bool(re.search(r"pending_nonce\s+not\s+in\s+invalidated_nonces", body))
    reads_invalidation = "TAKEOVER_INVALIDATION" in body and "invalidated_nonces" in body
    # 历史单向锁判据仍保留（供对照接线前后）
    one_way = has_already and not found_unlock

    out = {
        "probe": "lock_direction_view",
        "view": 1,
        "function_located": start >= 0,
        "body_lines": body.count("\n") + 1 if body else 0,
        "has_ALREADY_EXECUTED": has_already,
        "idempotent_pair_check": pair_check,
        "unlock_tokens_in_body": found_unlock,
        "reads_executed_false": reads_executed_false,
        "has_veto_gate": has_veto_gate,
        "veto_only_reject": veto_only_reject,
        "has_reexec_guard": has_reexec_guard,
        "reads_invalidation_file": reads_invalidation,
        "lock_kind": ("VETO_GATED_REEXEC_ISOLATED"
                      if (has_already and has_veto_gate and veto_only_reject and has_reexec_guard)
                      else "VETO_GATED_THRESHOLD_LOCK" if (has_already and has_veto_gate)
                      else "ONE_WAY_THRESHOLD_LOCK" if one_way else "REVIEW_NEEDED"),
        "finding": (
            "接线后：幂等去重之前新增否决门控早退——pending nonce ∈ revoked_nonces → "
            "NONCE_REVOKED 显式拒绝（否决只减不增）；幂等守卫新增 `not in invalidated_nonces`——"
            "被标失效 nonce 跳过 ALREADY_EXECUTED 走原白名单+三锁+真实回执路径重执行一次；"
            "否决早退在前→否决优先，两通道严格隔离。原单向阈值锁论证见 §4S221 历史锚点。"
        ),
        "decision": "ARGUMENT_READY_NO_BYTE",
        "executed": False,
        "reason": "静态文本取证，不调用 execute_takeover、不改其语义；接线后语义属用户裁定方案A+B/C，边界字段不变。",
    }
    out.update(_boundary_fields())
    return out


def unlock_path_view() -> dict:
    """视图2：撤销先例 revoked_nonces 与 exec_log 幂等锁不连通。"""
    src = _kernel_src()
    revoked_lines = [
        i + 1 for i, line in enumerate(src.splitlines())
        if "revoked_nonces" in line
    ]
    # exec_log 幂等块（6005-6031 附近）是否引用 revoked_nonces
    start = src.find("def execute_takeover(")
    end = src.find("\ndef ", start + 1) if start >= 0 else -1
    body = src[start:end] if start >= 0 and end > start else ""
    body_mentions_revoked = "revoked_nonces" in body
    policy_exists = os.path.exists(_POLICY)

    # 接线后：否决只导致显式拒绝（非重执行、非解锁为可执行态）
    reject_not_reexec = ("NONCE_REVOKED" in body) and ("绝不重放" in body)
    out = {
        "probe": "unlock_path_view",
        "view": 2,
        "revoked_nonces_line_numbers": revoked_lines,
        "revoked_mechanism": "EXTERNAL_ATTENTION_POLICY",
        "takeover_body_mentions_revoked": body_mentions_revoked,
        "connected": bool(body_mentions_revoked),
        "policy_file_exists": policy_exists,
        "reject_not_reexec": reject_not_reexec,
        "wiring_semantic": "VETO_REJECT_NOT_REEXEC" if (body_mentions_revoked and reject_not_reexec) else "DISCONNECTED",
        "finding": (
            "接线后：revoked_nonces 经 §4S222 显式接入 execute_takeover 幂等去重之前——"
            "被否决 nonce → NONCE_REVOKED 结构化拒绝（executed=False），绝不执行/重放；"
            "语义是『否决→显式拒绝』（方案A），不是『否决→回到可执行态』。"
            "接线前两通道不连通的历史论证见 §4S221。"
        ),
        "reference_patterns": [
            "教程 dispatch.is_fallen()：每步硬拦截跌倒态（否决门控同属硬拦截、非放行）",
            "教程 ReCap sample_actions()：值模型拒绝服务动作，职责隔离不越界",
        ],
        "decision": "ARGUMENT_READY_NO_BYTE",
        "executed": False,
        "reason": "核对连通性属只读取证；接线语义由用户裁定方案A锁定，本视图不进判定、不动字节。",
    }
    out.update(_boundary_fields())
    return out


def reexec_view() -> dict:
    """视图5（§4S223 方案B/C）：失效→可重执行通道取证。只读静态扫描，不执行、不写。"""
    src = _kernel_src()
    start = src.find("def execute_takeover(")
    end = src.find("\ndef ", start + 1) if start >= 0 else -1
    body = src[start:end] if start >= 0 and end > start else ""

    # 独立失效文件常量存在 + 与否决策略常量分离（两通道来源隔离）
    has_const = "TAKEOVER_INVALIDATION" in src and "takeover_invalidation.json" in src
    separate_from_policy = "TAKEOVER_INVALIDATION" in src and src.count("TAKEOVER_INVALIDATION") >= 2
    # EXEC侧只读不写：全 src 中失效文件只在 open(...) 读模式出现，无 "w"/"a" 写入
    inval_lines = [l for l in src.splitlines() if "TAKEOVER_INVALIDATION" in l or "invalidated_nonces" in l]
    write_lines = [l for l in inval_lines if re.search(r"open\([^)]*[\"']w[\"']|open\([^)]*[\"']a[\"']", l)]
    exec_readonly = len(write_lines) == 0
    # 幂等守卫含 not in invalidated_nonces；否决早退在失效读取之前（逻辑序：否决优先）
    guard_skip = bool(re.search(r"if\s+pending_nonce\s+and\s+os\.path\.exists\(exec_log\)\s+and\s+pending_nonce\s+not\s+in\s+invalidated_nonces", body))
    veto_before_inval = (body.find("NONCE_REVOKED") < body.find("invalidated_nonces = set()")
                         and body.find("NONCE_REVOKED") >= 0)
    # 失效文件损坏/缺失=空集合（默认值+异常吞掉）
    defaults_empty = "invalidated_nonces = set()" in body and "except (OSError, ValueError):" in body
    # 重执行仍走白名单+三锁（这些段仍存在，未被旁路）
    whitelist_intact = all(a in body for a in ('action == "status"', 'action == "probe"', 'action == "noop"'))
    prereg = _prereg_lock_ok()

    out = {
        "probe": "reexec_view",
        "view": 5,
        "function_located": start >= 0,
        "has_invalidation_const": has_const,
        "separate_from_veto_policy": separate_from_policy,
        "exec_side_readonly": exec_readonly,
        "idempotency_guard_skips_invalidated": guard_skip,
        "veto_precedes_reexec": veto_before_inval,
        "defaults_empty_on_error": defaults_empty,
        "whitelist_intact": whitelist_intact,
        "invalidation_file_exists": os.path.exists(_INVALIDATION),
        "reexec_sha_matched": prereg.get("reexec_sha_matched"),
        "wiring_semantic": ("VETO_REJECT_REEXEC_ISOLATED"
                            if (has_const and exec_readonly and guard_skip and veto_before_inval)
                            else "REVIEW_NEEDED"),
        "finding": (
            "§4S223 方案B/C：独立失效文件 takeover_invalidation.json(invalidated_nonces)与否决策略来源/权限分离；"
            "EXEC侧只读不写(执行者不能自标失效触发重放=防伪造核心)；幂等守卫跳过被标失效nonce→走原白名单+三锁"
            "+真实回执路径重执行一次；否决早退在前→否决优先、两通道严格隔离；失效文件缺失/损坏=默认空集合。"
        ),
        "anti_forgery": [
            "EXEC侧只读失效文件、全仓无写入路径（静态取证 exec_side_readonly）",
            "非空守卫：仅 pending_nonce 非空且失效文件存在才读，空 nonce 历史兼容",
            "失效文件由用户/受控外部写，与 runner 回执写入权分离",
            "重执行仍过三锁入口 + 白名单动作 + 真实回执，无旁路",
        ],
        "reference_patterns": [
            "教程 dispatch.is_fallen()：每步硬拦截跌倒态，恢复后可继续（状态机看退出方向）",
            "教程 ReCap 三阶段 sft→value→acp：值模型只评不执行，职责隔离",
        ],
        "decision": "ARGUMENT_READY_NO_BYTE",
        "executed": False,
        "reason": "静态取证失效通道连通性/隔离/防伪造；接线语义属用户裁定方案B/C，本视图不进判定、不动字节。",
    }
    out.update(_boundary_fields())
    return out


def nonce_format_view() -> dict:
    """视图3：nonce 无格式约束、空串走历史兼容路径。只读统计，不构造请求。"""
    src = _kernel_src()
    tr_start = src.find("def takeover_request(")
    tr_end = src.find("\ndef ", tr_start + 1) if tr_start >= 0 else -1
    tr_body = src[tr_start:tr_end] if tr_start >= 0 and tr_end > tr_start else ""
    # nonce 默认 None + `nonce or ""`
    optional_nonce = bool(re.search(r"nonce\s*=\s*None", tr_body)) and 'nonce or ""' in tr_body
    # 幂等扫描的守卫：if pending_nonce and os.path.exists(exec_log)
    guarded = bool(re.search(r"if\s+pending_nonce\s+and\s+os\.path\.exists\(exec_log\)", src))

    # 只读统计 exec_log 现状
    exec_rows, executed_true, executed_false, nonces = 0, 0, 0, []
    if os.path.exists(_EXEC_LOG):
        for line in open(_EXEC_LOG, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            exec_rows += 1
            if d.get("executed") is True:
                executed_true += 1
            elif d.get("executed") is False:
                executed_false += 1
            nonces.append(str(d.get("source_nonce", "")))

    out = {
        "probe": "nonce_format_view",
        "view": 3,
        "takeover_nonce_optional": optional_nonce,
        "empty_nonce_compatible": 'nonce or ""' in tr_body,
        "idempotent_scan_guarded_by_nonempty": guarded,
        "no_format_validation": not bool(re.search(r"re\.(match|fullmatch).*nonce", tr_body)),
        "exec_log_rows": exec_rows,
        "executed_true": executed_true,
        "executed_false": executed_false,
        "nonces": nonces,
        "finding": (
            "takeover_request/base_beat 接受任意 nonce（含空串），无格式约束；"
            "幂等扫描仅在 nonce 非空且 exec_log 存在时触发。空 nonce 历史兼容走原路径——"
            "意味着『无解锁方向』缺口对空 nonce 反而不可见（不触发锁），是论证的 notable 边界。"
        ),
        "decision": "ARGUMENT_READY_NO_BYTE",
        "executed": False,
        "reason": "只读统计 exec_log + 静态扫描；不改 nonce 处理、不写回执。",
    }
    out.update(_boundary_fields())
    return out


def unlock_sop() -> dict:
    """视图4：受控只读 SOP——若用户裁定引入解锁方向，须经哪些判定权步骤。不执行。"""
    out = {
        "probe": "unlock_sop",
        "view": 4,
        "decision": "ARGUMENT_READY_NO_BYTE",
        "executed": False,
        "sop": [
            "1 用户裁定：是否引入『解锁方向』——涉及 execute_takeover 判定语义，判定权归用户，不自封 L5",
            "2 边界定义：明确何种信号构成解锁（如 exec 回执被标注失效 / 宪法三锁变更 / 用户显式否决），须先定义而非默认",
            "3 通道选择：若复用 revoked_nonces，须显式接线 external_attention_policy → exec_log 幂等锁，并全量对拍两通道",
            "4 预注册先行：锁实现前 SHA + invariants + 不变量清单；改码前再锁一次，防中途漂移",
            "5 原子写：最小必要集改 execute_takeover，同步七件套哈希（若触及基线）并全量对拍",
            "6 双闸门：SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN 全绿才允许 Git Data API 同步",
            "7 回滚声明：解锁方向一旦引入即改变幂等语义，不可逆；写明回滚不可行，只可反向再基线",
            "8 落账：SESSION_HANDOFF 记新语义 + 旧单向锁历史锚点保留",
        ],
        "reason": "本轮只出受控 SOP，不执行任何解锁接线；执行即动 kernel.py 字节+改判定语义，须用户裁定。",
    }
    out.update(_boundary_fields())
    return out


def all_views() -> dict:
    return {
        "lock_direction": lock_direction_view(),
        "unlock_path": unlock_path_view(),
        "nonce_format": nonce_format_view(),
        "reexec": reexec_view(),
        "unlock_sop": unlock_sop(),
    }


def live_regression() -> dict:
    """端到端自检：四视图只读可跑 + 预注册锁成立 + 核心字节零漂移 + 边界字段齐。"""
    v = all_views()
    prereg = _prereg_lock_ok()
    seven = _seven_piece()
    n_seven = len(seven)
    checks = {
        "reexec_sha_matched": prereg.get("reexec_sha_matched") is True,
        "seven_piece_intact": n_seven == 6,  # F3: 冻结集7→6
        "lock_veto_gated_reexec": v["lock_direction"]["lock_kind"] == "VETO_GATED_REEXEC_ISOLATED",
        "unlock_connected_reject": (v["unlock_path"]["connected"] is True
                                    and v["unlock_path"]["wiring_semantic"] == "VETO_REJECT_NOT_REEXEC"),
        "nonce_guard_confirmed": v["nonce_format"]["idempotent_scan_guarded_by_nonempty"],
        "reexec_channel_isolated": (v["reexec"]["wiring_semantic"] == "VETO_REJECT_REEXEC_ISOLATED"
                                    and v["reexec"]["exec_side_readonly"] is True
                                    and v["reexec"]["veto_precedes_reexec"] is True
                                    and v["reexec"]["idempotency_guard_skips_invalidated"] is True),
        "sop_not_executed": v["unlock_sop"]["executed"] is False,
        "all_argument_ready_no_byte": all(
            x.get("decision") == "ARGUMENT_READY_NO_BYTE"
            and x.get("verdict") == "GAP_INCONCLUSIVE"
            and x.get("verdict_unchanged") is True
            and x.get("consumed") is False
            and x.get("is_gate_verdict") is False
            and x.get("enters_verdict") is False
            and x.get("ambient_still_zero") is True
            and x.get("self_declare_L5") is False
            and x.get("executed") is False
            for x in v.values()),
    }
    ok = all(checks.values())
    return {
        "probe": "idempotency_unlock_live_regression",
        "flag": "IDEMPOTENCY_UNLOCK_READY" if ok else "IDEMPOTENCY_UNLOCK_GAP",
        "checks": checks,
        "prereg": prereg,
        "ok": ok,
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


if __name__ == "__main__":
    r = live_regression()
    print(r["flag"], r["checks"])
