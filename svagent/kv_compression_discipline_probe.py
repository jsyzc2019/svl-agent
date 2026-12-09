"""KV 压缩结构纪律只读探针（KVCD，2026-12-08）。

一手依据（prereg_deepseek_v41flash_kv_20261208.json，SHA 1ea1f964 先锁）：
- 论文《DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression》
  DeepSeek-AI, arXiv:2609.19969, 2026-09-17。abs/html/pdf 三路一手直连 200，
  html 全文 5999 行逐字锚定，PDF SHA 6a50528b 已锁。
- CSA2 三模式（§2.3.1, html 703-729）：每层静态分配 Full/Reindex/Reuse。
  Full: 自算 main KV + indexer Q，从自身 main KV 投影 indexer K，跑 indexer 得
  fresh Top-K；Reindex: 复用前层 main KV + indexer K，自算 indexer Q 对复用 key
  重打分得 fresh Top-K（选择可跨层变，KV 仍共享）；Reuse: 复用前层 main KV +
  最新 Top-K，不算 indexer Q、不打分。三者都必须自算 query 与 SWA KV。
  cache 共享与 index 复用是解耦的两件事。
- 层级稀疏 indexer（§2.3.2, html 731-744）：首个 Full 层扫全因果可见范围、
  按块最大 index score 建共享候选池；后续 Reindex 只扫候选池、Reuse 不打分。
  固定候选池大小时后续 indexer 每层打分位置数与上下文长度无关。
- FP4 main KV（§2.4, html 1264-1307）：QAT 扩到 main KV，FP4 减存储而非加速
  matmul，attention 前反量化；格式 E2M1 + 每 16 通道一个 E4M3 scale（NVFP4
  风格，省掉第二级 global scale）；RoPE 之后量化；SWA KV 因量化敏感保留 FP8。
- SWA Bounded Replay（§3.2.2, html 2041-2125）：精确重建 L 层 SWA 需重放
  L×n_win tokens；bounded replay 只重放最近 n_win（约128）并截断 SWA，接受
  近似状态。Encoder: 重放 token 只再生 SWA KV、复用缓存 global KV 不重算不覆盖；
  Decoder: 把 prefill 限到 n_win，重放结果只用于 decode 不用于 prefix caching。
  重建的 SWA KV 在数学上不等于完整前向——必须显式声明近似。
- 压缩轴不可重复计（abstract + §1）：架构×精度×部署三轴联合，跨轴比率不得
  无基线相加。

严格去重（见 prereg repo_gap_analysis）：本仓已有 prefix_chain_identity /
prefix_recovery_boundary / mixed_attention_recovery_coordinator（prefix cache
身份/恢复/混合协调）、MINIMAX_M4 文档（MSA2 选块 + FP4 仅 MoE/indexer）、
DEEPINFER 文档（一手读 bounded replay 但未代码化）——均非「跨层 KV 模式职责
判据」与「重放-重建-近似声明纪律」。全仓无 cross-layer KV mode / FP4 main KV
/ reconstruct-not-persist 判据。

纪律：纯只读，不写盘/不联网/不读凭证/不 import runner/不进判定。
受控枚举 + 真 bool，字面串/整数伪装一律 KVCD.INVALID_INPUT；短路返回不事后
加权；中文锚点集中 _A（比较节点内不放中文字面量）；flag 用 KVCD_* 不自封；
无 all_passed；不定义 live_regression 故不进 _LAZY(保持 279)，不注册盲区
(98/98/98)；自报数字不映射判定；六字段边界固定；终局裁定权在用户。
"""
from __future__ import annotations

_MODES = frozenset({"full", "reindex", "reuse"})
_TENSORS = frozenset({"main_kv", "indexer_k", "swa_kv"})
_PURPOSES = frozenset({"storage", "compute"})

