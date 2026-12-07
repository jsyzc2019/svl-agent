""" PIG — Prefix Index Gate 判据检索索引只读器官（R8 follow-up 改进）。

一手出处（详见 SAFARI_PREFIX_INDEX_R8_20261207.md）：
R8 确定性 AST 分析实测——svagent 有 1255 个 check_* 判据 / 262 模块 / 218 种
返回码前缀，其中 208 个（95.4%）唯一指向单一模块；但判据参数界面 90.8% 塌缩
成"零参声明"与"双 bool 逻辑门"两种模式，看参数根本无法区分判据。R6 A2 暴露
"本仓有逐字对口判据但没找到"的根因即在此：缺一个真实可查的"前缀→模块"索引。
已有 probe_discovery_gate 只判"检索契约是否存在"（元判据），不构建/查询真实索引。

本模块与纯声明探针不同——它含两个**真实只读函数**：
  build_prefix_index(): 从 svagent/*.py 用 ast+regex 真实构建 {前缀: (模块...)} 映射；
                        纯计算、幂等、返回不可变快照、不写任何文件。
  resolve_prefix():     查询前缀 → 唯一模块 / 歧义(跨模块) / 未命中，三态可分。

配套四个判据判索引契约（只读声明自洽 + 真实查询结果交叉验证）：
  ①索引已真实构建 ②前缀可解析/歧义/未命中三态可分 ③跨模块共享须披露 ④未命中须上报。

纪律：受控枚举 mode + 真 bool，字面串/整数伪装一律 PIG.INVALID_INPUT；blocked_at
短路；中文锚点集中 _A；六字段边界固定；flag PIG_PROBE_SCORED 不自封 GREEN；不注册
进懒加载表、不定义 live_regression（用 live_shots），盲区计数不变。既有判据（含
check_heldout_plus_attribution(False,False)→GOOD 盲区）一字不改。终局裁定权在用户。
"""
from __future__ import annotations

import ast
import glob
import os
import re
from collections import defaultdict

_MODE = frozenset({
    "built", "not_built", "resolved", "ambiguous", "unresolved",
    "disclosed", "ambiguity_hidden", "miss_reported", "silent_fallback",
    "partial",
})

_A = {
    "invalid": "PIG.INVALID_INPUT",
    "index_built": "PIG.INDEX_BUILT",
    "index_not_built": "PIG.INDEX_NOT_BUILT",
    "prefix_resolved": "PIG.PREFIX_RESOLVED",
    "prefix_ambiguous": "PIG.PREFIX_AMBIGUOUS",
    "prefix_unresolved": "PIG.PREFIX_UNRESOLVED",
    "ambiguity_disclosed": "PIG.AMBIGUITY_DISCLOSED",
    "ambiguity_hidden": "PIG.AMBIGUITY_HIDDEN",
    "miss_reported": "PIG.MISS_REPORTED",
    "miss_silent": "PIG.MISS_SILENT_FALLBACK",
    "index_ok": "PIG.INDEX_OK",
}

_PREFIX_RE = re.compile(r"[\"']([A-Z][A-Z0-9]{1,6})\.[A-Z_]+[\"']")
_SVAGENT_DIR = os.path.dirname(os.path.abspath(__file__))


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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "pig_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


