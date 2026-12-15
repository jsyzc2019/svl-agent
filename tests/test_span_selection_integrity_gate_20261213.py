"""§4S647 SSI Span Selection Integrity Gate 守卫测试（2026-12-13）。

来源：Preprints.org 202612.0738 Looped Transformers 综述（NOT peer-reviewed）。
覆盖：D1-D5 正反例/受控枚举伪装/首红序；span_sweep_select 执行器 argmin/argmax 翻转/
噪声带/不改入参/malformed 全型；sources/prereg SHA 锁定零改；6 逐字锚点双份全命中
（PDF-txt + 报告）；冻结面/六字段/自封边界/无 live_regression(AST)/无网络 spawn。
"""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.span_selection_integrity_gate as g

A = g._A
SIX = g._boundary_fields()
BASE = ROOT / "audit_looped_transformer_20261213"
PDF_TXT = BASE / "downloads" / "looped_transformers_v1.txt"
REPORT = ROOT / "SAFARI_SPAN_SELECTION_INTEGRITY_20261213.md"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


# -------------------------------------------------------------- D1 任务级验证
def test_d1_positive():
    assert g.check_task_level_validation("c")["ssi_code"] == A["selection_ok"]


@pytest.mark.parametrize("kw", [
    {"task_validation_done": False},
    {"val_loss_only": True},
    {"task_validation_done": False, "val_loss_only": True},
])
def test_d1_negative(kw):
    assert g.check_task_level_validation("c", **kw)["ssi_code"] == A["no_task_validation"]


@pytest.mark.parametrize("val", ["yes", 1, 0, None])
def test_d1_enum_guard(val):
    assert g.check_task_level_validation("c", task_validation_done=val)["ssi_code"] == A["invalid"]


# -------------------------------------------------------------- D2 排序翻转披露
def test_d2_same_config_no_disclosure_ok():
    assert g.check_rank_reversal_disclosed("c", proxy_argmin="s3", target_argmax="s3",
                                           reversal_disclosed=False)["ssi_code"] == A["selection_ok"]


def test_d2_reversal_hidden():
    assert g.check_rank_reversal_disclosed("c", proxy_argmin="mid", target_argmax="wide",
                                           reversal_disclosed=False)["ssi_code"] == A["reversal_hidden"]


def test_d2_reversal_disclosed_ok():
    assert g.check_rank_reversal_disclosed("c", proxy_argmin="mid", target_argmax="wide",
                                           reversal_disclosed=True)["ssi_code"] == A["selection_ok"]


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d2_bool_guard(val):
    assert g.check_rank_reversal_disclosed("c", reversal_disclosed=val)["ssi_code"] == A["invalid"]


@pytest.mark.parametrize("val", [3, None, True])
def test_d2_argmin_str_guard(val):
    assert g.check_rank_reversal_disclosed("c", proxy_argmin=val)["ssi_code"] == A["invalid"]


# -------------------------------------------------------------- D3 代理不当最终裁决
def test_d3_positive():
    assert g.check_proxy_not_final_arbiter("c")["ssi_code"] == A["selection_ok"]


@pytest.mark.parametrize("kw", [
    {"proxy_is_final_arbiter": True},
    {"target_score_checked": False},
    {"proxy_is_final_arbiter": True, "target_score_checked": False},
])
def test_d3_negative(kw):
    assert g.check_proxy_not_final_arbiter("c", **kw)["ssi_code"] == A["proxy_final_arbiter"]


@pytest.mark.parametrize("val", ["yes", 1, None])
def test_d3_bool_guard(val):
    assert g.check_proxy_not_final_arbiter("c", proxy_is_final_arbiter=val)["ssi_code"] == A["invalid"]


# -------------------------------------------------------------- D4 噪声外比较
@pytest.mark.parametrize("kw", [
    {"margin_beyond_noise": False},
    {"seeds_or_runs_recorded": False},
    {"margin_beyond_noise": False, "seeds_or_runs_recorded": False},
])
def test_d4_negative(kw):
    assert g.check_compare_beyond_noise("c", **kw)["ssi_code"] == A["within_noise"]


def test_d4_positive():
    assert g.check_compare_beyond_noise("c")["ssi_code"] == A["selection_ok"]


@pytest.mark.parametrize("val", ["yes", 1, None])
def test_d4_bool_guard(val):
    assert g.check_compare_beyond_noise("c", margin_beyond_noise=val)["ssi_code"] == A["invalid"]


# -------------------------------------------------------------- D5 扫描协议固定
@pytest.mark.parametrize("kw", [
    {"protocol_fixed": False},
    {"checkpoint_tokenizer_dataset_revision_fixed": False},
])
def test_d5_negative(kw):
    assert g.check_sweep_protocol_fixed("c", **kw)["ssi_code"] == A["sweep_unfixed"]


def test_d5_positive():
    assert g.check_sweep_protocol_fixed("c")["ssi_code"] == A["selection_ok"]


@pytest.mark.parametrize("val", ["yes", 1, None])
def test_d5_bool_guard(val):
    assert g.check_sweep_protocol_fixed("c", protocol_fixed=val)["ssi_code"] == A["invalid"]


# -------------------------------------------------------------- audit 首红序与边界
def test_audit_clean():
    assert g.audit("c")["ok"] is True
    assert g.audit("c")["blocked_at"] is None


