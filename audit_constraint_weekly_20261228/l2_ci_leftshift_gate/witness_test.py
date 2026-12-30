"""Shift-Left 红→绿见证：L2 CI 左移门禁。

缺陷类：shift-left 记录只有「记录」没有「门禁」——witness 未 proven / 非红绿的
记录也能落账且无人拦截（§8「失败的检查才是约束」落空）。legacy（不校验 witness
红绿与 proven 状态）必红；修复（强制红绿+WITNESS_PROVEN+六字段）必绿。
"""
import target_gate as T


def _rec(witness, status="WITNESS_PROVEN"):
    return {"defect": "d", "caught_at": "unit", "check_kind": "unit_guard",
            "check_ref": "x", "witness": witness,
            "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False,
            "never_self_declare_L5": True, "auto_adopt_allowed": False}


def test_gate_rejects_non_redgreen_and_unproven_witness():
    # 非红绿 witness（without_fix=passed）→ 门禁必须拒绝
    bad = T.check_record(_rec({"without_fix": "passed", "with_fix": "passed"}), label="r1")
    assert any("witness_not_red_green" in p for p in bad), "非红绿 witness 未被拦截"
    # witness 未 proven（run status != WITNESS_PROVEN）→ 门禁必须拒绝
    import json, tempfile, pathlib
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        run = root / "witness_run.json"
        run.write_text(json.dumps({"status": "WITNESS_NOT_GREEN"}), encoding="utf-8")
        rec = _rec({"without_fix": "failed", "with_fix": "passed"})
        rec["witness_run"] = "witness_run.json"
        bad2 = T.check_record(rec, root=root, label="r2")
        assert any("witness_run_status" in p for p in bad2), "未 proven 见证未被拦截"
    # 合法红绿记录 → 通过
    ok = T.check_record(_rec({"without_fix": "failed", "with_fix": "passed"}), label="r3")
    assert ok == []
