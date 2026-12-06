""" PCI — Prefix Chain Identity 只读体检探针（vLLM prefix cache 文章借鉴）。

一手出处（详见 VLLM_PREFIX_CACHE_DEEP_READ_20261206.md）：
知乎《谈谈vLLM 的 prefix cache》（junjun / rainjoeno1, 编辑于 2026-11-05）§2：
- '为了保证hash相同的block，其前缀也相同，每个 block 都会使用链式 hash'；
  H_i = Hash(H_{i-1}, tuple(tokens_i), extra_i)
- '首块使用初始化的起始父 hash，可以记为 H_start；不要把它误解成一个普通输入
   token，也不要假定它跨进程必然相同'；
- extra_i 是'影响缓存身份的额外信息，例如 LoRA、多模态内容的标识'；
- '第二块一旦分叉，第三块即使 token 相同，也会因为父 hash 不同而得到不同的 hash'。

为什么是新牙（严格去重）：retention_quantification_probe.check_state_hashchain 只判
before==after==load 三段全量指纹相等，无父 hash 分叉/token tuple/extra 因子；
memory_snapshot_integrity 的身份绑定对象是持久化记忆快照；cache_prefix_stability 判的是
前缀'稳定'（方向相反，本文是前缀'区分'）。全仓无 H_i=Hash(H_{i-1},tokens_i,extra_i) 判据。

纪律：纯只读声明自洽，不承诺真有 vLLM/hash 引擎在跑（存在≠有效性 KB-META01/KB-RSI07）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 PCI.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag PCI_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、
不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"chain", "fork", "initial", "extra", "flat_hash", "token_only"})

_A = {
    "invalid": "PCI.INVALID_INPUT",
    "no_parent_dependency": "PCI.NO_PARENT_DEPENDENCY",
    "fork_same_hash": "PCI.FORK_SAME_HASH",
    "initial_misread": "PCI.INITIAL_MISREAD",
    "extra_ignored": "PCI.EXTRA_IGNORED",
    "chain_ok": "PCI.CHAIN_OK",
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
    return {"subject": subject, "pci_code": code, **_boundary_fields()}


def check_chain_dependency(subject, *, mode: str = "chain",
                           parent_hash_included: bool = True,
                           token_tuple_included: bool = True,
                           extra_factor_included: bool = True,
                           token_only_suffices: bool = False) -> dict:
    """H_i 须依赖父hash+token tuple+extra 多因子；仅token或仅父hash不足。"""
    if mode not in _MODE or _bad_bool(parent_hash_included, token_tuple_included,
                                      extra_factor_included, token_only_suffices):
        return _mk(subject, _A["invalid"])
    if mode in ("chain", "fork", "initial", "extra") and (
            not parent_hash_included or not token_tuple_included or token_only_suffices):
        return _mk(subject, _A["no_parent_dependency"])
    return _mk(subject, _A["chain_ok"])


def check_fork_separation(subject, *, mode: str = "chain",
                          fork_changes_parent_hash: bool = True,
                          same_token_same_hash_claimed: bool = False) -> dict:
    """父hash分叉后子块hash必不同；分叉却同hash拦截。"""
    if mode not in _MODE or _bad_bool(fork_changes_parent_hash, same_token_same_hash_claimed):
        return _mk(subject, _A["invalid"])
    if mode in ("chain", "fork") and (
            not fork_changes_parent_hash or same_token_same_hash_claimed):
        return _mk(subject, _A["fork_same_hash"])
    return _mk(subject, _A["chain_ok"])


def check_initial_parent(subject, *, mode: str = "chain",
                         start_hash_is_initial_parent: bool = True,
                         treat_start_as_normal_token: bool = False,
                         assume_cross_process_identical: bool = False) -> dict:
    """首块用初始化父hash H_start，非普通token，不假定跨进程相同。"""
    if mode not in _MODE or _bad_bool(start_hash_is_initial_parent,
                                      treat_start_as_normal_token,
                                      assume_cross_process_identical):
        return _mk(subject, _A["invalid"])
    if mode in ("chain", "initial") and (
            not start_hash_is_initial_parent or treat_start_as_normal_token
            or assume_cross_process_identical):
        return _mk(subject, _A["initial_misread"])
    return _mk(subject, _A["chain_ok"])


def check_extra_identity(subject, *, mode: str = "chain",
                         lora_multimodal_extra_included: bool = True,
                         extra_ignored_claimed: bool = False) -> dict:
    """extra 含 LoRA/多模态标识等影响缓存身份信息；忽略extra拦截。"""
    if mode not in _MODE or _bad_bool(lora_multimodal_extra_included, extra_ignored_claimed):
        return _mk(subject, _A["invalid"])
    if mode in ("chain", "extra") and (
            not lora_multimodal_extra_included or extra_ignored_claimed):
        return _mk(subject, _A["extra_ignored"])
    return _mk(subject, _A["chain_ok"])


def audit(subject, *, mode: str = "chain",
          parent_hash_included: bool = True, token_tuple_included: bool = True,
          extra_factor_included: bool = True, token_only_suffices: bool = False,
          fork_changes_parent_hash: bool = True, same_token_same_hash_claimed: bool = False,
          start_hash_is_initial_parent: bool = True, treat_start_as_normal_token: bool = False,
          assume_cross_process_identical: bool = False,
          lora_multimodal_extra_included: bool = True, extra_ignored_claimed: bool = False) -> dict:
    """链式hash四判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_chain_dependency(subject, mode=mode,
            parent_hash_included=parent_hash_included, token_tuple_included=token_tuple_included,
            extra_factor_included=extra_factor_included, token_only_suffices=token_only_suffices),
        check_fork_separation(subject, mode=mode,
            fork_changes_parent_hash=fork_changes_parent_hash,
            same_token_same_hash_claimed=same_token_same_hash_claimed),
        check_initial_parent(subject, mode=mode,
            start_hash_is_initial_parent=start_hash_is_initial_parent,
            treat_start_as_normal_token=treat_start_as_normal_token,
            assume_cross_process_identical=assume_cross_process_identical),
        check_extra_identity(subject, mode=mode,
            lora_multimodal_extra_included=lora_multimodal_extra_included,
            extra_ignored_claimed=extra_ignored_claimed),
    ]
    for s in steps:
        if s["pci_code"] != _A["chain_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["pci_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_parent": check_chain_dependency("c1", parent_hash_included=False)["pci_code"] == _A["no_parent_dependency"],
        "C1_token_only": check_chain_dependency("c1b", token_only_suffices=True)["pci_code"] == _A["no_parent_dependency"],
        "C1_flat_mode_ok": check_chain_dependency("c1c", mode="flat_hash", parent_hash_included=False, token_only_suffices=True)["pci_code"] == _A["chain_ok"],
        "C1_clean": check_chain_dependency("c1d")["pci_code"] == _A["chain_ok"],
        "C2_same_hash": check_fork_separation("c2", same_token_same_hash_claimed=True)["pci_code"] == _A["fork_same_hash"],
        "C2_no_fork": check_fork_separation("c2b", fork_changes_parent_hash=False)["pci_code"] == _A["fork_same_hash"],
        "C2_clean": check_fork_separation("c2c")["pci_code"] == _A["chain_ok"],
        "C3_start_as_token": check_initial_parent("c3", treat_start_as_normal_token=True)["pci_code"] == _A["initial_misread"],
        "C3_cross_process": check_initial_parent("c3b", assume_cross_process_identical=True)["pci_code"] == _A["initial_misread"],
        "C3_clean": check_initial_parent("c3c")["pci_code"] == _A["chain_ok"],
        "C4_extra_ignored": check_extra_identity("c4", extra_ignored_claimed=True)["pci_code"] == _A["extra_ignored"],
        "C4_no_extra": check_extra_identity("c4b", lora_multimodal_extra_included=False)["pci_code"] == _A["extra_ignored"],
        "C4_clean": check_extra_identity("c4c")["pci_code"] == _A["chain_ok"],
        "enum_guard": check_chain_dependency("c5", mode="maybe")["pci_code"] == _A["invalid"],
        "bool_guard": check_extra_identity("c6", extra_ignored_claimed="yes")["pci_code"] == _A["invalid"],
        "audit_no_parent": audit("c7", parent_hash_included=False)["ok"] is False,
        "audit_fork": audit("c8", same_token_same_hash_claimed=True)["ok"] is False,
        "audit_start": audit("c9", assume_cross_process_identical=True)["ok"] is False,
        "audit_extra": audit("c10", extra_ignored_claimed=True)["ok"] is False,
        "audit_flat_mode_ok": audit("c11", mode="flat_hash", parent_hash_included=False,
                                   token_only_suffices=True, same_token_same_hash_claimed=True,
                                   assume_cross_process_identical=True,
                                   extra_ignored_claimed=True)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PCI_PROBE_SCORED" if ok else "PCI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_parent": audit("live_c1", parent_hash_included=False)["ok"] is False,
        "fork": audit("live_c2", same_token_same_hash_claimed=True)["ok"] is False,
        "start": audit("live_c3", assume_cross_process_identical=True)["ok"] is False,
        "extra": audit("live_c4", extra_ignored_claimed=True)["ok"] is False,
        "flat_mode_ok": audit("live_c5", mode="flat_hash", parent_hash_included=False,
                              token_only_suffices=True, same_token_same_hash_claimed=True,
                              assume_cross_process_identical=True,
                              extra_ignored_claimed=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "PCI_LIVE_GREEN" if ok else "PCI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
