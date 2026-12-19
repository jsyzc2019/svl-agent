"""Asset-Lifecycle discipline 探针（ALD，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-18 用户"去Safari一轮"自主检索）一手源：
Yang Zhou et al.《When to Write, Revise, and Retire: Asset Lifecycle Management for LLM Agents》
arXiv:2612.08291v2（2026-12-04 提交，2026-12-14 修订，cs.AI）。
一手：ABS_2612.08291.txt(SHA ea324894…) + METHOD_2612.08291.txt(SHA 0d5e9347…) +
FULL_TEXT.txt(SHA 244cc8a3…)，arxiv.org HTML 渲染正文逐字落盘。
只借资产生命周期的结构诚实纪律，不背书 AppWorld/ScienceWorld 实验数字、
不判任何 agent 架构优劣（KB-RSI07 存在≠有效）。

核心可借鉴机制（六个维度，均逐字锚定一手源）：
- D1 sole_writer：单一写入者。"the Manager is the only writer of the pool" /
  "Worker and Judge never modify the pool"——Worker 执行、Judge 评估、Manager 唯一改池。
- D2 evidence_recorded：每次变更带证据。"Every change to the pool is recorded" /
  "together with its supporting evidence" / "so the course of evolution can be inspected"。
- D3 revision_forms：修订四形式 amend/consolidate/narrow/retire，非只增。
  "an asset is amended when its use exposes a problem, consolidated with similar
  assets, or narrowed to a smaller scope" / "harm-dominant assets are retired"。
- D4 contribution_label：Judge 逐资产贡献标签（非只看总结果、非 Worker 自评）。
  "Judge records evidence on task" / "contribution of each delivered asset to the Manager"。
- D5 initial_assets_immutable：不修改起始资产。"a Manager writes, revises, and retires
  assets without modifying the ones the agent started with"。
- D6 diminishing_gain：收益递减、估计剩余增益。"estimates the remaining gain from further" /
  "the gain from further evolution diminishes" / "assume infinite gain" 为反例。

prereg.json SHA 2163f660… 锁于 2026-12-18 21:02:36 CST（编译前，20/20 锚点逐字命中）；
bia/深读见 research_asset_lifecycle_20261218/。BIA 五组主题词全仓零命中，genuine_gap。

六维（受控枚举，每维 4 值；ok 值唯一，其余为不同失败模式）：
  sole_writer ∈ {manager_only_writes, worker_mutates_pool, judge_mutates_pool, shared_write}
  evidence_recorded ∈ {every_change_with_evidence, changes_without_evidence, evidence_not_traceable, evidence_field_absent}
  revision_forms ∈ {amend_consolidate_narrow_retire, append_only_no_revision, retire_without_narrow, consolidate_only}
  contribution_label ∈ {judge_labels_per_asset, no_per_asset_label, label_only_outcome, worker_self_labels}
  initial_assets_immutable ∈ {start_assets_untouched, initial_assets_overwritten, initial_assets_retired, no_initial_baseline}
  diminishing_gain ∈ {further_gain_estimated_diminishes, assume_infinite_gain, gain_not_measured, gain_monotonic_claimed}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag ALD.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；
flag ALD.ASSET_LIFECYCLE_DISCIPLINE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判资产池生命周期结构诚实，
不判任何 agent 架构优劣、不背书实验数字；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ALD.ASSET_LIFECYCLE_DISCIPLINE_SCORED",
    "invalid": "ALD.INVALID_INPUT",
}

# 六维受控枚举：ok 值 + 3 个不同失败模式
_DIM_ENUM = {
    "sole_writer": ("manager_only_writes", "worker_mutates_pool", "judge_mutates_pool", "shared_write"),
    "evidence_recorded": ("every_change_with_evidence", "changes_without_evidence", "evidence_not_traceable", "evidence_field_absent"),
    "revision_forms": ("amend_consolidate_narrow_retire", "append_only_no_revision", "retire_without_narrow", "consolidate_only"),
    "contribution_label": ("judge_labels_per_asset", "no_per_asset_label", "label_only_outcome", "worker_self_labels"),
    "initial_assets_immutable": ("start_assets_untouched", "initial_assets_overwritten", "initial_assets_retired", "no_initial_baseline"),
    "diminishing_gain": ("further_gain_estimated_diminishes", "assume_infinite_gain", "gain_not_measured", "gain_monotonic_claimed"),
}
_OK = {k: v[0] for k, v in _DIM_ENUM.items()}

_SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class AldJudgment:
    subject: str
    verdict: str       # "ok" | "flag"
    code: str
    dimensions: dict
    six_fields: dict
    note: str


def _is_valid_dim(dim: str, value) -> bool:
    return isinstance(value, str) and value in _DIM_ENUM[dim]


def judge(asset_pool, *, check=None) -> AldJudgment:
    """判定资产池对象的生命周期纪律。check 参数为接口兼容占位（本探针不依赖外部判据）。

    asset_pool 须为 dict，含六维键；每维取受控枚举值（真 str）。
    非 dict / 缺维 / 非枚举 str / 字面串伪装整数或 bool → INVALID_INPUT 短路。
    """
    if not isinstance(asset_pool, dict):
        return AldJudgment("invalid_input", "flag", _A["invalid"], {}, dict(_SIX_FIELDS),
                           "R0: asset_pool 非 dict")
    dims = {}
    for dim in _DIM_ENUM:
        if dim not in asset_pool:
            return AldJudgment("invalid_input", "flag", _A["invalid"], {}, dict(_SIX_FIELDS),
                               "R0: 缺维 " + dim)
        v = asset_pool[dim]
        # bool 是 int 子类，且字面串/整数/None 伪装一律拒绝
        if isinstance(v, bool) or not _is_valid_dim(dim, v):
            return AldJudgment("invalid_input", "flag", _A["invalid"], {}, dict(_SIX_FIELDS),
                               "R0: 维 %s 值非受控枚举" % dim)
        dims[dim] = v

    # R1-R5 短路：逐维检查是否等于 ok 值；第一个违规即 flag（不事后加权）
    order = ("sole_writer", "evidence_recorded", "revision_forms",
             "contribution_label", "initial_assets_immutable", "diminishing_gain")
    for i, dim in enumerate(order):
        if dims[dim] != _OK[dim]:
            return AldJudgment("asset_pool", "flag", "ALD.%s_VIOLATION" % dim.upper(),
                               dict(dims), dict(_SIX_FIELDS),
                               "R%d: 维 %s 违规=%s" % (i + 1, dim, dims[dim]))

    return AldJudgment("asset_pool", "ok", _A["ok"], dict(dims), dict(_SIX_FIELDS),
                       "R0-R5: 六维全合规")


def selfcheck() -> dict:
    ok_pool = {k: _OK[k] for k in _DIM_ENUM}
    passed = 0
    total = 0
    failed = []

    def ck(name, actual, expect):
        nonlocal passed, total
        total += 1
        if actual == expect:
            passed += 1
        else:
            failed.append("%s: got %r want %r" % (name, actual, expect))

    # 合规样本
    r = judge(ok_pool)
    ck("ok_verdict", r.verdict, "ok")
    ck("ok_code", r.code, _A["ok"])
    ck("ok_dims", r.dimensions, ok_pool)
    ck("ok_six_fields", r.six_fields, _SIX_FIELDS)

    # 六维各一个违规样本（R1-R6 短路）
    bad_values = ("worker_mutates_pool", "changes_without_evidence", "append_only_no_revision",
                  "no_per_asset_label", "initial_assets_overwritten", "assume_infinite_gain")
    for dim, bad in zip(_DIM_ENUM, bad_values):
        p = dict(ok_pool); p[dim] = bad
        rb = judge(p)
        ck("%s_flag" % dim, rb.verdict, "flag")
        ck("%s_code" % dim, rb.code, "ALD.%s_VIOLATION" % dim.upper())

    # INVALID_INPUT：非 dict / 缺维 / 整数 / bool / None / 伪装字面串
    ck("invalid_nondict", judge("not a dict").code, _A["invalid"])
    ck("invalid_list", judge([1, 2, 3]).code, _A["invalid"])
    for dim in _DIM_ENUM:
        p = dict(ok_pool); del p[dim]
        ck("invalid_missing_%s" % dim, judge(p).code, _A["invalid"])
    for bad in (0, 1, True, False, None, "manager_only_writes ", 42):
        p = dict(ok_pool); p["sole_writer"] = bad
        ck("invalid_%r" % bad, judge(p).code, _A["invalid"])

    # 六字段恒定（含 flag 样本）
    for dim, bad in zip(_DIM_ENUM, bad_values):
        p = dict(ok_pool); p[dim] = bad
        ck("six_fields_flag_%s" % dim, judge(p).six_fields, _SIX_FIELDS)

    return {"passed": passed, "total": total, "failed": failed,
            "flag_ok": _A["ok"], "flag_invalid": _A["invalid"]}


def live_checks() -> dict:
    """纯内存受控枚举，不定义 live_regression、不写外部。"""
    ok_pool = {k: _OK[k] for k in _DIM_ENUM}
    return {
        "ok": judge(ok_pool).verdict,
        "all_dims_valid": all(_is_valid_dim(d, _OK[d]) for d in _DIM_ENUM),
        "six_fields_intact": judge(ok_pool).six_fields == _SIX_FIELDS,
        "invalid_shortcircuit": judge({"sole_writer": "worker_mutates_pool"}).code,
        "not_registered_lazy": False,  # 本模块不注册 _LAZY，仅记录自检占位
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
