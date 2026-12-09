"""
RSIJ — RSI 归属只读判据探针（张俊林 SITS2026 演讲借鉴）

目的：把"强RSI/无人值守"与"数据RSI/模型RSI"、"Auto Harness 双层循环"、
"两种比较基线"这四类结构纪律做成机械可证伪的只读判据；不产出进步声明、
不进入任何判定、不自封 L5。

一手来源：《离真正的 RSI 还有多远？》(CSDN, 2026-12)
  张俊林《AI 自我迭代改进（RSI）：方法、实践及其局限》@ 2026 奇点智能技术大会
  https://mp.weixin.qq.com/s/le0CoOFbkOnYT4yR_Vq2uA

纪律：
- 前缀 RSIJ；纯只读；无 live_regression（_LAZY 保持 279）
- 受控枚举 + 真 bool（bool 伪装 int 一律 flag）
- 中文锚点集中 _A；六字段边界固定；不自封；不注册盲区
- 自报数字不进判定（pr_ 前缀隔离）

prereg: prereg_rsi_zhangjunlin_attendedness_20261208.json SHA8 af44eb9c
"""

from __future__ import annotations

# ---- 中文锚点集中区（_A）---------------------------------------------------
_A = {
    "five_conditions": (
        "designs_architecture", "finds_cleans_data", "runs_training",
        "better_version", "successor_iterates_without_human_reorg",
    ),
    "human_reorg": "human_reorganizes_between_versions",
    "strong_claimed": "strong_rsi_claimed",
    "targets": ("data", "task", "environment", "harness", "weights", "training_loop"),
    "non_weight_targets": ("data", "task", "environment", "harness"),
    "loop_fields": (
        "outer_proposes_rewrite", "inner_runs_eval", "keep_only_if_better",
        "aggregate_score_defined", "score_feeds_back", "eval_split",
    ),
    "baseline_types": ("initial_model", "production_system"),
    # 真实演讲/工程语境用中文指代基线；受控枚举词 + 中文别名都算"显式指名"
    "baseline_aliases": {
        "production_system": ("production_system", "线上", "线上系统", "线上模型", "线上融合"),
        "initial_model": ("initial_model", "初始模型", "平台初始模型", "平台初始"),
    },
    "boundary": {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    },
}

# 代码中出现的英文码值（受控枚举，非中文锚点）
_CODES = frozenset({
    "RSIJ.STRONG_RSI_UNATTENDED", "RSIJ.ATTENDED_OR_PARTIAL",
    "RSIJ.SUCCESSOR_REORG_BY_HUMAN", "RSIJ.MODEL_RSI_OVERCLAIM",
    "RSIJ.MODEL_RSI_CONSISTENT", "RSIJ.TWO_LOOP_OK",
    "RSIJ.NO_RETENTION_GATE", "RSIJ.EVAL_CONTAMINATION_RISK",
    "RSIJ.OPEN_LOOP", "RSIJ.BASELINE_OK", "RSIJ.BASELINE_MISMATCH",
    "RSIJ.BASELINE_UNDECLARED", "RSIJ.INVALID_INPUT",
})


def _boundary() -> dict:
    return dict(_A["boundary"])


def _mk(code: str, action: str, *, pr_: dict | None = None) -> dict:
    """统一返回结构；pr_ 内自报数字仅占位，不进判定。"""
    assert code in _CODES, code
    out = {"code": code, "action": action, "boundary": _boundary()}
    if pr_:
        out["pr_"] = dict(pr_)
    return out


def _is_bool(v) -> bool:
    """真 bool：拒绝 int 伪装（1/0）、字符串、None。"""
    return type(v) is bool


def _all_true_bools(obj: dict, fields) -> bool:
    return all(_is_bool(obj.get(f)) for f in fields)


def classify_rsi_attendedness(claim: dict) -> dict:
    """
    强RSI/无人值守归属判据。

    五条件全真且版本间无人工重组 → STRONG_RSI_UNATTENDED（仅结构判定，
    不自封、不进判定）。任一条件缺失却声称强RSI → ATTENDED_OR_PARTIAL。
    五条件全真但版本间由人重组 → SUCCESSOR_REORG_BY_HUMAN。
    """
    if not isinstance(claim, dict):
        return _mk("RSIJ.INVALID_INPUT", "flag", pr_={"src": "非 dict 输入"})
    five = _A["five_conditions"]
    need = five + (_A["human_reorg"], _A["strong_claimed"])
    if not _all_true_bools(claim, need):
        return _mk("RSIJ.INVALID_INPUT", "flag",
                   pr_={"src": "字段缺失或非真bool(bool伪装int一律flag)"})
    missing = [f for f in five if not claim[f]]
    if claim[_A["human_reorg"]]:
        return _mk("RSIJ.SUCCESSOR_REORG_BY_HUMAN", "flag",
                   pr_={"src": "版本间人工重组, 非无人值守"})
    if missing and claim[_A["strong_claimed"]]:
        return _mk("RSIJ.ATTENDED_OR_PARTIAL", "flag",
                   pr_={"src": "强RSI声称但条件不全", "missing": len(missing)})
    if not missing:
        return _mk("RSIJ.STRONG_RSI_UNATTENDED", "accept",
                   pr_={"src": "五条件结构成立, 仅结构判定非等级声明"})
    return _mk("RSIJ.ATTENDED_OR_PARTIAL", "accept",
               pr_={"src": "未声称强RSI且条件不全, 有人值守"})


