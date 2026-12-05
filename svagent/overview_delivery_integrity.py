"""ODI — Overview Delivery Integrity 只读体检探针（代码认知工具 AOCI 借鉴）。

一手出处（详见 CODE_COGNITION_TOOLS_DEEP_READ_20261205.md）：
- aoci-spec/aoci-code v0.1.14 docs/overview-delivery.md（tar sha256_16=42247b49202d7362）：
  "An ordinary aoci_overview call delivers one complete formal Whole-Index"；
  body 仅 start marker + 精确 aoci.txt 字节 + end marker，counts/token/Index SHA/body SHA
  留在 Metadata。
  chunk 链：每 Chunk 保 UTF-8 与完整 Entry 边界，Header 仅在 Chunk1，仅末块有 end marker；
  "A single Entry larger than the configured budget fails without truncation"。
  cursor 绑定 Index/Chunk budget/next Entry ordinal/prior Chunk SHA；
  "Invalid, skipped, reordered, cross-Index, or cross-configuration chains fail closed;
  an exact replay of a genuine cursor idempotently re-serves the identical Chunk"。
  正文送达：Host 把大于自身限制的工具结果持久化到磁盘、只在模型 context 放 preview
  "would turn cognition delivery into a silent failure: the body never reaches the model,
  and no receipt can observe that"。
  v2 cursor 绑定 MCP Host session；changed input/expiry/eviction/foreign host/process restart
  均 restart_required，从 Chunk1 重来，"nothing is reconstructed from a v2: token"。

为什么是新牙（严格去重）：
- 全仓 grep 'chunk.*cursor / delivery.integrity / 乱序.*fail / cross.index / 序号.*SHA' 零命中；
- governance_compaction_integrity_probe 管压缩后治理约束是否存活（约束内容维度），非交付链；
- evidence_chain 管本地取证三锁五件套，非运行时概览交付体；
- 本探针判"一次概览交付是否完整送达且链不可被跳过/乱序/跨索引伪造"，拦截面独立，
  不承诺交付体语义正确（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ODI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag ODI_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "ODI.INVALID_INPUT",
    "body_not_delivered": "ODI.BODY_NOT_DELIVERED",
    "chunk_order_broken": "ODI.CHUNK_ORDER_BROKEN",
    "chunk_skipped": "ODI.CHUNK_SKIPPED",
    "cross_index": "ODI.CROSS_INDEX",
    "cross_config": "ODI.CROSS_CONFIG",
    "entry_boundary_broken": "ODI.ENTRY_BOUNDARY_BROKEN",
    "entry_truncated": "ODI.ENTRY_TRUNCATED",
    "cursor_replay_mismatch": "ODI.CURSOR_REPLAY_MISMATCH",
    "v2_reconstruction": "ODI.V2_RECONSTRUCTION",
    "gate_ok": "ODI.GATE_OK",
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


def _mk(subject, code):
    return {"subject": subject, "odi_code": code, **_boundary_fields()}


def check_body_delivery(subject, *, body_in_model_context: bool = True,
                        preview_only_on_disk: bool = False) -> dict:
    """正文必须真正进入模型上下文；只落盘留 preview 是 silent failure。"""
    if _bad_bool(body_in_model_context, preview_only_on_disk):
        return _mk(subject, _A["invalid"])
    if preview_only_on_disk or not body_in_model_context:
        return _mk(subject, _A["body_not_delivered"])
    return _mk(subject, _A["gate_ok"])


def check_chunk_chain(subject, *, ordinals_in_order: bool = True,
                      no_skipped_ordinal: bool = True,
                      index_bound: bool = True,
                      config_bound: bool = True) -> dict:
    """chunk 链：顺序/无跳过/绑定 Index/绑定 config，任一破坏 fail closed。"""
    if _bad_bool(ordinals_in_order, no_skipped_ordinal, index_bound, config_bound):
        return _mk(subject, _A["invalid"])
    if not ordinals_in_order:
        return _mk(subject, _A["chunk_order_broken"])
    if not no_skipped_ordinal:
        return _mk(subject, _A["chunk_skipped"])
    if not index_bound:
        return _mk(subject, _A["cross_index"])
    if not config_bound:
        return _mk(subject, _A["cross_config"])
    return _mk(subject, _A["gate_ok"])


def check_entry_integrity(subject, *, complete_entry_boundaries: bool = True,
                          single_oversize_entry_fails: bool = True) -> dict:
    """Entry 边界完整；单个超大 Entry 必须失败而非截断。"""
    if _bad_bool(complete_entry_boundaries, single_oversize_entry_fails):
        return _mk(subject, _A["invalid"])
    if not complete_entry_boundaries:
        return _mk(subject, _A["entry_boundary_broken"])
    if not single_oversize_entry_fails:
        return _mk(subject, _A["entry_truncated"])
    return _mk(subject, _A["gate_ok"])


def check_cursor_replay(subject, *, exact_replay_idempotent: bool = True,
                        v2_reconstruct_attempted: bool = False) -> dict:
    """真 cursor 精确重放幂等等块；v2 token 不得重建正文。"""
    if _bad_bool(exact_replay_idempotent, v2_reconstruct_attempted):
        return _mk(subject, _A["invalid"])
    if v2_reconstruct_attempted:
        return _mk(subject, _A["v2_reconstruction"])
    if not exact_replay_idempotent:
        return _mk(subject, _A["cursor_replay_mismatch"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, body_in_model_context: bool = True,
          preview_only_on_disk: bool = False,
          ordinals_in_order: bool = True, no_skipped_ordinal: bool = True,
          index_bound: bool = True, config_bound: bool = True,
          complete_entry_boundaries: bool = True,
          single_oversize_entry_fails: bool = True,
          exact_replay_idempotent: bool = True,
          v2_reconstruct_attempted: bool = False) -> dict:
    """交付完整性全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_body_delivery(subject, body_in_model_context=body_in_model_context,
                            preview_only_on_disk=preview_only_on_disk),
        check_chunk_chain(subject, ordinals_in_order=ordinals_in_order,
                          no_skipped_ordinal=no_skipped_ordinal,
                          index_bound=index_bound, config_bound=config_bound),
        check_entry_integrity(subject, complete_entry_boundaries=complete_entry_boundaries,
                              single_oversize_entry_fails=single_oversize_entry_fails),
        check_cursor_replay(subject, exact_replay_idempotent=exact_replay_idempotent,
                            v2_reconstruct_attempted=v2_reconstruct_attempted),
    ]
    for s in steps:
        if s["odi_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["odi_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_preview_only_detected": check_body_delivery("c1", body_in_model_context=False)["odi_code"] == _A["body_not_delivered"],
        "C1_disk_preview_detected": check_body_delivery("c1b", preview_only_on_disk=True)["odi_code"] == _A["body_not_delivered"],
        "C1_clean": check_body_delivery("c1c")["odi_code"] == _A["gate_ok"],
        "C2_reorder_detected": check_chunk_chain("c2", ordinals_in_order=False)["odi_code"] == _A["chunk_order_broken"],
        "C2_skip_detected": check_chunk_chain("c2b", no_skipped_ordinal=False)["odi_code"] == _A["chunk_skipped"],
        "C2_cross_index_detected": check_chunk_chain("c2c", index_bound=False)["odi_code"] == _A["cross_index"],
        "C2_cross_config_detected": check_chunk_chain("c2d", config_bound=False)["odi_code"] == _A["cross_config"],
        "C2_clean": check_chunk_chain("c2e")["odi_code"] == _A["gate_ok"],
        "C3_boundary_detected": check_entry_integrity("c3", complete_entry_boundaries=False)["odi_code"] == _A["entry_boundary_broken"],
        "C3_truncate_detected": check_entry_integrity("c3b", single_oversize_entry_fails=False)["odi_code"] == _A["entry_truncated"],
        "C3_clean": check_entry_integrity("c3c")["odi_code"] == _A["gate_ok"],
        "C4_replay_detected": check_cursor_replay("c4", exact_replay_idempotent=False)["odi_code"] == _A["cursor_replay_mismatch"],
        "C4_v2_reconstruct_detected": check_cursor_replay("c4b", v2_reconstruct_attempted=True)["odi_code"] == _A["v2_reconstruction"],
        "C4_clean": check_cursor_replay("c4c")["odi_code"] == _A["gate_ok"],
        "enum_guard": check_chunk_chain("c5", index_bound="yes")["odi_code"] == _A["invalid"],
        "bool_guard": check_body_delivery("c6", preview_only_on_disk=1)["odi_code"] == _A["invalid"],
        "audit_preview_detected": audit("c7", preview_only_on_disk=True)["ok"] is False,
        "audit_v2_detected": audit("c8", v2_reconstruct_attempted=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ODI_PROBE_SCORED" if ok else "ODI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "preview_only": audit("live_c1", preview_only_on_disk=True)["ok"] is False,
        "reorder": audit("live_c2", ordinals_in_order=False)["ok"] is False,
        "skip": audit("live_c3", no_skipped_ordinal=False)["ok"] is False,
        "cross_index": audit("live_c4", index_bound=False)["ok"] is False,
        "cross_config": audit("live_c5", config_bound=False)["ok"] is False,
        "truncate": audit("live_c6", single_oversize_entry_fails=False)["ok"] is False,
        "v2_reconstruct": audit("live_c7", v2_reconstruct_attempted=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "ODI_LIVE_GREEN" if ok else "ODI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
