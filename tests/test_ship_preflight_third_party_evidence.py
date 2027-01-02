# -*- coding: utf-8 -*-
"""§4S918 shift-left：船闸内容扫描对第三方取证快照的假阳性根修红绿见证。

缺陷：scan_content 无差别扫描 audit_*/sources/**（第三方上游仓字节冻结
取证快照），上游公开测试夹具里的假 token（CCA sanitizer.test.ts 等 5 处）
被当成「本仓凭证泄漏」，M11 ship_preflight 判 GAP，看板 12 项级联 2 测试失败。
根修：该类路径显式 skip（THIRD_PARTY_EVIDENCE_SNAPSHOT）且不静默（计入
skipped 可见）；本仓自有文件的扫描覆盖不变（test_02 守卫不放水）。

由 tools/shift_left.py witness 在临时目录对 target_gate.py 副本运行（红绿），
也在仓内作为常规单测运行（直载仓内模块）。
"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# 假 token 用「模式外构造」拼接，避免本文件自身被船闸内容扫描命中（§4S918 实测教训）
FAKE_TOKEN = "ghp_" + "x" * 38


def _load_target():
    env_target = os.environ.get("SHIFT_LEFT_TARGET")
    if env_target:
        spec = importlib.util.spec_from_file_location(
            "shift_left_target_board", Path(env_target).resolve()
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from tools import agent_handover_board as mod

    return mod


class TestThirdPartyEvidenceSnapshotSkip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_target()

    def test_01_third_party_snapshot_with_fake_token_is_skipped_visible(self):
        """取证快照内的上游假 token 被 skip 且如实出现在 skipped（不静默）。"""
        import tempfile

        scan_content = self.mod.scan_content
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            snap = root / "audit_demo_20270101" / "sources" / "test" / "sanitizer.test.ts"
            snap.parent.mkdir(parents=True)
            snap.write_text(
                f"const token = {FAKE_TOKEN};",
                encoding="utf-8",
            )
            out = scan_content(root, ["audit_demo_20270101/sources/test/sanitizer.test.ts"])
            self.assertEqual(out["findings"], [])
            self.assertEqual(len(out["skipped"]), 1)
            self.assertEqual(out["skipped"][0]["reason"], "THIRD_PARTY_EVIDENCE_SNAPSHOT")
            self.assertEqual(
                out["skipped"][0]["path"], "audit_demo_20270101/sources/test/sanitizer.test.ts"
            )

    def test_02_repo_owned_file_with_token_like_string_still_flagged(self):
        """守卫不放水：本仓自有路径的 token 形态字符串仍被命中。"""
        import tempfile

        scan_content = self.mod.scan_content
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            f = root / "scripts" / "demo.py"
            f.parent.mkdir(parents=True)
            f.write_text(f"TOKEN = {FAKE_TOKEN}", encoding="utf-8")
            out = scan_content(root, ["scripts/demo.py"])
            self.assertEqual(out["skipped"], [])
            self.assertEqual(len(out["findings"]), 1)
            self.assertEqual(out["findings"][0]["path"], "scripts/demo.py")

    def test_03_predicate_boundary_not_overbroad(self):
        """判定不过宽：audit_ 下非 sources 深度、或非 audit_ 前缀不算快照。"""
        pred = self.mod.is_third_party_evidence_snapshot
        self.assertFalse(pred("audit_demo_20270101/report.md"))
        self.assertFalse(pred("tools/audit_helper/sources/x.ts"))
        self.assertFalse(pred("audit_demo_20270101/sources_extra/x.ts"))
        self.assertTrue(pred("audit_demo_20270101/sources/x.ts"))


if __name__ == "__main__":
    unittest.main()