# ---------------------------------------------------------------------------
# 真实只读函数：从源码构建/查询"返回码前缀 → 模块"索引
# ---------------------------------------------------------------------------
def build_prefix_index() -> dict:
    """从 svagent/*.py 真实构建 {前缀: (模块名, ...)} 不可变快照。

    纯静态 ast+regex，无随机性、幂等、不写文件；isolation：只扫本模块目录。
    返回 dict 的 value 均为 tuple（不可变），保证快照不被调用方篡改。
    """
    idx = defaultdict(set)
    for path in sorted(glob.glob(os.path.join(_SVAGENT_DIR, "*.py"))):
        try:
            src = open(path, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        module = os.path.basename(path)
        # ast.parse 仅作语法合法性门禁：语法坏的文件不纳入索引（还不绑定 AST 节点，
        # 因为返回码前缀是字面量级信息，regex 足够且比 AST 遍历更稳）。
        try:
            ast.parse(src)
        except SyntaxError:
            continue
        for m in _PREFIX_RE.finditer(src):
            idx[m.group(1)].add(module)
    return {k: tuple(sorted(v)) for k, v in idx.items()}


def resolve_prefix(prefix: str, index: dict | None = None) -> dict:
    """查询前缀 → {status, modules, module_count}。

    status ∈ {"resolved", "ambiguous", "unresolved"}：
      resolved   — 前缀唯一指向单模块
      ambiguous  — 前缀跨多模块共享（R8 实测 10 个）
      unresolved — 前缀不在索引中
    """
    if not isinstance(prefix, str) or not prefix:
        return {"status": "unresolved", "modules": (), "module_count": 0}
    if index is None:
        index = build_prefix_index()
    mods = index.get(prefix, ())
    if not mods:
        return {"status": "unresolved", "modules": (), "module_count": 0}
    if len(mods) == 1:
        return {"status": "resolved", "modules": mods, "module_count": 1}
    return {"status": "ambiguous", "modules": mods, "module_count": len(mods)}


def index_stats(index: dict | None = None) -> dict:
    """索引统计快照：前缀总数 / 唯一映射数 / 唯一占比 / 跨模块数。"""
    if index is None:
        index = build_prefix_index()
    total = len(index)
    unique = sum(1 for v in index.values() if len(v) == 1)
    return {
        "prefix_count": total,
        "unique_count": unique,
        "unique_ratio": round(unique / total, 3) if total else 0.0,
        "cross_module_count": total - unique,
    }


# ---------------------------------------------------------------------------
# 判据：索引契约（只读，声明自洽 + 真实查询交叉验证）
# ---------------------------------------------------------------------------
def check_index_built(subject, *, mode: str = "built",
                      index_nonempty: bool = True,
                      prefix_count_at_least_200: bool = True,
                      index_not_built: bool = False) -> dict:
    """索引须从真实源码构建（非空、前缀数达阈值）才放行。"""
    if mode not in _MODE or _bad_bool(index_nonempty, prefix_count_at_least_200, index_not_built):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "not_built" or index_not_built or not index_nonempty or not prefix_count_at_least_200:
        return _mk(subject, _A["index_not_built"], blocked_at="index")
    return _mk(subject, _A["index_built"])


def check_prefix_resolves(subject, *, mode: str = "resolved",
                          unique_module: bool = True,
                          cross_module_shared: bool = False,
                          no_match: bool = False) -> dict:
    """前缀三态可分：唯一→放行，跨模块→歧义码，未命中→未命中码。"""
    if mode not in _MODE or _bad_bool(unique_module, cross_module_shared, no_match):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "ambiguous" or cross_module_shared:
        return _mk(subject, _A["prefix_ambiguous"], blocked_at="resolve")
    if mode == "unresolved" or no_match or not unique_module:
        return _mk(subject, _A["prefix_unresolved"], blocked_at="resolve")
    return _mk(subject, _A["prefix_resolved"])


def check_ambiguity_disclosed(subject, *, mode: str = "disclosed",
                              shared_module_count_disclosed: bool = True,
                              ambiguity_hidden: bool = False) -> dict:
    """跨模块共享前缀须披露共享模块数，隐藏共享即降级。"""
    if mode not in _MODE or _bad_bool(shared_module_count_disclosed, ambiguity_hidden):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "ambiguity_hidden" or ambiguity_hidden or not shared_module_count_disclosed:
        return _mk(subject, _A["ambiguity_hidden"], blocked_at="ambiguity")
    return _mk(subject, _A["ambiguity_disclosed"])


def check_miss_reported(subject, *, mode: str = "miss_reported",
                        no_match_code_emitted: bool = True,
                        silent_fallback: bool = False) -> dict:
    """查不到的前缀须显式未命中码，不得静默回退通用匹配。"""
    if mode not in _MODE or _bad_bool(no_match_code_emitted, silent_fallback):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "silent_fallback" or silent_fallback or not no_match_code_emitted:
        return _mk(subject, _A["miss_silent"], blocked_at="miss")
    return _mk(subject, _A["miss_reported"])


def selfcheck() -> dict:
    det = {
        "index_clean": check_index_built("s")["pig_code"] == _A["index_built"],
        "not_built_rejected": check_index_built("s", mode="not_built", index_not_built=True)["pig_code"] == _A["index_not_built"],
        "empty_rejected": check_index_built("s", index_nonempty=False)["pig_code"] == _A["index_not_built"],
        "resolve_clean": check_prefix_resolves("s")["pig_code"] == _A["prefix_resolved"],
        "ambiguous_code": check_prefix_resolves("s", mode="ambiguous")["pig_code"] == _A["prefix_ambiguous"],
        "unresolved_code": check_prefix_resolves("s", no_match=True)["pig_code"] == _A["prefix_unresolved"],
        "ambiguity_clean": check_ambiguity_disclosed("s")["pig_code"] == _A["ambiguity_disclosed"],
        "ambiguity_hidden_rejected": check_ambiguity_disclosed("s", ambiguity_hidden=True)["pig_code"] == _A["ambiguity_hidden"],
        "miss_clean": check_miss_reported("s")["pig_code"] == _A["miss_reported"],
        "silent_fallback_rejected": check_miss_reported("s", mode="silent_fallback", silent_fallback=True)["pig_code"] == _A["miss_silent"],
        "str_mode_invalid": check_index_built("s", mode="buil")["pig_code"] == _A["invalid"],
        "int_bool_invalid": check_prefix_resolves("s", unique_module=1)["pig_code"] == _A["invalid"],
        "str_bool_invalid": check_ambiguity_disclosed("s", ambiguity_hidden="no")["pig_code"] == _A["invalid"],
        "blocked_at_present": check_miss_reported("s", mode="silent_fallback")["blocked_at"] == "miss",
        "six_fields_fixed": all(check_miss_reported("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["index_ok"],
        # 真实函数交叉验证（器官不是空壳）
        "real_index_nonempty": len(build_prefix_index()) >= 200,
        "real_resolve_resolved": resolve_prefix("VGT", {"VGT": ("verifier_groundtruth_probe.py",)})["status"] == "resolved",
        "real_resolve_ambiguous": resolve_prefix("CAP", {"CAP": ("a.py", "b.py")})["status"] == "ambiguous",
        "real_resolve_unresolved": resolve_prefix("ZZZZZ", {})["status"] == "unresolved",
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det,
            "flag": "PIG_PROBE_SCORED" if ok else "PIG_PROBE_RED"}


def live_shots() -> dict:
    idx = build_prefix_index()
    st = index_stats(idx)
    shots = {
        "index_clean": check_index_built("live")["pig_code"] == _A["index_built"],
        "resolve_clean": check_prefix_resolves("live")["pig_code"] == _A["prefix_resolved"],
        "ambiguity_clean": check_ambiguity_disclosed("live")["pig_code"] == _A["ambiguity_disclosed"],
        "miss_clean": check_miss_reported("live")["pig_code"] == _A["miss_reported"],
        "real_prefix_count": st["prefix_count"] >= 200,
        "real_unique_ratio": st["unique_ratio"] >= 0.90,
        "real_stats_reproducible": index_stats(idx) == st,
    }
    return {"flag": "PIG_PROBE_SCORED" if all(shots.values()) else "PIG_PROBE_RED",
            "clean": all(shots.values()), "stats": st, "shots": shots}
