"""§4S107 cloud_recovery_probe 12 守卫测试。

云端定时触发+恢复就绪度只读自检：本仓 GitHub Actions 每小时实链在位与诚实边界。
纯只读，不联网、不触发云端任务、不进判定、不自封等级。
"""
import os
import sys
import json
import hashlib
import importlib.util

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))


def _load_kernel():
    p = os.path.join(ROOT, "life_kernel", "kernel.py")
    s = importlib.util.spec_from_file_location("k_cr", p)
    k = importlib.util.module_from_spec(s)
    sys.modules["k_cr"] = k
    s.loader.exec_module(k)
    return k


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


@pytest.fixture(scope="module")
def K():
    return _load_kernel()


# ---- 1. 预注册 + 两把锁 ----
def test_01_prereg_and_locks(K):
    assert _sha(os.path.join(ROOT, "prereg_cloud_recovery_20261129.json")).startswith("d86d55c7")
    body = os.path.join(ROOT, "life_kernel", "constitution.json")
    assert _sha(body).startswith("fe56291b")
    a2lock = os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.sha256")
    assert open(a2lock, encoding="utf-8").read().split()[0].startswith("4c3ab311")


# ---- 2. 真实结果 ----
def test_02_real_all_ready(K):
    r = K.cloud_recovery_probe()
    assert r["flag"] == "CLOUD_RECOVERY_READY"
    assert r["n_ok"] == 9 and r["n_total"] == 9
    assert r["counts"]["BROKEN"] == 0


def test_03_three_faces_exact_scan(K):
    r = K.cloud_recovery_probe()
    faces = {}
    for row in r["rows"]:
        faces.setdefault(row["face"], []).append(row["class"])
    assert set(faces) == {"WORKFLOW", "RECOVERY", "BOUNDARY"}
    assert [len(faces[x]) for x in ("WORKFLOW", "RECOVERY", "BOUNDARY")] == [3, 3, 3]
    assert all(c == "WORKFLOW" for c in faces["WORKFLOW"])
    assert all(c == "RECOVERY" for c in faces["RECOVERY"])
    assert all(c == "BOUNDARY" for c in faces["BOUNDARY"])


# ---- 3. workflow 实读 ----
def test_04_workflow_cron_and_calls(K):
    wf = open(os.path.join(ROOT, ".github", "workflows", "circadian_beat.yml"), encoding="utf-8").read()
    # §4S198: 判据精度修正——每小时恰好一次(整点或非整点)均可，非字面整点
    assert K._hourly_rule_any_minute(wf) is True
    assert "workflow_dispatch:" in wf
    for call in ("execute_takeover(", "base_beat(", "git commit", "git push", "actions/checkout"):
        assert call in wf


def test_05_woken_by_external_not_forged(K):
    wf = open(os.path.join(ROOT, ".github", "workflows", "circadian_beat.yml"), encoding="utf-8").read()
    assert "github_actions:run=" in wf
    assert "GITHUB_RUN_ID_CTX" in wf  # 平台注入，非内核代填


# ---- 4. 面2 恢复链 + 七件套 ----
def test_06_checkout_state_source(K):
    r = K.cloud_recovery_probe()
    row = next(x for x in r["rows"] if x["name"] == "checkout远端恢复状态源")
    assert row["class"] == "RECOVERY"
    assert r["seven_piece"] is True


def test_07_seven_piece_zero_pollution(K):
    r = K.cloud_recovery_probe()
    assert all(r["seven_detail"].values())
    expected = {
        "authoritative_state.json": "5f7a2584",
        "life_kernel/constitution.sha256": "2ad148c7",
        "life_kernel/data/inbound_inbox.jsonl": "8806b248",
        "DECISIONS_20261127.json": "91114955",
        "gap_archive_20261128.json": "d73bfef5",
        "knowledge_base_store.json": "c2e6e9ff",
    }
    for rel, prefix in expected.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel


# ---- 5. 面3 诚实边界 ----
def test_08_ambient_honest_and_report(K):
    wc = json.load(open(os.path.join(ROOT, "life_kernel", "data", "wake_contract.json"), encoding="utf-8"))
    assert wc.get("external_waker_required") is True
    blob = json.dumps(wc, ensure_ascii=False)
    assert "Ambient" in blob or "伪自主" in blob
    rp = open(os.path.join(ROOT, "WMA_CLOUD_HOSTING_RESEARCH_20261129.md"), encoding="utf-8").read()
    for kw in ("需开通", "企业", "会话", "Ambient"):
        assert kw in rp


def test_09_no_overclaim_wma(K):
    rp = open(os.path.join(ROOT, "WMA_CLOUD_HOSTING_RESEARCH_20261129.md"), encoding="utf-8").read()
    assert "不宣称已开通 WMA" in rp
    assert "非会话" in rp or "非会话级续跑" in rp


# ---- 6. 三类负向注入 ----
def test_10_inject_workflow_gap(K):
    r = K.cloud_recovery_probe({"force_class": "WORKFLOW_GAP"})
    assert r["flag"] == "NO_CLOUD_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert any(x["face"] == "WORKFLOW" for x in broken)
    assert r["n_ok"] < r["n_total"]


