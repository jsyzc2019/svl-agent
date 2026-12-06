"""InfoQ PR 重构文章借鉴三探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态 ok/专属 OK；
字面串/整数伪装 → INVALID_INPUT；六字段固定；flag 不自封 GREEN；
不注册 _LAZY；无 live_regression（用 live_shots）；锚点字面；prereg 回读 SHA 锁。
"""
import hashlib
import importlib
import inspect
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

VMP = importlib.import_module("svagent.viewport_measurement_gate")
ISG = importlib.import_module("svagent.incremental_stack_gate")
ARP = importlib.import_module("svagent.autopilot_regression_probe")

BORDER = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

MODULES = [
    (VMP, "VMP", "vmp_code", "VMP.GATE_OK"),
    (ISG, "ISG", "isg_code", "ISG.STACK_OK"),
    (ARP, "ARP", "arp_code", "ARP.AUTOPILOT_OK"),
]


# ---------- VMP 视口测量门 ----------

def test_vmp_clean_codes():
    assert VMP.check_idle_gate("s")["vmp_code"] == "VMP.GATE_OK"
    assert VMP.check_viewport_window("s")["vmp_code"] == "VMP.GATE_OK"
    assert VMP.check_batch_read_no_write("s")["vmp_code"] == "VMP.GATE_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "busy", "measured_while_busy": True}, "VMP.BUSY_MEASUREMENT"),
    ({"idle_gated": False}, "VMP.BUSY_MEASUREMENT"),
])
def test_vmp_idle_injection(kw, code):
    r = VMP.check_idle_gate("s", **kw)
    assert r["vmp_code"] == code and r["blocked_at"] == "idle_gate"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "out_window", "within_window": False}, "VMP.OUT_OF_WINDOW"),
    ({"fights_active_scroll": True}, "VMP.OUT_OF_WINDOW"),
    ({"correction_anchored_to_viewpoint": False}, "VMP.OUT_OF_WINDOW"),
])
def test_vmp_window_injection(kw, code):
    r = VMP.check_viewport_window("s", **kw)
    assert r["vmp_code"] == code and r["blocked_at"] in ("window", "anchor")


@pytest.mark.parametrize("kw,code", [
    ({"mode": "writeback", "writes_back_to_layout": True}, "VMP.WRITEBACK_IN_LOOP"),
    ({"mode": "single", "batched_read": False}, "VMP.SINGLE_READ"),
    ({"mounted_only": False}, "VMP.SINGLE_READ"),
])
def test_vmp_batch_injection(kw, code):
    r = VMP.check_batch_read_no_write("s", **kw)
    assert r["vmp_code"] == code and r["blocked_at"] in ("writeback", "batch", "mounted")


# ---------- ISG 增量栈门 ----------

def test_isg_clean_codes():
    assert ISG.check_stack_decomposition("s")["isg_code"] == "ISG.STACK_OK"
    assert ISG.check_independent_verifiability("s")["isg_code"] == "ISG.STACK_OK"
    assert ISG.check_no_monolithic_commit("s")["isg_code"] == "ISG.STACK_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "monolithic", "monolithic_submit": True}, "ISG.MONOLITHIC_COMMIT"),
    ({"decomposed_into_stack": False}, "ISG.MONOLITHIC_COMMIT"),
])
def test_isg_stack_injection(kw, code):
    r = ISG.check_stack_decomposition("s", **kw)
    assert r["isg_code"] == code and r["blocked_at"] == "decomposition"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "dependent", "stacks_mutually_dependent": True}, "ISG.NOT_INDEPENDENT"),
    ({"each_stack_independently_verifiable": False}, "ISG.NOT_INDEPENDENT"),
])
def test_isg_independence_injection(kw, code):
    r = ISG.check_independent_verifiability("s", **kw)
    assert r["isg_code"] == code and r["blocked_at"] == "independence"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "no_replay", "each_stack_replayable": False}, "ISG.NO_REPLAY"),
    ({"hidden_in_bulk": True}, "ISG.NO_REPLAY"),
])
def test_isg_replay_injection(kw, code):
    r = ISG.check_no_monolithic_commit("s", **kw)
    assert r["isg_code"] == code and r["blocked_at"] == "replay"


# ---------- ARP autopilot 回归探针 ----------

def test_arp_clean_codes():
    assert ARP.check_performance_budget_distinct_from_liveness("s")["arp_code"] == "ARP.AUTOPILOT_OK"
    assert ARP.check_synthetic_fixture_stable("s")["arp_code"] == "ARP.AUTOPILOT_OK"
    assert ARP.check_cold_warm_log_replay("s")["arp_code"] == "ARP.AUTOPILOT_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "liveness", "only_liveness_timeout": True}, "ARP.LIVENESS_ONLY"),
    ({"has_performance_budget": False}, "ARP.LIVENESS_ONLY"),
])
def test_arp_budget_injection(kw, code):
    r = ARP.check_performance_budget_distinct_from_liveness("s", **kw)
    assert r["arp_code"] == code and r["blocked_at"] == "budget"