@pytest.mark.parametrize("kw,blocked", [
    ({"val_loss_only": True}, "no_task_validation"),
    ({"proxy_argmin": "mid", "target_argmax": "wide", "reversal_disclosed": False}, "reversal_hidden"),
    ({"proxy_is_final_arbiter": True}, "proxy_final_arbiter"),
    ({"margin_beyond_noise": False}, "within_noise"),
    ({"protocol_fixed": False}, "sweep_unfixed"),
])
def test_audit_first_red(kw, blocked):
    assert g.audit("c", **kw)["blocked_at"] == A[blocked]


def test_audit_first_red_order():
    # D1 先于 D3，首红必须落在 D1
    r = g.audit("c", val_loss_only=True, proxy_is_final_arbiter=True, protocol_fixed=False)
    assert r["blocked_at"] == A["no_task_validation"]


def test_audit_boundary_fields():
    for kw in [{}, {"val_loss_only": True}, {"protocol_fixed": False}]:
        r = g.audit("c", **kw)
        for k, v in SIX.items():
            assert r[k] == v


def test_selfcheck_all_green():
    s = g.selfcheck()
    assert s["flag"] == "SSI_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    l = g.live_shots()
    assert l["flag"] == "SSI_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


# -------------------------------------------------------------- 执行器 span_sweep_select
def test_exec_no_reversal_same_argmin_argmax():
    # LOOM 1.7B：loss argmin 9v，下游 argmax 9v（12v loss 更差但下游接近）
    r = g.span_sweep_select([
        {"name": "4v", "loss": 7.90, "score": 43.0},
        {"name": "9v", "loss": 7.77, "score": 47.7},
        {"name": "12v", "loss": 7.84, "score": 47.5},
    ])
    assert r["valid"] is True
    assert r["proxy_argmin"] == "9v"
    assert r["target_argmax"] == "9v"
    assert r["rank_reversal"] is False


def test_exec_reversal():
    # SMELT：middle-half loss 最低，DCLM Core 在更大 span 达峰
    r = g.span_sweep_select([
        {"name": "mid", "loss": 1.9, "score": 60.0},
        {"name": "wide", "loss": 2.1, "score": 66.0},
    ])
    assert r["rank_reversal"] is True
    assert r["proxy_argmin"] == "mid"
    assert r["target_argmax"] == "wide"


def test_exec_noise_band():
    r = g.span_sweep_select([
        {"name": "a", "loss": 1.0, "score": 50.0},
        {"name": "b", "loss": 1.5, "score": 50.3},
    ], noise_band=0.5)
    assert r["top2_within_noise"] is True
    assert r["top2_target_gap"] == pytest.approx(0.3)


def test_exec_not_mutate_input():
    c = [{"name": "a", "loss": 1.0, "score": 2.0}]
    before = json.dumps(c)
    g.span_sweep_select(c)
    assert json.dumps(c) == before


@pytest.mark.parametrize("bad", [
    [], "not_a_list",
    [{"name": "a", "score": 2.0}],
    [{"name": "a", "loss": "x", "score": 2.0}],
    [{"name": 3, "loss": 1.0, "score": 2.0}],
    [{"loss": 1.0, "score": 2.0}],
])
def test_exec_malformed(bad):
    assert g.span_sweep_select(bad)["valid"] is False


@pytest.mark.parametrize("kw", [
    {"noise_band": -0.1},
    {"noise_band": "0.5"},
    {"proxy_key": 3},
])
def test_exec_bad_params(kw):
    cfg = [{"name": "a", "loss": 1.0, "score": 2.0}]
    assert g.span_sweep_select(cfg, **kw)["valid"] is False


# -------------------------------------------------------------- 证据链 SHA / 锚点 / 边界
def test_sources_sha_locked():
    h = hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()[:12]
    assert h == "f557395db0c1"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "88c67db17d05"


ANCHORS = [
    "validation loss is lowest when the middle half is repeated, while the DCLM Core aggregate peaks at a larger recurrent span",
    "These results motivate task-level validation when selecting recurrent visit counts and spans; validation loss alone may not preserve the downstream ranking of recurrent-span configurations",
    "The recurrent span that minimizes next-token prediction loss can differ from the one that yields the highest downstream task scores",
    "one, nine, and twelve recurrent visits yield perplexities of 9.62, 7.77, and 7.84, and mean zero-shot accuracies of 42.4%, 47.7%, and 47.5%",
    "Keeping these settings fixed across a visit-count sweep, together with checkpoint, tokenizer, dataset, and software revision, makes changes in the evaluated computation traceable",
    "validation loss and downstream task scores can favor different recurrent spans",
]


@pytest.mark.parametrize("anchor", ANCHORS)
def test_anchor_in_pdf_text(anchor):
    assert anchor in _norm(PDF_TXT)


@pytest.mark.parametrize("anchor", ANCHORS)
def test_anchor_in_report(anchor):
    assert anchor in _norm(REPORT)


def test_boundary_lock():
    assert SIX == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_no_live_regression_defined():
    tree = ast.parse((ROOT / "svagent" / "span_selection_integrity_gate.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assert node.name != "live_regression"


def test_no_network_spawn():
    src = (ROOT / "svagent" / "span_selection_integrity_gate.py").read_text(encoding="utf-8")
    for tok in ["urllib", "requests", "socket", "subprocess", "os.system", "Popen"]:
        assert tok not in src
