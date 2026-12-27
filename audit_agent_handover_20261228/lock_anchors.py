#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S832 Addy Osmani《How to hand Claude Code bigger work》12 条建议：逐字锚点锁定与回验。

每条锚点必须在其来源文件的一手原始文本中**恰好出现 1 次**；全命中才写 anchors.json。
锚点以英文原文（x_article.txt）为主，中文译文（wechat_article.txt）仅作三处跨语种对照。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
SRC = A / "sources"

ANCHORS = [
    # 1 自验证：教会运行和测试
    ("A01", "x_article.txt", "The fact that tests pass does not mean your application actually starts.", "1 测试通过≠应用能启动"),
    ("A02", "x_article.txt", "Give Claude a way to test that too, but first it needs to learn how your application starts.", "1 要有应用级验证"),
    ("A03", "x_article.txt", "do remember to read Claude's skill before committing it to the repo.", "1 技能提交前须人读"),
    ("A04", "x_article.txt", "you can use /verify to ensure that your changes are not only working in the tests, but in the running app too.", "1 运行态验证"),
    # 2 整个问题
    ("A05", "x_article.txt", "If you tell Claude to \"fix this crash\", you will get one fixed crash.", "2 单次修复的局限"),
    ("A06", "x_article.txt", "What you actually want is to have a crash-free app.", "2 类别级结果"),
    ("A07", "x_article.txt", "Then tell me what access you were missing, so that you could do this every week without me.", "2 缺失访问权限清单"),
    ("A08", "x_article.txt", "raise it by one level", "2 目标升一层"),
    # 3 结果合同
    ("A09", "x_article.txt", "For bigger tasks, describe the desired outcome, any constraints, and how you know you've achieved it, and then let the rest be open.", "3 结果+约束+验收"),
    ("A10", "x_article.txt", "Get an export of 20,000 readings under 100 ms, with the same output as today and every test still passing. How you get there is up to you.", "3 数值目标+输出不变"),
    ("A11", "x_article.txt", "the number does a lot of the heavy lifting here (because Claude can measure it and iterate until it gets there)", "3 可测量目标可迭代"),
    ("A12", "x_article.txt", "Only write down the steps if it's actually important (like for a release).", "3 步骤仅必要时规定"),
    # 4 先问后做
    ("A13", "x_article.txt", "Ask one question at a time, start with the ones where my answer would change the design, and give me your best guess with each.", "4 一次一问+影响设计+初步判断"),
    ("A14", "x_article.txt", "Stop when the rest no longer matters, and sum up what we decided.", "4 停止条件+决定总结"),
    ("A15", "x_article.txt", "ask for a \"blind spot pass\" first", "4 盲点检查"),
    ("A16", "x_article.txt", "If you have to depart from what we agreed, take the safer option, write down what you did and why, and carry on.", "4 偏离记录+更稳妥方案"),
    # 5 对抗复核
    ("A17", "x_article.txt", "send the conclusions to a new, isolated subagent and ask it to try to disprove them.", "5 隔离子代理尝试证伪"),
    ("A18", "x_article.txt", "Then have a second, fresh subagent try to prove each finding wrong by running the code. Show me only the ones that survive, with what you ran.", "5 运行代码反驳+只报幸存+附命令"),
    ("A19", "x_article.txt", "using two subagents is more expensive than one, so keep this for critical code.", "5 仅用于关键代码"),
    ("A20", "x_article.txt", "ask the second subagent to look for unsupported claims.", "5 写作侧找无依据说法"),
    # 6 Stop hook
    ("A21", "x_article.txt", "Add a Stop hook to run tests when Claude is about to finish.", "6 结束前跑测试"),
    ("A22", "x_article.txt", "you need to ensure that your Stop hook doesn't clash with your prompt and always start with working tests.", "6 hook 与提示不冲突+基线绿"),
    ("A23", "x_article.txt", "After eight consecutive blocks, Claude Code overrides the next one and ends the turn", "6 连续 8 次阻断后强制结束"),
    ("A24", "x_article.txt", "Note that the counter is reset every time Claude uses a tool.", "6 工具调用重置计数"),
    ("A25", "x_article.txt", "Remember that tests only cover what you've considered", "6 测试只覆盖想到的情况"),
    # 7 两次纠正→规则
    ("A26", "x_article.txt", "when you're correcting the same issue twice: turn it into a rule.", "7 两次纠正升级规则"),
    ("A27", "x_article.txt", "Add a short rule to CLAUDE.md so this doesn't happen next time, say where the new helper is, and show me the line before you save it.", "7 规则要短+给位置+先看后存"),
    ("A28", "x_article.txt", "What would you have needed to see to get this right the first time?", "7 缺信息→接资源"),
    ("A29", "x_article.txt", "try to keep CLAUDE.md under ~200 lines or so (longer CLAUDE.md's lose effectiveness).", "7 记忆预算约 200 行"),
    ("A30", "x_article.txt", "For full processes, ask for a skill instead.", "7 完整流程归技能"),
    # 8 权限策略
    ("A31", "x_article.txt", "Soft rules are overridable upon request for that specific action. Hard rules (hard_deny) are not overridable.", "8 软规则可请求覆盖/硬规则不可"),
    ("A32", "x_article.txt", "always include \"$defaults\" in your lists so that you don't override the default behavior.", "8 保留 $defaults"),
    ("A33", "x_article.txt", "A cloud session can't, as it runs on another machine", "8 云端读不到本地配置"),
    ("A34", "x_article.txt", "Auto mode usually approves file edits inside your project without checking these rules.", "8 软规则不拦项目内编辑"),
    ("A35", "x_article.txt", "Add a permissions deny rule as well, like Edit(data/tide-archive/**) and commit it in your repo's .claude/settings.json", "8 关键目录需硬 deny"),
    # 9 云端交接
    ("A36", "x_article.txt", "each operates on its own copy of your repo.", "9 并发会话独立副本"),
    ("A37", "x_article.txt", "Just push so that the cloud can pull the current branch from GitHub.", "9 先推分支云端才可拉"),
    ("A38", "x_article.txt", "Before that, ensure that you've committed or stashed your local changes, you're in the same repo, and that Claude has pushed its branch.", "9 迁回前提交/stash+同仓+已推"),
    ("A39", "x_article.txt", "Ensure that your laptop is running and the session is active, since it's running on your laptop.", "9 远程控制机不能睡"),
    # 10 周期维护任务
    ("A40", "x_article.txt", "Go through our recent CI runs and pick the flakiest test that doesn't have an open pull request yet. Fix its root cause. Then open a draft pull request showing that it failed before, and passes 20 times in a row now. If you can't find one, or can't reproduce it, skip the pull request and tell me what you checked.", "10 复现前失败+20 连过+不可复现不建 PR"),
    ("A41", "x_article.txt", "If it comes up with a bad pull request, you can fix that one by hand, but also ask Claude to update its instructions, or you'll be doing it again next week.", "10 坏 PR 要回去改指令"),
    ("A42", "x_article.txt", "All your connectors are included by default, so remove any not needed for the task.", "10 连接器最小权限"),
    # 11 合并前船闸
    ("A43", "x_article.txt", "run git status first, because /ship can commit all uncommitted changes, including that temp file you forgot.", "11 先看 git status 防临时文件"),
    ("A44", "x_article.txt", "Also, /ship only checks file names for secrets, not file contents.", "11 只查文件名不查内容不够"),
    ("A45", "x_article.txt", "Be sure to disable auto-merge first to avoid your PR automatically merging once checks pass.", "11 关闭自动合并"),
    ("A46", "x_article.txt", "If this is important to you, protect the branch.", "11 关键分支保护"),
    ("A47", "x_article.txt", "/ship won't commit in public repos", "11 公开仓库不直接提交"),
    # 12 审查分诊
    ("A48", "x_article.txt", "Before I read the code: which of these changes would be hardest to undo if it's wrong? For each change, show me what you ran to check it. Then list what you didn't check, and any decision you made that I should know about.", "12 最难撤回+实跑检查+未查项+决定"),
    ("A49", "x_article.txt", "but note that this is still Claude's own account so it would be best to repeat one of its checks yourself.", "12 自述需独立复跑一项"),
    ("A50", "x_article.txt", "focus on changes that are difficult or expensive to rollback (such as authentication, billing, deleting data, migrations).", "12 优先审难回滚改动"),
    ("A51", "x_article.txt", "Rather than reading every line of code that Claude has written", "12 不逐行读全部"),
    # 中文译文跨语种对照
    ("A52", "wechat_article.txt", "\u6d4b\u8bd5\u901a\u8fc7\uff0c\u4e0d\u4ee3\u8868\u5e94\u7528\u771f\u7684\u80fd\u542f\u52a8\u3002", "1 中文对照：测试通过≠能启动"),
    ("A53", "wechat_article.txt", "\u540c\u4e00\u4e2a\u95ee\u9898\u7ea0\u6b63\u4e86\u4e24\u6b21\uff0c\u5c31\u628a\u5b83\u53d8\u6210\u4e00\u6761\u89c4\u5219\u3002", "7 中文对照：两次纠正成规则"),
    ("A54", "wechat_article.txt", "\u5728\u6211\u8bfb\u4ee3\u7801\u4e4b\u524d\uff0c\u5148\u544a\u8bc9\u6211\uff1a\u8fd9\u4e9b\u4fee\u6539\u91cc\uff0c\u54ea\u4e00\u9879\u5982\u679c\u505a\u9519\u4e86\u6700\u96be\u64a4\u56de\uff1f", "12 中文对照：先问最难撤回"),
]