def classify_modification_target(claim: dict) -> dict:
    """
    数据RSI vs 模型RSI 归属判据。

    modification_target∈受控枚举；改的是 data/task/environment/harness
    却声称模型RSI且权重未变 → MODEL_RSI_OVERCLAIM。
    """
    if not isinstance(claim, dict):
        return _mk("RSIJ.INVALID_INPUT", "flag", pr_={"src": "非 dict 输入"})
    tgt = claim.get("modification_target")
    bools = ("model_weights_changed", "ai_completed_training", "claimed_model_rsi")
    if not isinstance(tgt, str) or tgt not in _A["targets"] or not _all_true_bools(claim, bools):
        return _mk("RSIJ.INVALID_INPUT", "flag",
                   pr_={"src": "modification_target非受控枚举或bool字段非真bool"})
    if tgt in _A["non_weight_targets"] and claim["claimed_model_rsi"] and not claim["model_weights_changed"]:
        return _mk("RSIJ.MODEL_RSI_OVERCLAIM", "flag",
                   pr_={"src": "改数据/任务/环境/数据策略却称模型RSI"})
    if tgt in ("weights", "training_loop") and claim["model_weights_changed"] and claim["ai_completed_training"]:
        return _mk("RSIJ.MODEL_RSI_CONSISTENT", "accept",
                   pr_={"src": "权重改变且AI完成训练, 一致"})
    return _mk("RSIJ.MODEL_RSI_CONSISTENT", "accept",
               pr_={"src": "未称模型RSI, 归属一致"})


def audit_auto_harness_loop(loop: dict) -> dict:
    """
    Auto Harness 双层循环完整性判据。

    外层提改动/内层评测/仅更好时保留/聚合分数/分数回流/评测切分六项全真 → OK。
    缺保留门 → NO_RETENTION_GATE；缺评测切分 → EVAL_CONTAMINATION_RISK；
    缺分数回流 → OPEN_LOOP。
    """
    if not isinstance(loop, dict):
        return _mk("RSIJ.INVALID_INPUT", "flag", pr_={"src": "非 dict 输入"})
    fields = _A["loop_fields"]
    if not _all_true_bools(loop, fields):
        return _mk("RSIJ.INVALID_INPUT", "flag",
                   pr_={"src": "循环字段缺失或非真bool(bool伪装int一律flag)"})
    if not loop["keep_only_if_better"]:
        return _mk("RSIJ.NO_RETENTION_GATE", "flag",
                   pr_={"src": "无保留门, 无选择压力"})
    if not loop["eval_split"]:
        return _mk("RSIJ.EVAL_CONTAMINATION_RISK", "flag",
                   pr_={"src": "训练/验证未切分, 评测污染"})
    if not loop["score_feeds_back"]:
        return _mk("RSIJ.OPEN_LOOP", "flag",
                   pr_={"src": "聚合分数未回流外层, 非闭环"})
    if not loop["outer_proposes_rewrite"] or not loop["inner_runs_eval"] or not loop["aggregate_score_defined"]:
        return _mk("RSIJ.OPEN_LOOP", "flag",
                   pr_={"src": "外层/内层/聚合有缺, 循环不完整"})
    return _mk("RSIJ.TWO_LOOP_OK", "accept",
               pr_={"src": "双层循环结构成立, 仅结构判定"})


def audit_baseline_comparison(cmp: dict) -> dict:
    """
    两种比较基线一致性判据。

    baseline_type∈{initial_model, production_system} 且需声明 baseline_value。
    claimed_basis 显式指向另一基线 → BASELINE_MISMATCH；未声明 → BASELINE_UNDECLARED。
    """
    if not isinstance(cmp, dict):
        return _mk("RSIJ.INVALID_INPUT", "flag", pr_={"src": "非 dict 输入"})
    bt = cmp.get("baseline_type")
    basis = cmp.get("claimed_basis")
    imp = cmp.get("claimed_improvement")
    bv = cmp.get("baseline_value")
    if not isinstance(bt, str) or bt not in _A["baseline_types"]:
        return _mk("RSIJ.BASELINE_UNDECLARED", "flag",
                   pr_={"src": "未声明受控基线类型"})
    if not isinstance(basis, str) or imp is None or bv is None:
        return _mk("RSIJ.BASELINE_UNDECLARED", "flag",
                   pr_={"src": "缺 claimed_basis/improvement/baseline_value"})
    other = "production_system" if bt == "initial_model" else "initial_model"
    if any(alias in basis for alias in _A["baseline_aliases"][other]):
        return _mk("RSIJ.BASELINE_MISMATCH", "flag",
                   pr_={"src": "声称依据与声明基线不符"})
    return _mk("RSIJ.BASELINE_OK", "accept",
               pr_={"src": "基线声明一致, 仅结构判定"})


# 冻结锚点入口（供测试/自体检调用，不写文件）
def frozen_anchors() -> dict:
    return {
        "prefix": "RSIJ",
        "prereg_sha8": "af44eb9c",
        "lazy_expected": 279,
        "self_declare_L5": False,
        "live_regression": False,
        "boundary": _boundary(),
    }