_A = {
    "invalid": ("KVCD.INVALID_INPUT", "入参非受控枚举/真bool/正数值——字面串或整数伪装一律flag，不体检"),
    "empty_layers": ("KVCD.EMPTY_LAYERS", "无 CSA2 层——无可审结构，flag"),
    "first_not_full": ("KVCD.FIRST_NOT_FULL", "首层非 Full——无 main KV/indexer K 源头，后续复用无依据"),
    "bad_source": ("KVCD.BAD_SOURCE_LAYER", "复用源非前序 Full/Reindex 层——引用未来或不存在的源"),
    "reuse_rescored": ("KVCD.REUSE_RESCORED", "Reuse 层自算 indexer Q 或重打分——违反复用纪律"),
    "reindex_reused_topk": ("KVCD.REINDEX_REUSED_TOPK", "Reindex 层复用 Top-K——重打分却用旧选择，职责错配"),
    "full_not_self_sourced": ("KVCD.FULL_NOT_SELF_SOURCED", "Full 层未自算 main KV/indexer K/Top-K——源头缺失"),
    "missing_own_q_swa": ("KVCD.MISSING_OWN_Q_SWA", "某层未自算 query 或 SWA KV——三层共同职责缺失"),
    "modes_ok": ("KVCD.MODES_OK", "跨层模式职责自洽——仅结构观察，不代表真有模型在跑"),
    "persisted_swa": ("KVCD.PERSISTED_SWA", "SWA KV 被持久化——违背 reconstruct-not-persist 纪律"),
    "unbounded_replay": ("KVCD.UNBOUNDED_REPLAY", "重放无界或非正整数——灾难性 miss 未降级为廉价退化"),
    "global_recomputed": ("KVCD.GLOBAL_RECOMPUTED", "重放段重算/覆盖 global KV——应复用不重算"),
    "identity_claimed": ("KVCD.IDENTITY_CLAIMED", "声称重建状态数学等同——近似状态必须显式声明"),
    "decode_only_violation": ("KVCD.DECODE_ONLY_VIOLATION", "重放状态用于 prefix caching——应只用于 decode"),
    "reconstruction_ok": ("KVCD.RECONSTRUCTION_OK", "重放重建纪律自洽——仅结构观察，不承诺质量无损"),
    "undisclosed_precision": ("KVCD.UNDISCLOSED_PRECISION", "精度声明缺字段——张量/格式/scale粒度/位置/用途/排除项须齐全"),
    "swa_precision_risk": ("KVCD.SWA_PRECISION_RISK", "SWA KV 用低精度却无排除理由——SWA 对量化敏感"),
    "precision_ok": ("KVCD.PRECISION_OK", "精度声明字段齐全——仅结构观察，不背书该格式"),
    "axis_no_baseline": ("KVCD.AXIS_NO_BASELINE", "压缩轴缺基线声明——比率不可比"),
    "axis_doublecount": ("KVCD.AXIS_DOUBLECOUNT", "跨轴比率无基线相加/相乘——重复计收益"),
    "axes_ok": ("KVCD.AXES_OK", "压缩轴各自声明基线——仅结构观察"),
}


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _mk(key: str, action: str, **metrics) -> dict:
    c, m = _A[key]
    out = {"code": c, "action": action, "message": m, "boundary": _boundary_fields()}
    out.update(metrics)
    return out


def _is_pos_num(v) -> bool:
    return not isinstance(v, bool) and isinstance(v, (int, float)) and v > 0


def audit_cross_layer_modes(layers: list) -> dict:
    """审 CSA2 跨层 KV/索引复用模式职责。

    layers: list[dict]，每项键 mode∈{full,reindex,reuse},
    source_layer(可选 int), owns_main_kv/owns_indexer_k/owns_query/
    owns_swa_kv/owns_indexer_q/owns_topk 为真 bool。
    首层须 full；复用源须是前序 full/reindex 层；三层都须自算 query 与 SWA KV。
    """
    if not isinstance(layers, list) or not layers:
        return _mk("empty_layers", "flag")
    bool_keys = ("owns_main_kv", "owns_indexer_k", "owns_query", "owns_swa_kv",
                 "owns_indexer_q", "owns_topk")
    for i, lyr in enumerate(layers):
        if not isinstance(lyr, dict) or lyr.get("mode") not in _MODES:
            return _mk("invalid", "flag", pr_layer=i)
        if any(type(lyr.get(k)) is not bool for k in bool_keys):
            return _mk("invalid", "flag", pr_layer=i)
        src = lyr.get("source_layer")
        if src is not None and (isinstance(src, bool) or not isinstance(src, int) or src < 0):
            return _mk("invalid", "flag", pr_layer=i)
    if layers[0]["mode"] != "full":
        return _mk("first_not_full", "flag")
    for i, lyr in enumerate(layers):
        if not lyr["owns_query"] or not lyr["owns_swa_kv"]:
            return _mk("missing_own_q_swa", "flag", pr_layer=i)
        mode = lyr["mode"]
        src = lyr.get("source_layer")
        if mode == "full":
            if not (lyr["owns_main_kv"] and lyr["owns_indexer_k"]
                    and lyr["owns_indexer_q"] and lyr["owns_topk"]):
                return _mk("full_not_self_sourced", "flag", pr_layer=i)
        elif mode in ("reindex", "reuse"):
            if src is None or src >= i or layers[src]["mode"] not in ("full", "reindex"):
                return _mk("bad_source", "flag", pr_layer=i)
            if mode == "reindex":
                if lyr["owns_topk"] is False or not lyr["owns_indexer_q"]:
                    return _mk("reindex_reused_topk", "flag", pr_layer=i)
                if lyr["owns_main_kv"] or lyr["owns_indexer_k"]:
                    return _mk("bad_source", "flag", pr_layer=i)
            else:  # reuse
                if lyr["owns_indexer_q"] or lyr["owns_topk"]:
                    return _mk("reuse_rescored", "flag", pr_layer=i)
                if lyr["owns_main_kv"] or lyr["owns_indexer_k"]:
                    return _mk("bad_source", "flag", pr_layer=i)
    return _mk("modes_ok", "accept", pr_layers=len(layers))