@pytest.mark.parametrize("kw,code", [
    ({"fixture_regenerated_each_run": True}, "ARP.UNSTABLE_FIXTURE"),
    ({"mode": "live"}, "ARP.UNSTABLE_FIXTURE"),
])
def test_arp_fixture_injection(kw, code):
    r = ARP.check_synthetic_fixture_stable("s", **kw)
    assert r["arp_code"] == code and r["blocked_at"] == "fixture"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "cold", "warm_run": False}, "ARP.SINGLE_BOOT"),
    ({"mode": "warm", "cold_run": False}, "ARP.SINGLE_BOOT"),
    ({"mode": "no_log", "log_persisted_to_disk": False}, "ARP.NO_LOG_REPLAY"),
    ({"human_at_keyboard_required": True}, "ARP.NO_LOG_REPLAY"),
    ({"agent_reads_log": False}, "ARP.NO_LOG_REPLAY"),
])
def test_arp_cold_warm_injection(kw, code):
    r = ARP.check_cold_warm_log_replay("s", **kw)
    assert r["arp_code"] == code and r["blocked_at"] in ("cold_warm", "log_replay")


# ---------- 通用纪律守卫 ----------

@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_literal_string_disguise_rejected(mod, prefix, _, code_ok):
    checks = [f for f in dir(mod) if f.startswith("check_")]
    for name in checks:
        fn = getattr(mod, name)
        sig = inspect.signature(fn)
        for pname, p in sig.parameters.items():
            if pname == "subject" or p.annotation != "str":
                continue
            r = fn("s", **{pname: "clean"})
            assert r[{"VMP": "vmp_code", "ISG": "isg_code", "ARP": "arp_code"}[prefix]] == prefix + ".INVALID_INPUT", (name, pname)


@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_int_bool_disguise_rejected(mod, prefix, _, code_ok):
    key = {"VMP": "vmp_code", "ISG": "isg_code", "ARP": "arp_code"}[prefix]
    for name in [f for f in dir(mod) if f.startswith("check_")]:
        fn = getattr(mod, name)
        sig = inspect.signature(fn)
        for pname, p in sig.parameters.items():
            if p.annotation != bool:
                continue
            r = fn("s", **{pname: 1})
            assert r[key] == prefix + ".INVALID_INPUT", (name, pname)


@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_six_fields_fixed(mod, prefix, _, code_ok):
    for name in [f for f in dir(mod) if f.startswith("check_")]:
        r = getattr(mod, name)("s")
        assert all(r[k] == v for k, v in BORDER.items())


@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_flag_not_selfseal_green(mod, prefix, _, code_ok):
    s = mod.selfcheck()
    assert "GREEN" not in s["flag"]
    assert "GREEN" not in mod.live_shots()["flag"]


@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_no_lazy_registration(mod, prefix, _, code_ok):
    import svagent as S
    assert mod.__name__ not in getattr(S, "_LAZY", {})
    assert not hasattr(mod, "live_regression")


@pytest.mark.parametrize("mod,prefix,_,code_ok", MODULES)
def test_selfcheck_live_all_green(mod, prefix, _, code_ok):
    s = mod.selfcheck()
    assert s["passed"] == s["n"] and s["flag"].endswith("SCORED")
    l = mod.live_shots()
    assert l["clean"] is True and l["flag"].endswith("SCORED") and all(l["shots"].values())


def test_article_anchors_present_in_docstrings():
    vmp_doc = inspect.getdoc(VMP) or ""
    isg_doc = inspect.getdoc(ISG) or ""
    arp_doc = inspect.getdoc(ARP) or ""
    assert "2400" in vmp_doc and "视口" in vmp_doc
    assert "堆叠式" in isg_doc and "200 行" in isg_doc
    assert "冷启动" in arp_doc and "热启动" in arp_doc and "性能预算" in arp_doc


def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_infoq_pr_rebuild_20261206.json"
    sha = ROOT / "prereg_infoq_pr_rebuild_20261206.json.sha256"
    data = p.read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha.read_text().split()[0]
    j = json.loads(data)
    assert j["id"] == "prereg_infoq_pr_rebuild_20261206"
    assert set(j["new_files_must_be_absent_at_lock"]) >= {
        "svagent/viewport_measurement_gate.py",
        "svagent/incremental_stack_gate.py",
        "svagent/autopilot_regression_probe.py",
    }
