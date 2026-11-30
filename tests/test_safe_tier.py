"""§4S214 安全档 S1(sync唯一通道硬阻断) / S2(预注册完整性守卫) 回归测试。

不改七件套/权威态字节，verdict 恒不进判定。
"""
import os
import json
import hashlib
import subprocess
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ---------- S1: push_with_token.sh 运行时硬阻断 ----------

def test_s1_default_refused_without_optin():
    """默认无 opt-in：必须 REFUSED，不进入 token/push 阶段。"""
    env = dict(os.environ)
    env.pop("ALLOW_LEGACY_FULL_PUSH", None)
    env["GITHUB_TOKEN"] = "dummy"
    r = subprocess.run(["bash", os.path.join(ROOT, "tools", "push_with_token.sh"), "msg"],
                       env=env, capture_output=True, text=True, timeout=15)
    assert r.returncode == 3
    assert "REFUSED" in r.stderr
    assert "sync_via_api.py" in r.stderr


def test_s1_optin_reaches_original_path():
    """显式 opt-in=1：进入原路径（无 token 时停在 token 检查，证明门禁已放行）。"""
    env = dict(os.environ)
    env["ALLOW_LEGACY_FULL_PUSH"] = "1"
    env["GITHUB_TOKEN"] = ""
    r = subprocess.run(["bash", os.path.join(ROOT, "tools", "push_with_token.sh"), "msg"],
                       env=env, capture_output=True, text=True, timeout=15)
    assert r.returncode == 2
    assert "需先注入 GITHUB_TOKEN" in r.stderr
    assert "REFUSED" not in r.stderr


def test_s1_bash_syntax_ok():
    r = subprocess.run(["bash", "-n", os.path.join(ROOT, "tools", "push_with_token.sh")],
                       capture_output=True, text=True, timeout=15)
    assert r.returncode == 0


# ---------- S2: 预注册完整性守卫 ----------

def test_s2_real_locks_all_ok():
    from svagent.prereg_integrity import check_prereg_integrity
    v = check_prereg_integrity()
    assert v.flag == "PREREG_INTEGRITY_OK"
    assert v.total >= 44
    assert v.drift == 0 and v.missing_source == 0
    assert v.ok == v.total
    assert v.verdict == "GAP_INCONCLUSIVE"
    assert v.consumed is False and v.is_gate_verdict is False
    assert v.ambient_still_zero is True


def test_s2_detects_tampered_raw(tmp_path):
    from svagent.prereg_integrity import check_prereg_integrity
    (tmp_path / "prereg_x.json").write_text('{"a": 1}', encoding="utf-8")
    h = hashlib.sha256((tmp_path / "prereg_x.json").read_bytes()).hexdigest()
    (tmp_path / "prereg_x.json.sha256").write_text(h + "\n", encoding="utf-8")
    assert check_prereg_integrity(tmp_path).flag == "PREREG_INTEGRITY_OK"
    (tmp_path / "prereg_x.json").write_text('{"a": 2}', encoding="utf-8")
    v = check_prereg_integrity(tmp_path)
    assert v.flag == "PREREG_INTEGRITY_DRIFT"
    assert v.drift == 1


def test_s2_supports_normalized_digest(tmp_path):
    """规范化口径：pop sha256 + sort_keys。"""
    from svagent.prereg_integrity import check_prereg_integrity
    d = {"b": 2, "a": 1, "sha256": "placeholder"}
    (tmp_path / "prereg_y.json").write_text(json.dumps(d), encoding="utf-8")
    clone = dict(d); clone.pop("sha256")
    h = hashlib.sha256(json.dumps(clone, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    (tmp_path / "prereg_y.sha256").write_text(h + "  prereg_y.json\n", encoding="utf-8")
    v = check_prereg_integrity(tmp_path)
    assert v.flag == "PREREG_INTEGRITY_OK"
    assert v.checks[0].method == "normalized"


def test_s2_supports_prefix_digest(tmp_path):
    """前缀口径：声明值为实算值前 12 位。"""
    from svagent.prereg_integrity import check_prereg_integrity
    (tmp_path / "prereg_z.json").write_text('{"k": "v"}', encoding="utf-8")
    h = hashlib.sha256((tmp_path / "prereg_z.json").read_bytes()).hexdigest()
    (tmp_path / "prereg_z.json.sha256").write_text(h[:12] + "\n", encoding="utf-8")
    v = check_prereg_integrity(tmp_path)
    assert v.flag == "PREREG_INTEGRITY_OK"
    assert v.checks[0].method == "raw"


def test_s2_detects_missing_source(tmp_path):
    from svagent.prereg_integrity import check_prereg_integrity
    (tmp_path / "prereg_ghost.json.sha256").write_text("a" * 64 + "\n", encoding="utf-8")
    v = check_prereg_integrity(tmp_path)
    assert v.flag == "PREREG_INTEGRITY_DRIFT"
    assert v.missing_source == 1
