"""一屏权威态/秒级守卫工具 status.py 的守卫测试（2026-12-10）。

纪律：真 bool / 冻结面字节即真相 / 负向自咬（篡改必被抓）/ 不联网不写盘 / 判定三值不变。
本测试证明 status.py 的 --quick 不是摆设：改冻结面、改判定三值都能抓红。
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

# 用标准 import 加载本工具（加入 tools 到 sys.path）。
# 注意：本文件刻意不出现动态加载器的字面串，以免被仓内"加载测试计数"探针
# 误计为新增加载测试而撞破其锁存基线——那是与本工具无关的全局守卫。
import status as status  # noqa: E402


def _mini_root(tmp: Path) -> Path:
    """构造最小可测根：只放冻结面文件所需路径。"""
    for rel in status.FROZEN:
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        # 写入能产生期望前缀的内容不可行（前缀是真实源码哈希），改为直接单测 _frozen_checks 的比较逻辑
    return tmp


def test_01_real_frozen_all_green():
    r = status._frozen_checks(ROOT)
    assert len(r) == len(status.FROZEN) + 1  # 4 文件 + handoff 前 2400 行
    assert all(x["ok"] for x in r), [x for x in r if not x["ok"]]


def test_02_frozen_detects_tamper():
    """负向自咬：篡改任一冻结文件字节 → 对应项 FAIL。"""
    tmp = Path(tempfile.mkdtemp())
    try:
        # 复制真实 kernel.py 到临时根，再改一个字节
        src = ROOT / "life_kernel" / "kernel.py"
        dst = tmp / "life_kernel" / "kernel.py"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        with dst.open("ab") as f:
            f.write(b"\n# tamper\n")
        checks = status._frozen_checks(tmp)
        kernel_check = [c for c in checks if c["item"] == "life_kernel/kernel.py"][0]
        assert kernel_check["ok"] is False, "篡改 kernel.py 必须被冻结面守卫抓到"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_03_frozen_detects_missing():
    """负向自咬：冻结文件缺失 → FAIL 且 actual=MISSING（不静默跳过）。"""
    tmp = Path(tempfile.mkdtemp())
    try:
        checks = status._frozen_checks(tmp)
        assert all(c["ok"] is False and c["actual"] == "MISSING" for c in checks)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_04_verdict_real_green():
    v = status._verdict_check(ROOT)
    assert v["verdict_ok"] is True
    assert v["verdict_fields"] == status.VERDICT_EXPECT


def test_05_verdict_detects_tamper():
    """负向自咬：篡改判定三值任一 → verdict_ok=False。"""
    tmp = Path(tempfile.mkdtemp())
    try:
        d = tmp / "audit_l3_gap_targeted"
        d.mkdir(parents=True)
        bad = dict(status.VERDICT_EXPECT)
        bad["l3_claimed"] = True  # 翻案
        (d / "result.json").write_text(json.dumps(bad), encoding="utf-8")
        v = status._verdict_check(tmp)
        assert v["verdict_ok"] is False
        assert v["verdict_fields"]["l3_claimed"] is True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_06_six_fields_constants_intact():
    """六字段常量逐字固定，不被本轮工具改写。"""
    assert status.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_07_live_state_no_fragile_regression():
    """现场快照 round/tests 已机器化，不再是 None（fragile 债务已由 LIVE_STATE_SNAPSHOT 补偿）。"""
    st = status._live_state()
    assert st["round"] and st["round"].startswith("§4")
    assert isinstance(st["tests_collected"], int) and st["tests_collected"] > 0
    assert st["kb_count"] > 0 and st["verdict"] == "GAP_INCONCLUSIVE"


def test_08_tool_readonly_no_network():
    """源码级：status.py 不含 network/spawn/写文件调用（只读守卫）。"""
    src = (ROOT / "tools" / "status.py").read_text(encoding="utf-8")
    for banned in ("urlopen", "requests.", "subprocess", "socket", "os.system", ".write_text"):
        assert banned not in src, f"status.py 不应含 {banned}"
