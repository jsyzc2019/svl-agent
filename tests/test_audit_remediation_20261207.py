"""自学习/自进化/自组织审计整改守卫（2026-12-07）。

一手依据：SELF_EVOLUTION_AUDIT_20261207.md（端到端真跑审计，F1–F9）
+ prereg prereg_audit_remediation_20261207.json（SHA d50d68dd 先锁后改）。

整改分两轮：
- 第一轮（prereg d50d68dd）：落地 F7；F1/F4/F5 撞地基锚红线回退。
- 第二轮（prereg 52a9dba0，用户 2026-12-07 授权再基线）：启用 F1/F4/F5，
  落地 F3（heartbeat_log 移出冻结集，7→6）+ F2（CI 提交心跳）+ F8（A2 表述统一），
  并按再基线流程迭代同步地基锚到不动点。F9 单独立项本轮不动。

F1：circadian_live 在 record=False 且未传 log_path 时派生临时隔离目录，
    使下游 execute_agenda→evolve/pareto_walk/autonomous_agenda 全落隔离路径，
    真实 21 本台账零改动。
F4：_direction_content_verdict 保留 verified，新增 verified_scope 披露
    其仅表示方向标签字面不相似（DIVERSE），非语义层验证。
F5：execute_agenda SEEK 分支加 honesty 字段披露方向为固定常量。
F7：evolution/insight/pdca/experiment 四条模拟线 main() 补 EVIDENCE_SCOPE 标注。
F3：baselines.json 删 heartbeat_log 键（7→6），A3 修正案记录设计取舍。
F6 提案台账已有 source_kind=knowledge_base，部分满足，不重复造轮子。

F1：circadian_live 在 record=False 且未传 log_path 时派生临时隔离目录，
    使下游 execute_agenda→evolve/pareto_walk/autonomous_agenda 全落隔离路径，
    真实 21 本台账零改动（审计现场曾因裸调使 heartbeat/agenda 各 +1 行）。
F4：_direction_content_verdict 保留 verified，新增 verified_scope 披露
    其仅表示方向标签字面不相似（DIVERSE），非语义层验证。
F5：execute_agenda SEEK 分支加 honesty 字段披露方向为固定常量。
F7：evolution/insight/pdca/experiment 四条模拟线 main() 补 EVIDENCE_SCOPE 标注。

边界：不改判定三值/宪法锁/权威态/冻结七件套；六字段固定；不推送 GitHub。
"""
from __future__ import annotations

import hashlib
import importlib
import os
import re
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _ledger_hashes():
    data = os.path.join(ROOT, "life_kernel", "data")
    return {f: _sha(os.path.join(data, f)) for f in sorted(os.listdir(data))
            if f.endswith(".jsonl")}


class TestF7EvidenceScope:
    """F7：四条模拟线 main() 补 EVIDENCE_SCOPE 标注。"""

    @pytest.mark.parametrize("module", ["evolution", "insight", "pdca", "experiment"])
    def test_f7_module_source_has_emit(self, module):
        p = os.path.join(ROOT, "svagent", module + ".py")
        src = open(p, encoding="utf-8").read()
        assert "evidence_scope import emit" in src
        assert 'emit("%s")' % module in src

    @pytest.mark.parametrize("module", ["evolution", "insight", "pdca", "experiment"])
    def test_f7_module_prints_scope(self, module, tmp_path):
        # repo_root() 取包路径父目录、忽略 cwd：pdca.main() 会写 /workspace/.svl_env.json。
        # 必须显式设 SVL_REPO_ROOT 到 tmp_path，才能把演示写盘导向临时区；
        # PYTHONPATH 让 subprocess 能 import 到 /workspace 的 svagent 包。
        env = dict(os.environ)
        env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
        env["SVL_REPO_ROOT"] = str(tmp_path)
        r = subprocess.run([sys.executable, "-m", "svagent." + module],
                           cwd=str(tmp_path), env=env, capture_output=True,
                           text=True, timeout=120)
        first = r.stdout.splitlines()[0] if r.stdout.splitlines() else ""
        assert "[EVIDENCE_SCOPE]" in first
        assert '"scope": "synthetic"' in first
        assert '"module": "%s"' % module in first
        # 演示写盘必须被 SVL_REPO_ROOT 导向临时区，绝不落仓库根
        assert not os.path.exists(os.path.join(ROOT, ".svl_env.json")), \
            "pdca/autopoiesis 演示污染了仓库根 .svl_env.json"


class TestScopeGuard:
    """整改边界：判定/宪法/冻结件零改动。"""

    def test_no_verdict_change_constants(self):
        from svagent.verifier_groundtruth_probe import _boundary_fields
        b = _boundary_fields()
        assert b["verdict_unchanged"] is True
        assert b["consumed"] is False
        assert b["is_gate_verdict"] is False
        assert b["ambient_still_zero"] is True
        assert b["enters_verdict"] is False
        assert b["never_self_declare_L5"] is True

    def test_baselines_unchanged(self):
        import hashlib as H
        lines = open(os.path.join(ROOT, "SESSION_HANDOFF.md"), "rb").readlines()[:2400]
        assert H.sha256(b"".join(lines)).hexdigest()[:12] == "b7a34ffd95bb"
        assert _sha(os.path.join(ROOT, "authoritative_state.json"))[:8] == "5f7a2584"