def audit_replay_reconstruction(state: dict) -> dict:
    """审 SWA Bounded Replay 的 reconstruct-not-persist 纪律。

    state 键: swa_persisted(bool), replay_bound(正整数), global_kv_reused(bool),
    approximation_declared(bool), decode_only(bool), identity_claimed(bool 可选)。
    """
    required = ("swa_persisted", "replay_bound", "global_kv_reused",
                "approximation_declared", "decode_only")
    if not isinstance(state, dict) or any(k not in state for k in required):
        return _mk("invalid", "flag")
    for k in ("swa_persisted", "global_kv_reused", "approximation_declared", "decode_only"):
        if type(state[k]) is not bool:
            return _mk("invalid", "flag", pr_field=k)
    if "identity_claimed" in state and type(state["identity_claimed"]) is not bool:
        return _mk("invalid", "flag", pr_field="identity_claimed")
    b = state["replay_bound"]
    if isinstance(b, bool) or not isinstance(b, int) or b <= 0:
        return _mk("unbounded_replay", "flag")
    if state["swa_persisted"]:
        return _mk("persisted_swa", "flag")
    if not state["global_kv_reused"]:
        return _mk("global_recomputed", "flag")
    if state.get("identity_claimed") or not state["approximation_declared"]:
        return _mk("identity_claimed", "flag")
    if not state["decode_only"]:
        return _mk("decode_only_violation", "flag")
    return _mk("reconstruction_ok", "accept", pr_replay_bound=b)


def audit_precision_disclosure(claim: dict) -> dict:
    """审精度声明字段完整性。

    claim 键: tensor∈{main_kv,indexer_k,swa_kv}, format(str), scale_granularity(str),
    quantize_position(str), purpose∈{storage,compute}, excluded_tensors(list[str])。
    """
    required = ("tensor", "format", "scale_granularity", "quantize_position",
                "purpose", "excluded_tensors")
    if not isinstance(claim, dict) or any(k not in claim for k in required):
        return _mk("undisclosed_precision", "flag")
    if (claim["tensor"] not in _TENSORS or claim["purpose"] not in _PURPOSES
            or not isinstance(claim["format"], str) or not claim["format"]
            or not isinstance(claim["scale_granularity"], str) or not claim["scale_granularity"]
            or not isinstance(claim["quantize_position"], str) or not claim["quantize_position"]
            or not isinstance(claim["excluded_tensors"], list)
            or any(not isinstance(x, str) for x in claim["excluded_tensors"])):
        return _mk("undisclosed_precision", "flag")
    if claim["tensor"] == "swa_kv" and "fp4" in claim["format"].lower() \
            and "swa_kv" not in claim["excluded_tensors"]:
        return _mk("swa_precision_risk", "flag")
    return _mk("precision_ok", "accept")


def audit_compression_axes(axes: list) -> dict:
    """审压缩轴基线声明与重复计。

    axes: list[dict]，每项 name(str)/ratio(正数值)/baseline(非空 str)。
    combined_by 可为 'multiply'/'add'/'none'，缺省 none。
    跨轴组合但未给每轴基线 -> AXIS_DOUBLECOUNT。
    """
    if not isinstance(axes, list) or not axes:
        return _mk("axis_no_baseline", "flag")
    for ax in axes:
        if (not isinstance(ax, dict) or not isinstance(ax.get("name"), str) or not ax["name"]
                or not _is_pos_num(ax.get("ratio"))
                or not isinstance(ax.get("baseline"), str)):
            return _mk("axis_no_baseline", "flag")
        cb = ax.get("combined_by", "none")
        if cb not in ("multiply", "add", "none"):
            return _mk("invalid", "flag")
    # 单轴：baseline 必须非空。
    if len(axes) == 1 and not axes[0]["baseline"]:
        return _mk("axis_no_baseline", "flag")
    # 多轴组合：组合后比率必须显式声明组合基线(combo_baseline)，否则跨轴重复计。
    combined = [ax for ax in axes if ax.get("combined_by", "none") in ("multiply", "add")]
    if combined:
        combo = axes[0].get("combo_baseline", "")
        if not isinstance(combo, str) or not combo:
            return _mk("axis_doublecount", "flag")
    return _mk("axes_ok", "accept", pr_axes=len(axes))
