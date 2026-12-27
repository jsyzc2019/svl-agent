#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S831 LoopForge 深挖（第二层：路由/断言/分诊/安全/轨迹）：逐字锚点锁定与回验。

每条锚点必须在其来源文件的一手原始文本中**恰好出现 1 次**；全命中才写 anchors.json。
锚点文本一律以 ASCII 转义写入本文件，避免写盘过程中的字符归一化导致逐字失配。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
SRC = A / "sources"

ANCHORS = [
    ("A01", "internal_engine_workflow_routing.go", "routingRoleFingerprint includes the role's executable definition, not just", "\u8def\u7531\u89d2\u8272\u6307\u7eb9"),
    ("A02", "internal_engine_workflow_routing.go", "Version and update time alone are not evidence of a content change.", "\u7248\u672c/\u65f6\u95f4\u4e0d\u662f\u5185\u5bb9\u53d8\u5316\u8bc1\u636e"),
    ("A03", "internal_engine_workflow_routing.go", "return fmt.Errorf(\"\u8282\u70b9\u300c%s\u300d\u6ca1\u6709\u4fdd\u5b58\u539f\u8def\u7531\u89d2\u8272\u7684\u914d\u7f6e\uff0c\u65e0\u6cd5\u5b89\u5168\u91cd\u8dd1\uff1b\u8bf7\u65b0\u5efa Run\", nodeID)", "\u65e0\u6307\u7eb9\u2192\u62d2\u7edd\u91cd\u8dd1"),
    ("A04", "internal_engine_workflow_routing.go", "return domain.AgentDefinition{}, fmt.Errorf(\"\u8282\u70b9\u300c%s\u300d\u7684\u8def\u7531\u89d2\u8272\u914d\u7f6e\u5df2\u53d8\u66f4\u6216\u4e0d\u53ef\u7528\uff1b\u8bf7\u6062\u590d\u539f\u89d2\u8272\u914d\u7f6e\uff0c\u6216\u65b0\u5efa Run\", node.ID)", "\u6307\u7eb9\u6f02\u79fb\u2192\u62d2\u7edd\u590d\u7528"),
    ("A05", "internal_engine_workflow_routing.go", "return nil, fmt.Errorf(\"\u8282\u70b9 %s \u8def\u7531\u503c\u65e0\u6548\uff1a\u53ef\u9009\u503c %v\uff0c\u5b9e\u9645\u63d0\u4ea4 %v\", node.ID, labels, route)", "\u8def\u7531\u503c\u5fc5\u987b\u5728\u58f0\u660e\u96c6\u5408\u5185"),
    ("A06", "internal_engine_workflow_routing.go", "return nil, fmt.Errorf(\"\u8282\u70b9 %s \u6ca1\u6709\u5339\u914d\u7684\u6761\u4ef6\u4e14\u6ca1\u6709\u9ed8\u8ba4\u5206\u652f\uff1b\u53ef\u9009\u8def\u7531 %v\uff0c\u5b9e\u9645\u63d0\u4ea4 %v\", node.ID, labels, route)", "\u65e0\u5339\u914d\u4e14\u65e0\u9ed8\u8ba4\u2192\u5931\u8d25"),
    ("A07", "internal_engine_workflow_routing.go", "default edge %s must be unconditional", "\u9ed8\u8ba4\u8fb9\u5fc5\u987b\u65e0\u6761\u4ef6"),
    ("A08", "internal_engine_workflow_routing.go", "has duplicate routing edge id", "\u8def\u7531\u8fb9 ID \u552f\u4e00"),
    ("A09", "internal_engine_workflow_routing.go", "empty or duplicate route label", "\u6807\u7b7e\u975e\u7a7a\u4e14\u4e0d\u91cd\u590d"),
    ("A10", "internal_engine_workflow_routing.go", "references undeclared artifact %q (node %s declares: %s)", "\u5f15\u7528\u5fc5\u987b\u5148\u58f0\u660e"),
    ("A11", "internal_engine_workflow_routing.go", "comparison must be a JSON scalar", "\u6bd4\u8f83\u503c\u5fc5\u987b\u6807\u91cf"),
    ("A12", "internal_engine_workflow_routing.go", "has invalid JSON pointer", "JSON Pointer \u683c\u5f0f"),
    ("A13", "internal_engine_workflow_routing.go", "has invalid defaultTarget", "\u9ed8\u8ba4\u76ee\u6807\u5fc5\u987b\u81ea\u6d3d"),
    ("A14", "internal_engine_workflow_routing.go", "artifact condition is ambiguous for repository-scoped outputs", "\u8de8\u4f5c\u7528\u57df\u6b67\u4e49\u62d2\u7edd"),
    ("A15", "internal_engine_workflow_routing.go", "none_failed_min_one_success\" && selected > 0", "join \u89c4\u5219"),
    ("A16", "internal_evolution_assertions.go", "func EvaluateRunAssertionsForSource(", "\u65ad\u8a00\u6c42\u503c\u5165\u53e3"),
    ("A17", "internal_evolution_assertions.go", "Golden sample expectations apply only to the pinned sample", "golden \u6837\u672c\u4f5c\u7528\u57df"),
    ("A18", "internal_evolution_assertions.go", "func BacktestAssertion(", "\u65ad\u8a00\u56de\u6d4b"),
    ("A19", "internal_evolution_assertions.go", "func DiagnoseUnsatisfiableAssertions(", "\u4e0d\u53ef\u6ee1\u8db3\u8bca\u65ad"),
    ("A20", "internal_evolution_assertions.go", "return fmt.Sprintf(\"\u7ed3\u679c\u9a8c\u6536\u89c4\u5219\u300c%s\u300d\u5728\u6700\u8fd1 %d \u6b21\u5386\u53f2\u6210\u529f\u8fd0\u884c\u4e0a\u5747\u672a\u901a\u8fc7\uff080/%d\uff09\uff0c\u5df2\u6682\u505c\u540e\u53f0\u81ea\u52a8\u4f18\u5316\uff0c\u8bf7\u5148\u8c03\u6574\u7ed3\u679c\u9a8c\u6536\u89c4\u5219\", label, bt.TestedRuns, bt.TestedRuns)", "0/N \u2192 \u6682\u505c\u540e\u53f0\u4f18\u5316"),
    ("A21", "internal_evolution_assertions.go", "SuggestAssertionsFromRuns extracts conservative, high-confidence assertions", "\u4fdd\u5b88\u5efa\u8bae\uff08\u4ea4\u96c6\uff09"),
    ("A22", "internal_evolution_assertions.go", "func SuggestAssertionsFromRuns(", "\u4ece\u771f\u5b9e\u8fd0\u884c\u53cd\u63a8\u65ad\u8a00"),
    ("A23", "internal_evolution_assertions.go", "case domain.EvoAssertArtifactExists,", "\u516d\u7c7b\u65ad\u8a00"),
    ("A24", "internal_evolution_triage.go", "func TriageBaseline(", "\u95ee\u9898\u7387\u57fa\u7ebf"),
    ("A25", "internal_evolution_triage.go", "runsToDecide: how many more runs at the posterior-mean rate until", "\u8fd8\u5dee\u591a\u5c11\u6837\u672c\u53ef\u5224\u5b9a"),
    ("A26", "internal_evolution_triage.go", "func runsToDecide(", "\u6837\u672c\u91cf\u6c42\u89e3"),
    ("A27", "internal_evolution_triage.go", "t.RunsToDecide = runsToDecide(a, b, p0)", "\u6837\u672c\u91cf\u8fdb\u5165\u5224\u5b9a\u8f93\u51fa"),
    ("A28", "internal_evolution_triage.go", "t.Score = round4(t.ProbWorse * t.WeeklyExcess)", "\u5206\u8bca\u5206=\u6982\u7387\u00d7\u5f71\u54cd\u9762"),
    ("A29", "internal_evolution_triage.go", "func betaQuantile(", "Beta \u5206\u4f4d\u6570"),
    ("A30", "internal_evolution_semantic_judge.go", "BuildSemanticJudgePrompt constructs a low-variance binary-checklist pairwise", "\u4e8c\u5143\u6e05\u5355\u4f4e\u65b9\u5dee\u8bc4\u5ba1"),
    ("A31", "internal_evolution_semantic_judge.go", "cmp.Consistent = false", "\u4e0d\u4e00\u81f4\u5373\u5f03\u6743"),
    ("A32", "internal_evolution_semantic_judge.go", "func CombineSemanticJudgeRounds(", "\u53cc\u8f6e\u5408\u5e76"),
    ("A33", "internal_knowledge_crypto.go", "func connectorSecretAAD(", "AAD \u7ed1\u5b9a\u5f52\u5c5e"),
    ("A34", "internal_knowledge_crypto.go", "func RedactSecrets(", "\u8f93\u51fa\u8131\u654f"),
    ("A35", "internal_knowledge_evidence.go", "const maxKnowledgeReadTargets = 5", "\u8bc1\u636e\u8bfb\u53d6\u4e0a\u9650"),
    ("A36", "internal_knowledge_evidence.go", "func ExtractEvidences(", "\u8bc1\u636e\u62bd\u53d6"),
    ("A37", "internal_evolution_trace_evidence.go", "func BuildToolTraceSummary(", "\u5de5\u5177\u8f68\u8ff9\u6458\u8981"),
    ("A38", "internal_evolution_trace_evidence.go", "func normalizeToolSignature(", "\u8c03\u7528\u7b7e\u540d\u5f52\u4e00\u5316"),
    ("A39", "internal_engine_assets.go", "func knowledgeSkippedWarning(", "\u80fd\u529b\u7f3a\u5931\u663e\u5f0f\u8b66\u544a"),
    ("A40", "internal_engine_run_preflight.go", "func (e *Engine) PreflightSOPDefinition(", "\u8fd0\u884c\u524d\u68c0\u67e5"),
    ("A41", "internal_evolution_scorer.go", "func ScoreRunProcess(", "\u8fc7\u7a0b\u5206\u76f8\u5bf9\u57fa\u7ebf"),
    ("A42", "internal_evolution_scorer.go", "func ComputeSOPScoreBaseline(", "\u8bc4\u5206\u57fa\u7ebf"),
    ("A43", "docs_validation.md", "Do not describe the original full run as having zero failures.", "\u9a8c\u6536\u8bb0\u5f55\u53cd\u5938\u5927"),
    ("A44", "docs_validation.md", "**Not fully live-tested:**", "\u672a\u5b8c\u5168\u5b9e\u6d4b\u6e05\u5355"),
    ("A45", "scripts_probe-cli-auth-control.py", "Uses fake tokens, private temporary homes, a local TLS issuer/model stub, and", "\u5047\u51ed\u636e\u9694\u79bb\u5b9e\u9a8c"),
    ("A46", "scripts_probe-cli-auth-control.py", "sandbox-exec to deny real credential access and non-loopback networking.", "\u62d2\u7edd\u771f\u5b9e\u51ed\u636e\u4e0e\u975e\u73af\u56de\u7f51\u7edc"),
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
        out.append({"id": aid, "file": f"audit_loopforge_deep_20261227/sources/{fname}",
                    "text": text, "section": section, "occurrences": n})
    if bad:
        print(json.dumps({"bad": bad}, ensure_ascii=False, indent=1))
        return 1
    doc = {
        "schema": "verbatim_anchor_ledger_v1",
        "count": len(out),
        "all_passed": True,
        "source": "audit_loopforge_deep_20261227/sources/",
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