class TestF1ZeroPollution:
    """F1：record=False 裸调零污染（审计曾现场触发污染的那条路径）。"""

    def test_f1_bare_base_beat_norecord_preserves_all_ledgers(self, tmp_path, monkeypatch):
        import life_kernel.kernel as K
        real_mkdtemp = tempfile.mkdtemp
        monkeypatch.setattr(K.tempfile, "mkdtemp",
                            lambda *a, **k: real_mkdtemp(dir=str(tmp_path), **k))
        before = _ledger_hashes()
        r = K.base_beat("github_actions:run=F1TEST:utc=TEST", record=False,
                        three_lock_check=lambda: {"ok": True, "broken": (), "detail": {}})
        after = _ledger_hashes()
        assert before == after, "record=False 裸调不得改任何真实台账"
        assert r.get("error") is None

    def test_f1_circadian_norecord_derives_isolated_path(self, tmp_path, monkeypatch):
        import life_kernel.kernel as K
        real_mkdtemp = tempfile.mkdtemp
        monkeypatch.setattr(K.tempfile, "mkdtemp",
                            lambda *a, **k: real_mkdtemp(dir=str(tmp_path), **k))
        before = _ledger_hashes()
        r = K.circadian_live(record=False)
        assert before == _ledger_hashes()
        assert "steps" in r and r["verdict_unchanged"] is True

    def test_f1_explicit_log_path_still_isolated(self, tmp_path):
        import life_kernel.kernel as K
        lp = os.path.join(str(tmp_path), "path_traces.jsonl")
        before = _ledger_hashes()
        K.circadian_live(record=False, log_path=lp, max_steps=2)
        assert before == _ledger_hashes()


class TestF4VerifiedDisclosure:
    """F4：verified 保留 + verified_scope 披露仅字面不相似。"""

    def test_f4_scope_field_present_on_diverse(self):
        import life_kernel.kernel as K
        r = K._direction_content_verdict({"state": "DIVERSE"}, "任一方向")
        assert r["verified"] is True
        assert r["verified_scope"] == "direction_novelty_only_not_semantic_truth"

    def test_f4_scope_field_present_on_converged(self):
        import life_kernel.kernel as K
        r = K._direction_content_verdict({"state": "CONVERGED"}, "任一方向")
        assert r["verified"] is False
        assert r["verified_scope"] == "direction_novelty_only_not_semantic_truth"

    def test_f4_backward_compatible_keys(self):
        import life_kernel.kernel as K
        for state in ("DIVERSE", "CONVERGED", "COLD_START", None):
            r = K._direction_content_verdict({"state": state} if state else {}, "d")
            assert "verdict" in r and "verified" in r and "reason" in r

    def test_f4_evolve_content_verdict_carries_scope(self, tmp_path):
        import life_kernel.kernel as K
        lp = os.path.join(str(tmp_path), "hb.jsonl")
        r = K.evolve("F4 披露验证：全新方向文本", log_path=lp)
        cv = r["verified"]["content_verdict"]
        assert "verified_scope" in cv


class TestF5SeekConstantDisclosure:
    """F5：SEEK 分支披露方向为常量。"""

    def test_f5_seek_honesty_field(self, tmp_path):
        import life_kernel.kernel as K
        lp = os.path.join(str(tmp_path), "traces.jsonl")
        dec = {"chosen": "SEEK", "chosen_action": "seek", "at": "T",
               "chosen_urgency": 0.5, "rationale": "test"}
        out = K.execute_agenda(dec, log_path=lp)
        assert "honesty" in out
        assert "固定常量" in out["honesty"]
        assert out["verdict_unchanged"] is True

    def test_f5_seek_direction_still_constant(self, tmp_path):
        import life_kernel.kernel as K
        lp = os.path.join(str(tmp_path), "traces.jsonl")
        dec = {"chosen": "SEEK", "chosen_action": "seek", "at": "T",
               "chosen_urgency": 0.5, "rationale": "test"}
        out = K.execute_agenda(dec, log_path=lp)
        assert "向外求新刺激" in out["heartbeat"]["direction"]


class TestF3UnfreezeHeartbeat:
    """F3：heartbeat_log 移出冻结集（7→6）。"""

    def test_f3_baselines_has_six_keys(self):
        import life_kernel.kernel as K
        bp = K._load_seven_baseline()
        assert len(bp) == 6
        assert "life_kernel/data/heartbeat_log.jsonl" not in bp

    def test_f3_loader_still_reads_authoritative(self):
        import life_kernel.kernel as K
        bp = K._load_seven_baseline()
        assert bp["authoritative_state.json"] == "5f7a2584"
        assert bp["life_kernel/constitution.sha256"] == "2ad148c7"

    def test_f3_rejects_seven_keys_now(self):
        import json as J
        import life_kernel.kernel as K
        p = os.path.join(ROOT, "life_kernel", "baselines.json")
        doc = J.load(open(p, encoding="utf-8"))
        wrong = dict(doc["seven_piece"])
        wrong["life_kernel/data/heartbeat_log.jsonl"] = "ea749f76"
        import tempfile as TF
        bad = os.path.join(TF.mkdtemp(), "bad.json")
        J.dump({"seven_piece": wrong}, open(bad, "w", encoding="utf-8"))
        import pytest as PT
        with PT.raises(ValueError, match="BASELINES_MALFORMED"):
            K._load_seven_baseline(bad)


class TestA3Amendment:
    """F3 宪法写入：A3 修正案独立锁存，三锁不变。"""

    def test_a3_lock_matches(self):
        import hashlib as H
        a3 = os.path.join(ROOT, "life_kernel", "constitution_amendment_a3.json")
        lock = os.path.join(ROOT, "life_kernel", "constitution_amendment_a3.sha256")
        declared = open(lock, encoding="utf-8").read().split()[0]
        assert H.sha256(open(a3, "rb").read()).hexdigest() == declared

    def test_three_locks_still_intact(self):
        import life_kernel.kernel as K
        locks = K.verify_three_locks()
        assert locks["ok"] is True, locks.get("broken")