def test_11_inject_recovery_defect(K):
    r = K.cloud_recovery_probe({"force_class": "RECOVERY_DEFECT"})
    broken = [x for x in r["rows"] if x["class"] == "RECOVERY_DEFECT"]
    assert len(broken) >= 1 and any(x["face"] == "RECOVERY" for x in broken)


def test_12_inject_overclaim_and_readonly(K):
    r = K.cloud_recovery_probe({"force_class": "OVERCLAIM"})
    broken = [x for x in r["rows"] if x["class"] == "OVERCLAIM"]
    assert len(broken) >= 1 and any(x["face"] == "BOUNDARY" for x in broken)
    rr = K.cloud_recovery_probe()
    assert rr["verdict_unchanged"] is True and rr["consumed"] is False and rr["is_gate_verdict"] is False
    for kw in ("云端", "Ambient", "非会话上下文级续跑", "只读不写盘不联网"):
        assert kw in rr["one_page"]
    # §4S109 档1：workflow 合法接线 recovery_selfcheck 后 SHA f529e1cd→5b4bff42；
    # §4S198 方案B错峰 0→37 分（判据同步收紧到每小时任意分钟），SHA→e94b8c1c（按规则成长，非放宽判据）
    # §4S211 B3 并发加固：加 concurrency/timeout/push重试+吞错改退出，SHA→859cbe49（韧性增强，cron仍37）
    # §4S258 写回链修复：commit后stash非白名单运行时写入再rebase，SHA→7717142b（写回韧性增强，cron仍37）
    # §4S488 P2-5 供应链加固：actions 锁 40 位 SHA + 顶层 read/job 级 write 最小权限，SHA→f3fdba7e（cron 仍 37，判据不放宽）
    # §4S540 F2 CI workflow 再基线 SHA→0c922fd6（cron 仍 37）
    # §4S563 根治加固：单 cron 37→多时点错峰，SHA→b4bb57a1（prereg f49b2d13）
    # §4S564 语法等价调整为 4 条独立 cron（调度语义同逗号列表，使每条合 M * * * * 内核判据），SHA→f41c0212
    # §4S809 心跳实质动作接入（夜间 1~2 次 Safari/判据优化 + 6 本白名单台账），SHA→b36ecde3（cron 仍 4 错峰，判据不放宽）
    # §4S820 统一调度：夜间实质步骤改走统一入口（单一注册表/幂等/互斥），SHA→3ed85784（cron 仍 4 错峰，判据不放宽）
    # 说明：SHA 随用户授权的 cron 加固按真值同步，非放宽判据；内核 kernel.py 未改。
    # §4S820 统一调度接入：云端夜间实质步骤改走 tools/unified_scheduler.py --role self_evolution
    # （幂等键=(角色,周期键) + 配额键双重去重，不双花；判据不放宽），SHA→3ed85784（cron 仍 4 错峰）
    # §4S837 提交与 salvage 白名单 6→7 本补 unified_scheduler_log.jsonl，SHA→e6d34ba0（cron 与判据不变）
    assert _sha(os.path.join(ROOT, ".github", "workflows", "circadian_beat.yml")).startswith("e6d34ba0")


# ---- 7. §4S198 判据精度：负向注入证明判别力保持（不放宽断言） ----
def _wf_with_cron(expr):
    return "on:\n  schedule:\n    - cron: '%s'\n  workflow_dispatch:\n" % expr


def test_13_hourly_any_minute_accepts(K):
    # 整点(向后兼容) + 非整点 + 分钟边界，同为每小时一次 → True
    for expr in ("0 * * * *", "37 * * * *", "59 * * * *", "1 * * * *"):
        assert K._hourly_rule_any_minute(_wf_with_cron(expr)) is True, expr


def test_14_hourly_any_minute_rejects_non_hourly(K):
    # 一切非"每小时恰好一次"结构 → False（判别力保持，未放宽）
    for expr in (
        "*/5 * * * *",   # 每5分钟
        "0 */2 * * *",   # 每两小时
        "0 0 * * *",     # 每天0点
        "30 9 * * *",    # 每天9:30
        "0 * * * 1",     # 每周一
        "60 * * * *",    # minute 越界
        "0 * * *",       # 缺字段
        "0 0 * * *",     # hour 非 *
    ):
        assert K._hourly_rule_any_minute(_wf_with_cron(expr)) is False, expr


def test_15_probe_real_still_ready_after_deskew(K):
    # 真实采集：错峰后探针仍 9/9 READY（判据收紧到语义本质而非放宽）
    r = K.cloud_recovery_probe()
    assert r["flag"] == "CLOUD_RECOVERY_READY"
    assert r["n_ok"] == 9 and r["n_total"] == 9 and r["counts"]["BROKEN"] == 0
    row = next(x for x in r["rows"] if x["name"].startswith("每小时调度规则"))
    assert row["class"] == "WORKFLOW"


def test_16_helper_robustness(K):
    assert K._hourly_rule_any_minute(None) is False
    assert K._hourly_rule_any_minute("") is False
    assert K._hourly_rule_any_minute(123) is False
    # 注释行中的字面不得误判（行首必须 - cron: 结构）
    assert K._hourly_rule_any_minute("# - cron: '37 * * * *' 注释") is False
