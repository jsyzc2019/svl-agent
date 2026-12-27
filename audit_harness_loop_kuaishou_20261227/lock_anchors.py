#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S827 锚点锁定：40 条逐字锚点在已保存原文中逐字唯一命中后落 anchors.json。

纪律：锚点文本全部来自 WebFetch 提取原文（audit_harness_loop_kuaishou_20261227/sources/
article_webfetch.txt），逐字子串、必须恰好出现一次（重复即失败，不放宽）；不引用外部数字。
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = Path(__file__).resolve().parent
SRC = D / "sources" / "article_webfetch.txt"
SRC_REL = "audit_harness_loop_kuaishou_20261227/sources/article_webfetch.txt"

ANCHORS = [
    ("A01", "用户通过导购 Agent 完成一次购物，平均需要经历 30 多轮对话", "业务特点"),
    ("A02", "第一是上下文持续膨胀。", "单 Agent + 多 Skill 三问题"),
    ("A03", "第二是能力边界不清晰。", "单 Agent + 多 Skill 三问题"),
    ("A04", "第三是规则变更相互牵连。", "单 Agent + 多 Skill 三问题"),
    ("A05", "我们的做法是把策略高频变动、知识域非常复杂的业务域，拆成独立的业务域 Agent。", "SubAgent 分治"),
    ("A06", "第二是结构化的上下文契约。", "分治约束"),
    ("A07", "第三是 Skill 治理。", "Skill 治理"),
    ("A08", "第一，明确哪些指令不可压缩。", "上下文关键信息保护"),
    ("A09", "第二，独立维护结构化上下文。", "上下文关键信息保护"),
    ("A10", "第三，增加二次遗漏校验。", "上下文关键信息保护"),
    ("A11", "第四，在关键业务节点保存 Checkpoint。", "上下文关键信息保护"),
    ("A12", "把用户明确表达的事实和模型基于历史行为推断出来的结论分开管理", "Memory 事实/推断分离"),
    ("A13", "提取异常节点，做初步归因，把共性信息先消费掉，后面的诊断就不用每次从头读完整条链路", "轨迹前置处理"),
    ("A14", "一层是稳定的基础 Benchmark，作为所有上线的观测水位；另一层是 Golden 回归集", "评测分层"),
    ("A15", "第一，海量线上样本里，怎么找到真正的 Bad Case，而且它确实是由 Harness 能力短板引起的。", "自进化四问"),
    ("A16", "第二，这么多 Bad Case，怎么收敛出共性问题，优先修共性问题，ROI 才最高。", "自进化四问"),
    ("A17", "第三，发现问题之后，AI 能改到什么程度，只改 Prompt 和 Skill，还是直接改代码和整体策略。", "自进化四问"),
    ("A18", "第四，效果评测达标之后，能不能直接上线。", "自进化四问"),
    ("A19", "另一条是模型抽样判定。", "Bad Case 发现双通道"),
    ("A20", "第一，归因不稳定。", "朴素归因三问题"),
    ("A21", "第二，修复倾向太强。模型总喜欢往 System Prompt 里加 System Reminder，好像什么问题都能靠再加一句约束解决。", "朴素归因三问题"),
    ("A22", "第三，诊断过程可解释性差。", "朴素归因三问题"),
    ("A23", "第一步是分类约束。", "归因三步"),
    ("A24", "第二步是 Agent 取证。", "归因三步"),
    ("A25", "第三步是共因归并。", "归因三步"),
    ("A26", "修复也分层，可能是 Prompt 约束，可能是 Skill 流程，可能是 Tool 校验，也可能是 Harness 机制。", "分层修复"),
    ("A27", "我们的原则是受控修改，修改环境隔离，修改权限按影响范围划分。", "受控修改"),
    ("A28", "第二层是分层修改。", "受控修改"),
    ("A29", "方案由 AI 出，人工审查，确认后修改，这个边界现在不能省。", "人工审查边界"),
    ("A30", "修改完怎么验证？我们看三件事。", "验证三件事"),
    ("A31", "第一，这一类 Bad Case 是否真的改善。", "验证三件事"),
    ("A32", "回归必须用独立的 Bad Case 集，不能把当时让模型分析归因的那批 Case 再喂回去，否则它很容易针对这批样本做 Mock，分数好看但问题没解决。", "独立 Bad Case 集"),
    ("A33", "第二，整体能力是否退化。", "验证三件事"),
    ("A34", "第三，线上业务指标是否稳定。", "验证三件事"),
    ("A35", "某个 Skill 确实被修好了，但修得过于完善，导致上下文变大，模型推理的 RT 变长。", "线上指标反例"),
    ("A36", "工程 Bug 类最容易修。", "修复能力分化"),
    ("A37", "Memory 和知识库这类信息问题，目前仍然很难让 AI 直接修复。", "修复能力分化"),
    ("A38", "如何界定 Harness 优化与模型能力提升之间的边界。", "模型/Harness 边界"),
    ("A39", "另一个仍需解决的问题，是针对共性原因生成的修复方案，能够在多大范围内泛化。", "共因泛化"),
    ("A40", "怎么区分这次修的是共因，还是又在堆一个特例？", "共因泛化"),
]


def main() -> int:
    src = SRC.read_text(encoding="utf-8")
    out, bad = [], []
    for aid, text, section in ANCHORS:
        n = src.count(text)
        if n != 1:
            bad.append({"id": aid, "count": n, "text": text})
            continue
        out.append({"id": aid, "file": SRC_REL, "text": text, "section": section})
    if bad:
        print(json.dumps({"all_passed": False, "bad": bad}, ensure_ascii=False, indent=2))
        return 1
    payload = {
        "schema": "verbatim_anchor_ledger_v1",
        "count": len(out),
        "all_passed": True,
        "source": SRC_REL,
        "source_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
        "anchors": out,
    }
    (D / "anchors.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    for f in (SRC, D / "anchors.json"):
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        f.with_name(f.name + ".sha256").write_text(f"{h}  {f.name}\n", encoding="utf-8")
    print(json.dumps({"count": len(out), "anchors_sha8": hashlib.sha256(
        (D / "anchors.json").read_bytes()).hexdigest()[:8],
        "source_sha8": hashlib.sha256(SRC.read_bytes()).hexdigest()[:8]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
