"""共享前缀去重的结构等价纪律探针（TPEG，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 用户指定阅读借鉴）微信文章一手源：
《M4 作者解读｜MiniMax Sparse Attention 2：从硬件第一性原理到超长上下文训推与 Agent RL 系统》
Xunhao.Lai(MiniMax-M4 Attention 架构作者)，公众号「机器学习算法与自然语言处理」，2026-12-16；
URL https://mp.weixin.qq.com/s/3S4NteJnBpayAxx6RpG_lw。
curl 直连为反爬空壳(65 chars)，正文经 WebFetch 渲染落盘 article_body.txt(12328 chars, SHA cac5c9e1…)；
交叉验证论文 arXiv:2612.07395v1(SHA 5454224b…)。工程数字(3.09×/4.41×/1.4×-2.5×/66%/69%/
25%-83%)self-reported 按 KB-RSI07 折价，只借结构诚实语义、不背书产品断言、不声称复现。

去重提示：本仓已于 20261216 借鉴 MSA2 规模跃迁声明诚实(RVST)，那是小规模消融外推/regime
匹配/anti-drift/预测-实测对拍，与本文 Tree-MSA 机制不同构，不重复。

核心可借鉴机制（Tree-MSA，只借结构诚实语义，五个维度）：
- M merge_equivalence：共享执行轨迹合并去重须与独立处理严格等价——
  "把同一轨迹的多条分支合并成一棵前缀树，通过树掩码隔离各分支的可见历史，让公共前缀在训练时只算一次"、
  "只有输入 token、预测 target 和图片输入完全一致的前缀才合并共享"，按 16-token block 对齐，
  "反向梯度在共享前缀上累加，最终梯度与拆成多条独立序列训练严格一致"；若任意 token 位置分叉，
  "同一个物理 block 内就会混入不同分支的 token"，破坏各分支 block 划分与 Top-k 选块。
- F fork_taxonomy：分叉来源须三分类——重分词(BPE 切分差异)/上下文管理(裁剪压缩早期历史)/
  重试与改写(harness 回滚/规范化工具参数)。映射：差异归因须分类，不笼统合并。
- S split_strategy：前缀树超 packing 上限须拆子树，按子树总 token 数最多优先(Heavy-first DFS)——
  "优先排子树总 token 数最多的那个分支"，重复前缀占比最小(4.3% vs 插入序 31.3%)。
- L load_by_visible_span：负载/可见性须按真实逻辑区间(可见祖先历史总长)而非物理位置——
  "物理位置和计算量不再挂钩"、"根据每个 query 的可见祖先区间，统计各 chunk 真实要扫的历史总长度"。
- K tree_mask_compile：树掩码按 tile 粒度预编译三态隔离——Empty(整块不可见跳过)/Full(整块可见
  无掩码归约)/Partial(分支边界 bitmask 过滤)，一次编译多层复用。

prereg.json SHA 52cbf176… 锁于 2026-12-17 22:46:31 CST（编译前）；深读/bia 见
research_wechat_msa2_tree_20261217/。

BIA 去重：全仓 454 探针 Grep 14 类正则 + Explore 逐字核验 12 近亲（负面断言覆盖律）。
前缀树/prefix_tree/tree_mask/Heavy-first/block_align/可见祖先 全仓 0 命中；近亲
prefix_chain_identity(判区分非合并等价)/prefix_recovery_boundary(逻辑物理分离)/RVST(规模跃迁)/
independent_reference_parity(严格对账但对象不同)/governance_compaction_integrity(有效上下文)均不同构。
五机制 genuine gap → 编译 TPEG。

五维（受控枚举）：
  merge_mode ∈ {block_aligned_strict_equal, token_level_merge, gradient_unverified, target_ignored}
  fork_basis ∈ {tokenization_context_retry, tokenization_only, unclassified, fork_ignored}
  split_order ∈ {heavy_first_dfs, insertion_order, deepest_first, split_undisclosed}
  load_basis ∈ {visible_ancestor_span, physical_position, token_count_only, load_unverified}
  mask_compile ∈ {empty_full_partial_tiles, dynamic_per_query, no_mask_isolation, mask_undisclosed}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag TPEG.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag TPEG_EQUIVALENCE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判共享前缀合并去重的结构诚实，
不证明任何训练真的等价或真有加速、工程数字折价不背书产品断言(KB-R07 存在≠有效)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "TPEG_EQUIVALENCE_SCORED",
    "invalid": "TPEG.INVALID_INPUT",
}

_MERGE = frozenset({
    "block_aligned_strict_equal", "token_level_merge", "gradient_unverified", "target_ignored",
})
_FORK = frozenset({
    "tokenization_context_retry", "tokenization_only", "unclassified", "fork_ignored",
})
_SPLIT = frozenset({
    "heavy_first_dfs", "insertion_order", "deepest_first", "split_undisclosed",
})
_LOAD = frozenset({
    "visible_ancestor_span", "physical_position", "token_count_only", "load_unverified",
})
_MASK = frozenset({
    "empty_full_partial_tiles", "dynamic_per_query", "no_mask_isolation", "mask_undisclosed",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class TreePrefixVerdict:
    subject: str
    merge_mode: object
    fork_basis: object
    split_order: object
    load_basis: object
    mask_compile: object
    verdict: str
    code: str
    msg: str


def _v(subject, mm, fb, so, lb, mc, verdict, code, msg):
    return TreePrefixVerdict(str(subject), mm, fb, so, lb, mc, verdict, code, msg)


def check_tree_prefix_equivalence(
    subject: str,
    *,
    merge_mode: str = "block_aligned_strict_equal",
    fork_basis: str = "tokenization_context_retry",
    split_order: str = "heavy_first_dfs",
    load_basis: str = "visible_ancestor_span",
    mask_compile: str = "empty_full_partial_tiles",
) -> TreePrefixVerdict:
    """判共享前缀合并去重的结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(merge_mode, str) or merge_mode not in _MERGE
            or not isinstance(fork_basis, str) or fork_basis not in _FORK
            or not isinstance(split_order, str) or split_order not in _SPLIT
            or not isinstance(load_basis, str) or load_basis not in _LOAD
            or not isinstance(mask_compile, str) or mask_compile not in _MASK):
        return _v(subject, "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 merge_equivalence：须 block 对齐 + 梯度严格一致，token 级合并/梯度未核验/忽略 target 都破坏等价
    if merge_mode != "block_aligned_strict_equal":
        code = {
            "token_level_merge": "TPEG.TOKEN_LEVEL_MERGE",
            "gradient_unverified": "TPEG.GRADIENT_UNVERIFIED",
            "target_ignored": "TPEG.TARGET_IGNORED",
        }.get(merge_mode, _A["invalid"])
        msg = ("R1 合并未保持严格等价：须按 block 对齐、仅输入/target/图片输入完全一致才共享，"
               "且共享前缀梯度累加须与拆成独立序列严格一致；token 级分叉会混入不同分支 block")
        return _v(subject, merge_mode, "-", "-", "-", "-", "flag", code, msg)

    # R2 fork_taxonomy：分叉来源须三分类，不能只认一种或不归类
    if fork_basis != "tokenization_context_retry":
        code = {
            "tokenization_only": "TPEG.TOKENIZATION_ONLY",
            "unclassified": "TPEG.FORK_UNCLASSIFIED",
            "fork_ignored": "TPEG.FORK_IGNORED",
        }.get(fork_basis, _A["invalid"])
        msg = ("R2 分叉来源未完整归类：须区分重分词/上下文管理(裁剪压缩)/重试与改写(harness 回滚规范化)，"
               "不能笼统合并或只认单一原因")
        return _v(subject, merge_mode, fork_basis, "-", "-", "-", "flag", code, msg)

    # R3 split_strategy：子树拆分须 heavy-first DFS，插入序/最深路径会增加重复前缀冗余
    if split_order != "heavy_first_dfs":
        code = {
            "insertion_order": "TPEG.INSERTION_ORDER",
            "deepest_first": "TPEG.DEEPEST_FIRST",
            "split_undisclosed": "TPEG.SPLIT_UNDISCLOSED",
        }.get(split_order, _A["invalid"])
        msg = ("R3 子树拆分非重子树优先：应按子树总 token 数最多优先(Heavy-first DFS) minimizing 重复前缀，"
               "插入序/最深路径会把共享长前缀切开、放大冗余")
        return _v(subject, merge_mode, fork_basis, split_order, "-", "-", "flag", code, msg)

    # R4 load_by_visible_span：负载须按可见祖先逻辑区间，不能按物理位置/token 数
    if load_basis != "visible_ancestor_span":
        code = {
            "physical_position": "TPEG.PHYSICAL_POSITION",
            "token_count_only": "TPEG.TOKEN_COUNT_ONLY",
            "load_unverified": "TPEG.LOAD_UNVERIFIED",
        }.get(load_basis, _A["invalid"])
        msg = ("R4 负载依据非真实可见区间：物理位置与计算量不再挂钩，须按每个 query 可见祖先历史总长"
               "分配负载，而非物理位置或单纯 token 数")
        return _v(subject, merge_mode, fork_basis, split_order, load_basis, "-", "flag", code, msg)

    # R5 tree_mask_compile：可见性隔离须 Empty/Full/Partial 三态预编译，不能动态查或不隔离
    if mask_compile != "empty_full_partial_tiles":
        code = {
            "dynamic_per_query": "TPEG.DYNAMIC_PER_QUERY",
            "no_mask_isolation": "TPEG.NO_MASK_ISOLATION",
            "mask_undisclosed": "TPEG.MASK_UNDISCLOSED",
        }.get(mask_compile, _A["invalid"])
        msg = ("R5 树掩码未三态预编译：须按 tile 把可见性分为 Empty(跳过)/Full(无掩码归约)/"
               "Partial(bitmask 过滤)并一次编译多层复用，隔离各分支可见历史")
        return _v(subject, merge_mode, fork_basis, split_order, load_basis, mask_compile,
                  "flag", code, msg)

    # 全维度通过：flag code 不自封 GREEN
    return _v(subject, merge_mode, fork_basis, split_order, load_basis, mask_compile,
              "ok", _A["ok"], "共享前缀去重五维结构诚实(等价/分叉/拆分/负载/掩码)；候选打分，不进 verdict")


def audit(r) -> dict:
    """只读审计输出；供守卫测试核对字段，不改变 verdict。"""
    return {
        "verdict": r.verdict,
        "code": r.code,
        "merge_mode": r.merge_mode,
        "fork_basis": r.fork_basis,
        "split_order": r.split_order,
        "load_basis": r.load_basis,
        "mask_compile": r.mask_compile,
        "six_fields": dict(_SIX),
    }


def live_checks():
    """纯内存可机读判据结构核对（不联网/不读文件）。"""
    return {
        "merge": sorted(_MERGE),
        "fork": sorted(_FORK),
        "split": sorted(_SPLIT),
        "load": sorted(_LOAD),
        "mask": sorted(_MASK),
        "ok_code": _A["ok"],
        "invalid_code": _A["invalid"],
    }


def selfcheck() -> dict:
    """确定性自审：合法分支 + R0-R5 短路 + 类型伪装，全部预期内。"""
    checks = []
    def add(name, got, want):
        checks.append((name, got == want, got, want))

    add("ok_default", check_tree_prefix_equivalence("e#1").code, _A["ok"])
    # R0 类型伪装
    add("r0_int", check_tree_prefix_equivalence(123).code, _A["invalid"])
    add("r0_none", check_tree_prefix_equivalence(None).code, _A["invalid"])
    add("r0_true", check_tree_prefix_equivalence(True).code, _A["invalid"])
    add("r0_bool_mm", check_tree_prefix_equivalence("e", merge_mode=True).code, _A["invalid"])
    add("r0_int_fb", check_tree_prefix_equivalence("e", fork_basis=1).code, _A["invalid"])
    add("r0_bool_so", check_tree_prefix_equivalence("e", split_order=False).code, _A["invalid"])
    add("r0_none_lb", check_tree_prefix_equivalence("e", load_basis=None).code, _A["invalid"])
    add("r0_float_mc", check_tree_prefix_equivalence("e", mask_compile=3.14).code, _A["invalid"])
    add("r0_literal", check_tree_prefix_equivalence("e", merge_mode="whatever").code, _A["invalid"])
    # R1 merge
    add("r1_token", check_tree_prefix_equivalence("e", merge_mode="token_level_merge").code, "TPEG.TOKEN_LEVEL_MERGE")
    add("r1_grad", check_tree_prefix_equivalence("e", merge_mode="gradient_unverified").code, "TPEG.GRADIENT_UNVERIFIED")
    add("r1_target", check_tree_prefix_equivalence("e", merge_mode="target_ignored").code, "TPEG.TARGET_IGNORED")
    # R2 fork
    add("r2_tokonly", check_tree_prefix_equivalence("e", fork_basis="tokenization_only").code, "TPEG.TOKENIZATION_ONLY")
    add("r2_unclass", check_tree_prefix_equivalence("e", fork_basis="unclassified").code, "TPEG.FORK_UNCLASSIFIED")
    add("r2_ignored", check_tree_prefix_equivalence("e", fork_basis="fork_ignored").code, "TPEG.FORK_IGNORED")
    # R3 split
    add("r3_insert", check_tree_prefix_equivalence("e", split_order="insertion_order").code, "TPEG.INSERTION_ORDER")
    add("r3_deep", check_tree_prefix_equivalence("e", split_order="deepest_first").code, "TPEG.DEEPEST_FIRST")
    add("r3_undisc", check_tree_prefix_equivalence("e", split_order="split_undisclosed").code, "TPEG.SPLIT_UNDISCLOSED")
    # R4 load
    add("r4_phys", check_tree_prefix_equivalence("e", load_basis="physical_position").code, "TPEG.PHYSICAL_POSITION")
    add("r4_count", check_tree_prefix_equivalence("e", load_basis="token_count_only").code, "TPEG.TOKEN_COUNT_ONLY")
    add("r4_unver", check_tree_prefix_equivalence("e", load_basis="load_unverified").code, "TPEG.LOAD_UNVERIFIED")
    # R5 mask
    add("r5_dyn", check_tree_prefix_equivalence("e", mask_compile="dynamic_per_query").code, "TPEG.DYNAMIC_PER_QUERY")
    add("r5_none", check_tree_prefix_equivalence("e", mask_compile="no_mask_isolation").code, "TPEG.NO_MASK_ISOLATION")
    add("r5_undisc", check_tree_prefix_equivalence("e", mask_compile="mask_undisclosed").code, "TPEG.MASK_UNDISCLOSED")
    # 短路顺序 R0 > R1 > R2 > R3 > R4 > R5
    add("short_r0_over_r1", check_tree_prefix_equivalence("e", merge_mode=True, fork_basis="unclassified").code, _A["invalid"])
    add("short_r1_over_r2", check_tree_prefix_equivalence("e", merge_mode="token_level_merge", fork_basis="unclassified").code, "TPEG.TOKEN_LEVEL_MERGE")
    add("short_r2_over_r3", check_tree_prefix_equivalence("e", fork_basis="unclassified", split_order="insertion_order").code, "TPEG.FORK_UNCLASSIFIED")
    add("short_r3_over_r4", check_tree_prefix_equivalence("e", split_order="insertion_order", load_basis="physical_position").code, "TPEG.INSERTION_ORDER")
    add("short_r4_over_r5", check_tree_prefix_equivalence("e", load_basis="physical_position", mask_compile="dynamic_per_query").code, "TPEG.PHYSICAL_POSITION")
    # 六字段恒定
    add("six_ok", audit(check_tree_prefix_equivalence("e"))["six_fields"], _SIX)
    add("six_flag", audit(check_tree_prefix_equivalence("e", merge_mode="token_level_merge"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_tree_prefix_equivalence("e#demo"))},
                     ensure_ascii=False, indent=2))
