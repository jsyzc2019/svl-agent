#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S830 LoopForge RSI 工作台借鉴：逐字锚点锁定与回验。

每条锚点必须在其来源文件的一手原始字节/文本中**恰好出现 1 次**；
全命中才写 anchors.json；任何 MISS 一律非零退出（判据自咬：改锚点不改判据）。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
SRC = A / "sources"

ANCHORS = [
    ("A01", "docs__rsi-workbench.md", "RSI（Recursive Self-Improvement，自进化）工作台以 **SOP（工作流）** 为核心维度，自动追踪每一次业务运行的成本、效率与质量指标", "RSI 三阶段闭环"),
    ("A02", "docs__rsi-workbench.md", "按用户设定的 **优化优先级（P1 > P2 > …）** 和 **汇总周期** 自动沉淀角色 Prompt / 规则的改进稿，经隔离历史回放与小流量灰度验证后安全发布，并支持随时一键回滚到任意历史版本。", "RSI 三阶段闭环"),
    ("A03", "docs__rsi-workbench.md", "连续 3 次优化未产生有效收益（失败、回放/灰度未达标或被打回）后自动进入 **`休眠中 (sleeping)`** 状态，休眠间隔按 **1 天 → 3 天 → 7 天 → 最长 14 天** 逐步拉长", "无收益休眠退避"),
    ("A04", "docs__rsi-workbench.md", "仅允许修改当前项目的**私有角色 Prompt 与私有规则正文**", "回放隔离"),
    ("A05", "docs__rsi-workbench.md", "回放自动剥离 Git 凭据、部署凭据、项目 MCP、平台 MCP、知识库与业务通知", "回放隔离"),
    ("A06", "docs__rsi-workbench.md", "仅在云端非特权 Docker 沙箱中允许回放，且门禁命令强制 `--network none` 断网执行", "回放隔离"),
    ("A07", "docs__rsi-workbench.md", "拒绝空正文、无改动正文、超长正文、正文缩水超过 2/3、或丢失 `{{input}}` 等关键占位符的候选稿。", "静态检查护栏"),
    ("A08", "docs__rsi-workbench.md", "若某次提案失败（`failed`），不会清零当前批次已积累的运行次数；系统在 10 分钟冷却后自动重试", "失败防抖"),
    ("A09", "docs__rsi-workbench.md", "支持按项目配置每日与每月 RSI Token 预算", "预算预检"),
    ("A10", "docs__rsi-workbench.md", "点击 `回滚到此版` 并确认后，后端将 `vN` 正文写回线上资产，并**追加**一条 `source = rollback` 的新版本记录（不覆盖、不删除任何历史版本）", "不可变版本与追加回滚"),
    ("A11", "docs__rsi-workbench.md", "若该批次存在自动评测结果（`RunEval`），直接取评测均分", "评分口径"),
    ("A12", "docs__rsi-workbench.md", "灰度中**：展示分流比例（默认 50%）", "灰度分流"),
    ("A13", "internal__evolution__sop_metrics.go", "var SOPSleepBackoffDays = []int{1, 3, 7, 14}", "休眠退避源码"),
    ("A14", "internal__evolution__sop_metrics.go", "SOPNoGainSleepThreshold = 3", "休眠退避源码"),
    ("A15", "internal__evolution__sop_metrics.go", "policy.SleepStage++", "休眠退避源码"),
    ("A16", "internal__evolution__sop_metrics.go", "var sopPreferenceOrder = []string{", "偏好顺序源码"),
    ("A17", "internal__evolution__sop_metrics.go", "score = 40.0 + stepPts + toolRelPts + effPts", "启发式评分源码（一次成功）"),
    ("A18", "internal__evolution__sop_metrics.go", "score = 28.0 + stepPts + toolRelPts + 0.6*effPts", "启发式评分源码（返工成功）"),
    ("A19", "internal__evolution__sop_metrics.go", "score = 8.0 + 0.4*(stepPts+toolRelPts)", "启发式评分源码（失败）"),
    ("A20", "internal__evolution__sop_metrics.go", "return maxPts / (1.0 + math.Pow(value/halfPoint, 1.2))", "效率平滑衰减"),
    ("A21", "internal__evolution__improver.go", "const maxCandidateBytes = 60000", "静态检查源码"),
    ("A22", "internal__evolution__improver.go", r"var placeholderPattern = regexp.MustCompile(`\{\{[a-zA-Z_]+\}\}`)", "静态检查源码"),
    ("A23", "internal__evolution__improver.go", "if candidate == base {", "静态检查源码"),
    ("A24", "internal__evolution__improver.go", "if len([]rune(base)) >= 200 && len([]rune(candidate))*3 < len([]rune(base)) {", "静态检查源码"),
    ("A25", "internal__evolution__improver.go", "if len(candidate) > maxCandidateBytes {", "静态检查源码"),
    ("A26", "internal__evolution__improver.go", "const MaxRefineRounds = 1", "反思重试上限"),
    ("A27", "internal__evolution__trial.go", "DefaultCanaryPercent = 50", "灰度常量"),
    ("A28", "internal__evolution__trial.go", "CanaryEarlyStopRuns = 3", "灰度常量"),
    ("A29", "internal__evolution__trial.go", "CanaryEarlyStopProb = 0.95", "灰度常量"),
    ("A30", "internal__evolution__trial.go", "CanaryFailProb = 0.8", "灰度常量"),
    ("A31", "internal__evolution__trial.go", "CanaryGoalTokenMinDropPct    = 5.0", "灰度 P1 阈值"),
    ("A32", "internal__evolution__trial.go", "CanaryGoalToolMinAbsDrop     = 0.8", "灰度 P1 阈值"),
    ("A33", "internal__evolution__trial.go", "h := fnv.New32a()", "确定性分流"),
    ("A34", "internal__evolution__trial.go", "return int(h.Sum32() % 100)", "确定性分流"),
    ("A35", "internal__evolution__trial.go", "alphaA, betaA := float64(1+a.Clean), float64(1+a.Runs-a.Clean)", "Beta 后验比较"),
    ("A36", "internal__evolution__replay.go", "ReplayGoalTokenMinDropPct    = 8.0", "回放 P1 阈值"),
    ("A37", "internal__evolution__replay.go", "ReplayGoalToolMinDropPct     = 10.0", "回放 P1 阈值"),
    ("A38", "internal__evolution__replay.go", "ReplayGoalToolMinAbsDrop     = 1.0", "回放 P1 阈值"),
    ("A39", "internal__evolution__replay.go", "ReplayGoalDurationMinDropPct = 8.0", "回放 P1 阈值"),
    ("A40", "internal__evolution__replay.go", "case s.Fixed >= 1 && s.Regressed <= 1 && s.Fixed > s.Regressed:", "回放双闸门"),
    ("A41", "internal__engine__evolution_replay.go", "if len(node.CredentialEnv) > 0 {", "回放准入"),
    ("A42", "internal__engine__evolution_replay.go", "if len(agent.Hooks) > 0 {", "回放准入"),
    ("A43", "internal__engine__evolution_replay.go", "strings.EqualFold(gate.Mode, domain.VerificationModeMR)", "回放准入"),
    ("A44", "internal__engine__evolution_replay.go", "isRemoteRunner := len(execCtx) > 0 && strings.EqualFold(strings.TrimSpace(execCtx[0].ExecutionMode), domain.ExecutionModeRunner)", "回放准入"),
    ("A45", "internal__engine__evolution_replay.go", "mode := strings.ToLower(strings.TrimSpace(gate.Mode))", "命令门禁识别"),
]


def main() -> int:
    out = []
    bad = []
    for aid, fname, text, section in ANCHORS:
        p = SRC / fname
        body = p.read_text(encoding="utf-8")
        n = body.count(text)
        if n != 1:
            bad.append((aid, fname, n))
        out.append({"id": aid, "file": f"audit_loopforge_rsi_20261227/sources/{fname}",
                    "text": text, "section": section, "occurrences": n})
    seen = set()
    dup = [a["id"] for a in out if a["id"] in seen or seen.add(a["id"])]
    if bad or dup:
        print(json.dumps({"bad": bad, "dup": dup}, ensure_ascii=False, indent=1))
        return 1
    doc = {
        "schema": "verbatim_anchor_ledger_v1",
        "count": len(out),
        "all_passed": True,
        "source": "audit_loopforge_rsi_20261227/sources/",
        "upstream_commit": "e66fbac189bbf11379da13cd62c5954df6e6687c",
        "anchors": out,
    }
    p = A / "anchors.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    (A / "anchors.json.sha256").write_text(f"{sha}  anchors.json\n", encoding="utf-8")
    print(json.dumps({"count": len(out), "anchors_sha8": sha[:8], "all_passed": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
