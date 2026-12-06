""" PRB — Prefix Recovery Boundary 只读体检探针（vLLM prefix cache 文章借鉴）。

一手出处（详见 VLLM_PREFIX_CACHE_DEEP_READ_20261206.md）：
知乎《谈谈vLLM 的 prefix cache》（junjun / rainjoeno1, 2026-11-05）§1/3/4/5/6：
- 'BlockPool 管公共物理资源；请求侧的 manager 管这个请求用了哪些块；block table 把请求
   的逻辑位置映射到物理 block'（三层分离）；
- '停止查找，不是因为 hash 链证明了后面的 hash 一定不存在...只是 full attention 的这条
   常见恢复路径需要从开头连续可用的前缀，中间缺了一块，就不能把后面的块直接算成连续命中'；
- '命中查询和正式占用不是一回事...若这个块原来的 ref_cnt 为 0，还要先把它从可回收的
   空闲队列中移走'（touch）+'不能让刚命中的、原本空闲的块又被自己的后续分配选作牺牲块'；
- 'ref_cnt = 0 也不等于缓存马上失效...free 是请求不再占用这块空间；evict 是旧缓存内容
   不再作为可命中条目保留。二者不是同一个时刻'；
- 'PagedAttention 已经把逻辑 token 位置和物理缓存位置分开了...通过 block table 去读'（零拷贝）；
- 'SWA 则可以只查询到某个恢复点之前、足以覆盖窗口的连续后缀...从较后的候选位置向前扫描
   寻找足够长的连续命中段...只找到两个不连续的块，不能恢复一个完整的窗口'；
- '如果采用类似 EAGLE 的投机解码，那么还需要恢复模型的 hidden states...为此额外回退或
   重算一个 block'。

为什么是新牙（严格去重）：speculative_execution_gate 是 overlay 预执行确认门非 touch/ref_cnt；
no_replay_recovery 仅'从下一步继续'抽象相似；governance_compaction G4 / memory_lifecycle
语义相反对象；unified_mem_fallback 明确零拷贝不在范围。全仓无查找≠占用/free≠evict/SWA窗口判据。

纪律：纯只读声明自洽，不承诺真有 PagedAttention/推理引擎在跑（KB-META01/KB-RSI07）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 PRB.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag PRB_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、
不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"full", "touch", "evict", "swa", "hidden", "flat", "conflated"})

_A = {
    "invalid": "PRB.INVALID_INPUT",
    "layer_conflated": "PRB.LAYER_CONFLATED",
    "lookup_adopt_conflated": "PRB.LOOKUP_ADOPT_CONFLATED",
    "free_equals_evict": "PRB.FREE_EQUALS_EVICT",
    "zero_copy_denied": "PRB.ZERO_COPY_DENIED",
    "swa_boundary_wrong": "PRB.SWA_BOUNDARY_WRONG",
    "hidden_state_ignored": "PRB.HIDDEN_STATE_IGNORED",
    "recovery_ok": "PRB.RECOVERY_OK",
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
    return {"subject": subject, "prb_code": code, **_boundary_fields()}


def check_three_layer(subject, *, mode: str = "full",
                      pool_manager_table_separated: bool = True,
                      merge_all_to_one: bool = False) -> dict:
    """BlockPool/请求manager/block table 三职责须分离；混到一处拦截。"""
    if mode not in _MODE or _bad_bool(pool_manager_table_separated, merge_all_to_one):
        return _mk(subject, _A["invalid"])
    if mode != "flat" and (not pool_manager_table_separated or merge_all_to_one):
        return _mk(subject, _A["layer_conflated"])
    return _mk(subject, _A["recovery_ok"])


def check_contiguous_prefix(subject, *, mode: str = "full",
                            stop_due_to_continuity: bool = True,
                            claim_later_hash_absent: bool = False) -> dict:
    """停止查找因恢复需从头连续可用前缀，不得宣称'后续hash必不存在'。"""
    if mode not in _MODE or _bad_bool(stop_due_to_continuity, claim_later_hash_absent):
        return _mk(subject, _A["invalid"])
    if mode in ("full", "conflated") and (not stop_due_to_continuity or claim_later_hash_absent):
        return _mk(subject, _A["lookup_adopt_conflated"])
    return _mk(subject, _A["recovery_ok"])


def check_touch_adopt(subject, *, mode: str = "full",
                      lookup_and_adopt_separated: bool = True,
                      zero_ref_moved_before_increment: bool = True,
                      just_hit_block_can_be_victim: bool = False) -> dict:
    """命中查询与正式占用两时刻分离，ref_cnt=0先移空闲队列再+1。"""
    if mode not in _MODE or _bad_bool(lookup_and_adopt_separated,
                                      zero_ref_moved_before_increment,
                                      just_hit_block_can_be_victim):
        return _mk(subject, _A["invalid"])
    if mode in ("full", "touch") and (
            not lookup_and_adopt_separated or not zero_ref_moved_before_increment
            or just_hit_block_can_be_victim):
        return _mk(subject, _A["lookup_adopt_conflated"])
    return _mk(subject, _A["recovery_ok"])


def check_free_vs_evict(subject, *, mode: str = "full",
                        zero_ref_only_reclaimable: bool = True,
                        index_removed_only_on_realloc: bool = True,
                        free_equals_evict: bool = False) -> dict:
    """ref_cnt=0只可回收≠删除内容/hash索引，重分配才移除。"""
    if mode not in _MODE or _bad_bool(zero_ref_only_reclaimable,
                                      index_removed_only_on_realloc, free_equals_evict):
        return _mk(subject, _A["invalid"])
    if mode in ("full", "evict") and (
            not zero_ref_only_reclaimable or not index_removed_only_on_realloc or free_equals_evict):
        return _mk(subject, _A["free_equals_evict"])
    return _mk(subject, _A["recovery_ok"])


def check_zero_copy_blocktable(subject, *, mode: str = "full",
                               no_copy_no_contiguous_tensor: bool = True,
                               requires_tensor_copy: bool = False) -> dict:
    """命中后不拷贝不拼连续tensor，经block table读（声明自洽，不承诺真引擎）。"""
    if mode not in _MODE or _bad_bool(no_copy_no_contiguous_tensor, requires_tensor_copy):
        return _mk(subject, _A["invalid"])
    if mode == "full" and (not no_copy_no_contiguous_tensor or requires_tensor_copy):
        return _mk(subject, _A["zero_copy_denied"])
    return _mk(subject, _A["recovery_ok"])


def check_swa_window(subject, *, mode: str = "full",
                     recover_only_window_suffix: bool = True,
                     scan_backward_for_restore_point: bool = True,
                     require_continuous_suffix: bool = True,
                     two_discontinuous_blocks_suffice: bool = False,
                     require_from_block_zero: bool = False) -> dict:
    """SWA只恢复覆盖窗口的连续后缀，从后向前找恢复点，不要求第0块连续。"""
    if mode not in _MODE or _bad_bool(recover_only_window_suffix, scan_backward_for_restore_point,
                                      require_continuous_suffix, two_discontinuous_blocks_suffice,
                                      require_from_block_zero):
        return _mk(subject, _A["invalid"])
    if mode == "swa" and (
            not recover_only_window_suffix or not scan_backward_for_restore_point
            or not require_continuous_suffix or two_discontinuous_blocks_suffice
            or require_from_block_zero):
        return _mk(subject, _A["swa_boundary_wrong"])
    return _mk(subject, _A["recovery_ok"])


def check_hidden_state(subject, *, mode: str = "full",
                       spec_decode_needs_hidden_state: bool = True,
                       fallback_one_more_block: bool = True,
                       ignore_hidden_state: bool = False) -> dict:
    """投机解码需恢复hidden states，命中末尾时须额外回退/重算一块。"""
    if mode not in _MODE or _bad_bool(spec_decode_needs_hidden_state,
                                      fallback_one_more_block, ignore_hidden_state):
        return _mk(subject, _A["invalid"])
    if mode == "hidden" and (
            not spec_decode_needs_hidden_state or not fallback_one_more_block or ignore_hidden_state):
        return _mk(subject, _A["hidden_state_ignored"])
    return _mk(subject, _A["recovery_ok"])


def audit(subject, *, mode: str = "full",
          pool_manager_table_separated: bool = True, merge_all_to_one: bool = False,
          stop_due_to_continuity: bool = True, claim_later_hash_absent: bool = False,
          lookup_and_adopt_separated: bool = True, zero_ref_moved_before_increment: bool = True,
          just_hit_block_can_be_victim: bool = False,
          zero_ref_only_reclaimable: bool = True, index_removed_only_on_realloc: bool = True,
          free_equals_evict: bool = False,
          no_copy_no_contiguous_tensor: bool = True, requires_tensor_copy: bool = False,
          recover_only_window_suffix: bool = True, scan_backward_for_restore_point: bool = True,
          require_continuous_suffix: bool = True, two_discontinuous_blocks_suffice: bool = False,
          require_from_block_zero: bool = False,
          spec_decode_needs_hidden_state: bool = True, fallback_one_more_block: bool = True,
          ignore_hidden_state: bool = False) -> dict:
    """恢复边界七判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_three_layer(subject, mode=mode,
            pool_manager_table_separated=pool_manager_table_separated, merge_all_to_one=merge_all_to_one),
        check_contiguous_prefix(subject, mode=mode,
            stop_due_to_continuity=stop_due_to_continuity, claim_later_hash_absent=claim_later_hash_absent),
        check_touch_adopt(subject, mode=mode,
            lookup_and_adopt_separated=lookup_and_adopt_separated,
            zero_ref_moved_before_increment=zero_ref_moved_before_increment,
            just_hit_block_can_be_victim=just_hit_block_can_be_victim),
        check_free_vs_evict(subject, mode=mode,
            zero_ref_only_reclaimable=zero_ref_only_reclaimable,
            index_removed_only_on_realloc=index_removed_only_on_realloc,
            free_equals_evict=free_equals_evict),
        check_zero_copy_blocktable(subject, mode=mode,
            no_copy_no_contiguous_tensor=no_copy_no_contiguous_tensor,
            requires_tensor_copy=requires_tensor_copy),
        check_swa_window(subject, mode=mode,
            recover_only_window_suffix=recover_only_window_suffix,
            scan_backward_for_restore_point=scan_backward_for_restore_point,
            require_continuous_suffix=require_continuous_suffix,
            two_discontinuous_blocks_suffice=two_discontinuous_blocks_suffice,
            require_from_block_zero=require_from_block_zero),
        check_hidden_state(subject, mode=mode,
            spec_decode_needs_hidden_state=spec_decode_needs_hidden_state,
            fallback_one_more_block=fallback_one_more_block, ignore_hidden_state=ignore_hidden_state),
    ]
    for s in steps:
        if s["prb_code"] != _A["recovery_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["prb_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_merged": check_three_layer("c1", merge_all_to_one=True)["prb_code"] == _A["layer_conflated"],
        "C1_flat_mode_ok": check_three_layer("c1b", mode="flat", merge_all_to_one=True)["prb_code"] == _A["recovery_ok"],
        "C1_clean": check_three_layer("c1c")["prb_code"] == _A["recovery_ok"],
        "C2_hash_absent": check_contiguous_prefix("c2", claim_later_hash_absent=True)["prb_code"] == _A["lookup_adopt_conflated"],
        "C2_no_continuity": check_contiguous_prefix("c2b", stop_due_to_continuity=False)["prb_code"] == _A["lookup_adopt_conflated"],
        "C2_clean": check_contiguous_prefix("c2c")["prb_code"] == _A["recovery_ok"],
        "C3_lookup_eq_adopt": check_touch_adopt("c3", lookup_and_adopt_separated=False)["prb_code"] == _A["lookup_adopt_conflated"],
        "C3_victim": check_touch_adopt("c3b", just_hit_block_can_be_victim=True)["prb_code"] == _A["lookup_adopt_conflated"],
        "C3_touch_mode_ok": check_touch_adopt("c3c", mode="flat", lookup_and_adopt_separated=False, just_hit_block_can_be_victim=True)["prb_code"] == _A["recovery_ok"],
        "C3_clean": check_touch_adopt("c3d")["prb_code"] == _A["recovery_ok"],
        "C4_free_eq_evict": check_free_vs_evict("c4", free_equals_evict=True)["prb_code"] == _A["free_equals_evict"],
        "C4_index_early": check_free_vs_evict("c4b", index_removed_only_on_realloc=False)["prb_code"] == _A["free_equals_evict"],
        "C4_clean": check_free_vs_evict("c4c")["prb_code"] == _A["recovery_ok"],
        "C5_copy": check_zero_copy_blocktable("c5", requires_tensor_copy=True)["prb_code"] == _A["zero_copy_denied"],
        "C5_clean": check_zero_copy_blocktable("c5b")["prb_code"] == _A["recovery_ok"],
        "C6_swa_from_zero": check_swa_window("c6", mode="swa", require_from_block_zero=True)["prb_code"] == _A["swa_boundary_wrong"],
        "C6_swa_discontinuous": check_swa_window("c6b", mode="swa", two_discontinuous_blocks_suffice=True)["prb_code"] == _A["swa_boundary_wrong"],
        "C6_full_mode_ok": check_swa_window("c6c", mode="full", require_from_block_zero=True)["prb_code"] == _A["recovery_ok"],
        "C6_clean": check_swa_window("c6d", mode="swa")["prb_code"] == _A["recovery_ok"],
        "C7_hidden": check_hidden_state("c7", mode="hidden", ignore_hidden_state=True)["prb_code"] == _A["hidden_state_ignored"],
        "C7_hidden_mode_ok": check_hidden_state("c7b", mode="hidden")["prb_code"] == _A["recovery_ok"],
        "C7_clean": check_hidden_state("c7c")["prb_code"] == _A["recovery_ok"],
        "enum_guard": check_three_layer("c8", mode="maybe")["prb_code"] == _A["invalid"],
        "bool_guard": check_touch_adopt("c9", just_hit_block_can_be_victim="yes")["prb_code"] == _A["invalid"],
        "audit_merged": audit("c10", merge_all_to_one=True)["ok"] is False,
        "audit_hash_absent": audit("c11", claim_later_hash_absent=True)["ok"] is False,
        "audit_victim": audit("c12", just_hit_block_can_be_victim=True)["ok"] is False,
        "audit_free_eq_evict": audit("c13", free_equals_evict=True)["ok"] is False,
        "audit_swa": audit("c14", mode="swa", require_from_block_zero=True)["ok"] is False,
        "audit_hidden": audit("c15", mode="hidden", ignore_hidden_state=True)["ok"] is False,
        "audit_clean": audit("c16")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PRB_PROBE_SCORED" if ok else "PRB_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "merged": audit("live_c1", merge_all_to_one=True)["ok"] is False,
        "hash_absent": audit("live_c2", claim_later_hash_absent=True)["ok"] is False,
        "victim": audit("live_c3", just_hit_block_can_be_victim=True)["ok"] is False,
        "free_evict": audit("live_c4", free_equals_evict=True)["ok"] is False,
        "swa": audit("live_c5", mode="swa", require_from_block_zero=True)["ok"] is False,
        "hidden": audit("live_c6", mode="hidden", ignore_hidden_state=True)["ok"] is False,
        "flat_mode_ok": audit("live_c7", mode="flat", merge_all_to_one=True,
                              requires_tensor_copy=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "PRB_LIVE_GREEN" if ok else "PRB_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