def main() -> int:
    out, bad = [], []
    for aid, fname, text, section in ANCHORS:
        p = SRC / fname
        if not p.exists():
            bad.append((aid, fname, "MISSING_FILE"))
            continue
        body = p.read_text(encoding="utf-8")
        n = body.count(text)
        if n != 1:
            bad.append((aid, fname, n))
        out.append({"id": aid, "file": f"audit_agent_handover_20261228/sources/{fname}",
                    "text": text, "section": section, "occurrences": n})
    if bad:
        print("ANCHOR_LOCK_FAILED", bad, file=sys.stderr)
        return 1
    doc = {
        "schema": "verbatim_anchor_ledger_v1",
        "count": len(out),
        "all_passed": True,
        "source": "audit_agent_handover_20261228/sources/",
        "upstream": "Addy Osmani, How to hand Claude Code bigger work (2026-12-26); "
                    "x.com/addyosmani/status/2136723307953262903; WeChat translation",
        "anchors": out,
    }
    ap = A / "anchors.json"
    ap.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    side = ap.with_name(ap.name + ".sha256")
    side.write_text(hashlib.sha256(ap.read_bytes()).hexdigest() + "  anchors.json\n", encoding="utf-8")
    print(json.dumps({"anchors": len(out), "sha8": hashlib.sha256(ap.read_bytes()).hexdigest()[:8],
                      "all_passed": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
