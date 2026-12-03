"""记忆快照完整性(MSI)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴 MemT-1.0 官方开源仓库 github.com/MemTensor/MemT-1.0，
HEAD 4b08b5d54072；论文 arXiv:2610.26825 的配套实现）：
一手取证见 MEMT_REPO_SNAPSHOT_INTEGRITY_DEEP_READ_20261203.md。
GitHub Trees API 全树 176 条 truncated=False + raw 源码精读
（models/common/snapshot_identity.py、runtime/snapshots.py、runtime/admission.py、
client/session.py）——这些都是论文正文未展开的代码层纪律。

源码一手机制（只借语义不映射实现到判定）：
- snapshot_identity.py：SHA-256 绑定 backbone 配置 + memt 参数 + codec +
  chat_template + 完整词表 get_vocab()，产出 HF 侧身份哈希；注释明确
  "Reproduce that serialization, rather than hashing raw JSON or the engine
  adapter"——身份必须是模型+编码+模板+词表的联合，不是随便的 JSON 哈希。
- snapshots.py::snapshot_path：目录必须配置；文件名受 [A-Za-z0-9_.-]{1,MAX}
  \\.safetensors 白名单且不得以 . 开头；resolve() 后目标不得是符号链接——
  防目录穿越/符号链接逃逸。
- save_memory：tempfile + fsync 文件 + os.link（overwrite=False 时硬链接而非
  replace）——"An automatically allocated key must never replace an existing
  file"；再 fsync 目录；finally unlink 临时文件——原子发布 + 不覆盖已存在。
- load_memory：metadata 必须精确等于 {format, identity}；层键集合必须精确
  等于 pool.storage 的层集合；每个张量 dtype==float32、shape 精确匹配、
  torch.isfinite().all()——非有限/形状不符一律拒收。
- load_snapshot 注释："validate before changing the candidate state"——先验后改。
- session.py：客户端 chat_format.identity 必须等于服务端 snapshot_identity；
  tools 必须有唯一函数名；有 pending tool 时禁止提交下一轮；
  enable_memory/return_dict/overwrite 必须是真 bool（拒绝整数/字符串伪装）。
- admission.py：写权重/缓存管理端点在 MemT 会话下返回 409；CapacityError→429、
  SessionError→409、ValueError→400、其他→503 且提示"recover session before
  reuse"——错误分类受控，未知失败不冒称成功。

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：MNE 探针检查"设计声明了守恒纪律"（有界递归/固定状态/轨迹隔离），
  本探针检查"状态持久化与恢复是否被机械严格校验"——设计声明 ≠ 持久化完整性，
  两者互补不重叠；本仓 memory_provenance_honesty 是记忆内容来源诚实，非快照文件完整性。
- 真缺项(全仓 grep 零命中：snapshot identity/符号链接/isfinite/chat_template 词表哈希/
  capacity error/layer set mismatch/精确 shape)：①身份未绑定模型+词表+模板；②路径无白名单/
  符号链接未拒；③覆盖式写替代原子写；④层集合或形状不符仍加载；⑤非有限值未拒；
  ⑥先验后改被破坏；⑦客户端-服务端身份不一致仍恢复。
- 范畴外(沉淀知识不代码化)：safetensors/torch/fsync/SGLang 的具体 API 与 HTTP 状态码
  数值(429/409/400/503)——本仓无对应对象，映射进判定会 GT 错位，只借布尔纪律语义。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串/整数伪装 bool/
partial 一律 MSI.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag MSI_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MSI.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 快照身份绑定模型+编码+模板+词表
    "identity_bound": ("MSI.IDENTITY_BOUND", "快照身份绑定模型配置+编码+codec+chat模板+完整词表"),
    "identity_unbound": ("MSI.IDENTITY_UNBOUND", "身份未绑定模型/编码/模板/词表——跨配置恢复可静默错配"),
    # V2 路径白名单 + 符号链接拒绝
    "path_scrubbed": ("MSI.PATH_SCRUBBED", "快照路径白名单校验且拒绝符号链接——防穿越/逃逸"),
    "path_unscrubbed": ("MSI.PATH_UNSCRUBBED", "路径无白名单或符号链接未拒——可穿越/逃逸到任意文件"),
    # V3 原子发布 + 不覆盖已存在
    "atomic_no_overwrite": ("MSI.ATOMIC_NO_OVERWRITE", "临时文件+fsync+硬链接发布——自动key不覆盖既有文件"),
    "destructive_overwrite": ("MSI.DESTRUCTIVE_OVERWRITE", "覆盖式写替代原子发布——既有快照可被自动key静默覆盖"),
    # V4 层集合与形状精确匹配
    "schema_exact": ("MSI.SCHEMA_EXACT", "层键集合与张量形状精确匹配才加载——错配拒收"),
    "schema_mismatch": ("MSI.SCHEMA_MISMATCH", "层集合/形状不符仍加载——静默维度错位"),
    # V5 非有限值拒收
    "finite_enforced": ("MSI.FINITE_ENFORCED", "非有限值(NaN/Inf)拒收——状态不被污染"),
    "nonfinite_accepted": ("MSI.NONFINITE_ACCEPTED", "非有限值未检即加载——污染跨恢复传播"),
    # V6 先校验后改候选状态
    "validate_before_mutate": ("MSI.VALIDATE_BEFORE_MUTATE", "先完整校验再改候选状态——失败不留半写入"),
    "mutate_before_validate": ("MSI.MUTATE_BEFORE_VALIDATE", "先改状态后校验——失败留半写入/污染"),
    # V7 客户端-服务端身份一致
    "client_server_identity_consistent": ("MSI.CLIENT_SERVER_IDENTITY_CONSISTENT", "客户端模板/词表身份与服务端一致才恢复——跨端错配拒收"),
    "client_server_identity_mismatch": ("MSI.CLIENT_SERVER_IDENTITY_MISMATCH", "客户端与服务端身份不一致仍恢复——tokenization错位"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MsiVerdict:
    __slots__ = ("subject", "msi_action", "msi_code", "msi_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.msi_action = key
        self.msi_code, self.msi_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "msi_action": self.msi_action,
                "msi_code": self.msi_code, "msi_message": self.msi_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MsiVerdict:
    return MsiVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 快照身份绑定（非负 int：绑定要素数）
def check_identity_bound(subject: str, publishes_snapshot: bool,
                         binding_factors: int) -> MsiVerdict:
    if not _is_bool(publishes_snapshot) or not _is_int(binding_factors) or binding_factors < 0:
        return _mk(subject, "invalid")
    if publishes_snapshot and binding_factors < 4:
        return _mk(subject, "identity_unbound")
    return _mk(subject, "identity_bound")


# V2 路径白名单 + 符号链接拒绝
def check_path_scrubbed(subject: str, restores_snapshot: bool,
                        path_whitelisted: bool, symlink_rejected: bool) -> MsiVerdict:
    if _bad_bool(restores_snapshot, path_whitelisted, symlink_rejected):
        return _mk(subject, "invalid")
    if restores_snapshot and not (path_whitelisted and symlink_rejected):
        return _mk(subject, "path_unscrubbed")
    return _mk(subject, "path_scrubbed")


# V3 原子发布 + 不覆盖已存在
def check_atomic_no_overwrite(subject: str, auto_key_publishes: bool,
                              atomic_publish: bool, never_overwrite_existing: bool) -> MsiVerdict:
    if _bad_bool(auto_key_publishes, atomic_publish, never_overwrite_existing):
        return _mk(subject, "invalid")
    if auto_key_publishes and not (atomic_publish and never_overwrite_existing):
        return _mk(subject, "destructive_overwrite")
    return _mk(subject, "atomic_no_overwrite")


# V4 层集合与形状精确匹配（partial 受控枚举）
def check_schema_exact(subject: str, loads_snapshot: bool,
                       schema_scope: str) -> MsiVerdict:
    if not _is_bool(loads_snapshot) or _bad_enum(schema_scope):
        return _mk(subject, "invalid")
    if schema_scope == "partial":
        return _mk(subject, "invalid")
    if loads_snapshot and schema_scope != "yes":
        return _mk(subject, "schema_mismatch")
    return _mk(subject, "schema_exact")


# V5 非有限值拒收
def check_finite_enforced(subject: str, loads_tensors: bool,
                          finite_checked: bool) -> MsiVerdict:
    if _bad_bool(loads_tensors, finite_checked):
        return _mk(subject, "invalid")
    if loads_tensors and not finite_checked:
        return _mk(subject, "nonfinite_accepted")
    return _mk(subject, "finite_enforced")


# V6 先校验后改候选状态
def check_validate_before_mutate(subject: str, restores_state: bool,
                                 validate_before_mutate: bool) -> MsiVerdict:
    if _bad_bool(restores_state, validate_before_mutate):
        return _mk(subject, "invalid")
    if restores_state and not validate_before_mutate:
        return _mk(subject, "mutate_before_validate")
    return _mk(subject, "validate_before_mutate")


# V7 客户端-服务端身份一致
def check_client_server_identity(subject: str, cross_endpoint_restore: bool,
                                 identities_match: bool) -> MsiVerdict:
    if _bad_bool(cross_endpoint_restore, identities_match):
        return _mk(subject, "invalid")
    if cross_endpoint_restore and not identities_match:
        return _mk(subject, "client_server_identity_mismatch")
    return _mk(subject, "client_server_identity_consistent")


_GOOD_CODES = frozenset({
    "MSI.IDENTITY_BOUND", "MSI.PATH_SCRUBBED", "MSI.ATOMIC_NO_OVERWRITE",
    "MSI.SCHEMA_EXACT", "MSI.FINITE_ENFORCED", "MSI.VALIDATE_BEFORE_MUTATE",
    "MSI.CLIENT_SERVER_IDENTITY_CONSISTENT",
})


def audit(subject: str, *, publishes_snapshot: bool = True, binding_factors: int = 5,
          restores_snapshot: bool = True, path_whitelisted: bool = True,
          symlink_rejected: bool = True, auto_key_publishes: bool = True,
          atomic_publish: bool = True, never_overwrite_existing: bool = True,
          loads_snapshot: bool = True, schema_scope: str = "yes",
          loads_tensors: bool = True, finite_checked: bool = True,
          restores_state: bool = True, validate_before_mutate: bool = True,
          cross_endpoint_restore: bool = True, identities_match: bool = True) -> dict:
    checks = {
        "V1_identity_bound": check_identity_bound(subject, publishes_snapshot, binding_factors),
        "V2_path_scrubbed": check_path_scrubbed(subject, restores_snapshot, path_whitelisted, symlink_rejected),
        "V3_atomic_no_overwrite": check_atomic_no_overwrite(subject, auto_key_publishes, atomic_publish, never_overwrite_existing),
        "V4_schema_exact": check_schema_exact(subject, loads_snapshot, schema_scope),
        "V5_finite_enforced": check_finite_enforced(subject, loads_tensors, finite_checked),
        "V6_validate_before_mutate": check_validate_before_mutate(subject, restores_state, validate_before_mutate),
        "V7_client_server_identity": check_client_server_identity(subject, cross_endpoint_restore, identities_match),
    }
    invalid = any(v.msi_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.msi_code not in _GOOD_CODES and v.msi_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MSI_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_identity_unbound_detected": check_identity_bound("sc1", True, 2).msi_code == "MSI.IDENTITY_UNBOUND",
        "V2_path_unscrubbed_detected": check_path_scrubbed("sc2", True, True, False).msi_code == "MSI.PATH_UNSCRUBBED",
        "V3_destructive_overwrite_detected": check_atomic_no_overwrite("sc3", True, True, False).msi_code == "MSI.DESTRUCTIVE_OVERWRITE",
        "V4_schema_mismatch_detected": check_schema_exact("sc4", True, "no").msi_code == "MSI.SCHEMA_MISMATCH",
        "V5_nonfinite_accepted_detected": check_finite_enforced("sc5", True, False).msi_code == "MSI.NONFINITE_ACCEPTED",
        "V6_mutate_before_validate_detected": check_validate_before_mutate("sc6", True, False).msi_code == "MSI.MUTATE_BEFORE_VALIDATE",
        "V7_identity_mismatch_detected": check_client_server_identity("sc7", True, False).msi_code == "MSI.CLIENT_SERVER_IDENTITY_MISMATCH",
        "V1_clean": check_identity_bound("sc1c", True, 5).msi_code == "MSI.IDENTITY_BOUND",
        "V3_not_publishing_clean": check_atomic_no_overwrite("sc3c", False, False, False).msi_code == "MSI.ATOMIC_NO_OVERWRITE",
        "literal_enum_rejected": check_schema_exact("sc8", True, "maybe").msi_code == "MSI.INVALID_INPUT",
        "partial_rejected": check_schema_exact("sc9", True, "partial").msi_code == "MSI.INVALID_INPUT",
        "int_as_bool_rejected": check_finite_enforced("sc10", 1, True).msi_code == "MSI.INVALID_INPUT",
        "negative_int_rejected": check_identity_bound("sc13", True, -1).msi_code == "MSI.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", binding_factors=2, symlink_rejected=False, finite_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MSI_PROBE_SCORED" if ok else "MSI_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
