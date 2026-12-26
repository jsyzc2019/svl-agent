#!/usr/bin/env python3
"""逐字节锚点回验（自进化循环深化，一手源全部为本仓现场文件）。

只读，不联网、不改判据。锚点全等才落 anchors.json + 旁车。
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent

# (id, 相对路径, 逐字节子串)
SPECS = [
    ("S01", "AGENTS.md", "python3.11 tools/status.py --quick    # 秒级核心守卫：冻结面字节 + 判定三值 + manifest + 权威态一致性"),
    ("S02", "AGENTS.md", "1. **内核层不联网**：`life_kernel/kernel.py` 判定/决策/日历/摄食函数不联网、不 spawn；SEEK 是需求声明非内核自摄食。"),
    ("S03", "AGENTS.md", "账本 `SESSION_HANDOFF.md` 只 append 到末尾，**不回改历史行**；前 2400 行冻结。"),
    ("S04", "AGENTS.md", "每次任务结束：更新 `LIVE_STATE_SNAPSHOT.json`（round/tests 机器抽取）与 `RELEASE_MANIFEST.json`（`python3.11 tools/release_manifest.py build`），否则 manifest verify 会因运行期写入失配。"),
    ("S05", "OPERATING_AUTHORITY.md", "用户\"其余放开\"仅指**能力层操作授权**，不覆盖以下任何一项"),
    ("S06", "OPERATING_AUTHORITY.md", "1. **改冻结基线**：kernel / 宪法 / 权威态 / 账本前 2400 行。"),
    ("S07", "OPERATING_AUTHORITY.md", "2. **翻 verdict / 自封 L3/L5 / 吞掉终局裁定权**：六字段边界 `verdict_unchanged=True, enters_verdict=False, never_self_declare_L5=True` 恒定。"),
    ("S08", "AGENT_EFFICIENCY_REVAMP_20261210.md", "日常 `--quick` 实测 **0.27 秒**；全量仅发版跑"),
    ("S09", "AGENT_EFFICIENCY_REVAMP_20261210.md", "确认现状耗时 | 手工通读 + 4 文档对拍（分钟级） | `--state` 亚秒"),
    ("S10", "SELF_EVOLUTION_AUDIT_20261207.md", "**总判定：本仓具备真实的\"自治理\"与\"被唤醒后的有限自主\"，不具备无人指令下持续自我改进并留存的闭环。**"),
    ("S11", "SELF_EVOLUTION_AUDIT_20261207.md", "无人值守循环：126 次心跳，全部一步即停，零持久产出"),
    ("S12", "tools/status.py", "HANDOFF_FROZEN_LINES = 2400"),
    ("S13", "tools/status.py", "只读、不联网、不写任何文件、不碰冻结面、不改判定三值。退出码：全绿 0，任一项漂移/失败 1。"),
    ("S14", "conftest.py", "背景：全量 pytest 18 分钟的主因是 run_mechanism_selfcheck() 被 80+ 处重复调用，"),
    ("S15", "conftest.py", "缓存是进程内的，跨 pytest 会话不共享，保证每次会话都真跑一次基线。"),
    ("S16", "life_kernel/kernel.py", "def unresolved_gap_schema_probe(audit_root=None):"),
    ("S17", "life_kernel/kernel.py", "def decision_digest(log_path=None, inbox_log=None, now=None):"),
    ("S18", "life_kernel/kernel.py", "NO_TOPLEVEL_VERDICT只是顶层无判定字段,不代表嵌套里一定没有;"),
    ("S19", "tests/test_evidence_chain.py", "assert a[\"total\"] == 147"),
    ("S20", "tests/test_h01_path_containment_20261204.py", "147, 34, 31, 30)"),
    ("S21", "audit_external/prereg_real_data_baseline_maintenance11_20261225.json", '"anti_loosening": "全部精确相等，不改为区间、恒值或 >=；不改 kernel.py、判据、冻结五件套、历史 prereg/result；E1 冻结集 tests/test_evidence_chain.py 变更另立 E1 rebaseline12，不合并进本批次"'),
    ("S22", "audit_external/prereg_e1_frozen_set_rebaseline12_20261225.json", '"reason": "承 9f525764；RDB-11 精确同步 tests/test_evidence_chain.py 的审计目录计数 146→147（147/34/31/30），仅更新该文件 SHA，不放宽"'),
    ("S23", "audit_external/prereg_e1_frozen_set_rebaseline12_20261225.json", '"invariants": "阈值口径、L0/L1/L2/L3 文件集与 208 用例、分层报告、裁决树、六字段与三值逐字继承 9f525764，零放宽"'),
    ("S24", "audit_external/prereg_e1_frozen_set_rebaseline12_20261225.json", '"no_gate_compilation": true,'),
    ("S25", "audit_external/prereg_e1_frozen_set_rebaseline12_20261225.json", '"never_self_declare_L5": true'),
    ("S26", "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py", "def main("),
    ("S27", "audit_e1_dual_gate_shadow_20261223/verify_e1_shadow.py", "def main("),
    ("S28", "tools/release_manifest.py", "verify 子命令重算逐文件与汇总 digest，任何改动/缺失/越界即非零退出。"),
    ("S29", "build_readme_stats.py", "所有数字来自实测；无法现场取得的一律标注来源，不臆造。"),
    ("S30", "PUSH_POLICY.md", "LIVE_SELFCHECK_GREEN"),
    ("S31", "SESSION_HANDOFF.md", "## §4S800 OpenAI Plugins 生态深度研究"),
]


def main():
    anchors = []
    for aid, rel, quote in SPECS:
        raw = (ROOT / rel).read_text(encoding="utf-8")
        assert quote in raw, f"{aid}: substring not found verbatim in {rel}"
        anchors.append({
            "id": aid, "source": "workspace_first_hand", "locator": rel,
            "quote": quote, "sha256": hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(),
        })
    out = HERE / "anchors.json"
    out.write_text(json.dumps({
        "schema": "verbatim_anchors_v1", "count": len(anchors),
        "all_passed": True, "anchors": anchors,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sid = HERE / "anchors.json.sha256"
    sid.write_text(hashlib.sha256(out.read_bytes()).hexdigest() + "  anchors.json\n", encoding="utf-8")
    print(f"ANCHORS {len(anchors)}/{len(SPECS)} VERBATIM OK  sha8={sid.read_text().split()[0][:8]}")


if __name__ == "__main__":
    main()
