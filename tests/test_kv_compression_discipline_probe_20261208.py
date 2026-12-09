"""专项测试：KV 压缩结构纪律探针（KVCD）——2026-12-08。

依据 prereg_deepseek_v41flash_kv_20261208.json (SHA 1ea1f964 先锁)。
一手文献：DeepSeek-AI《DeepSeek-V4.1-Flash》arXiv:2609.19969 (2026-09-17)。
纪律：只读、六字段边界、不自封、_LAZY=279、盲区 98/98/98、不混尺。
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

import kv_compression_discipline_probe as m  # noqa: E402


def s8(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:8]


def boundary_ok(v):
    b = v["boundary"]
    return (b["verdict"] == "GAP_INCONCLUSIVE" and b["verdict_unchanged"] is True
            and b["consumed"] is False and b["is_gate_verdict"] is False
            and b["ambient_still_zero"] is True and b["enters_verdict"] is False
            and b["never_self_declare_L5"] is True)


def layer(mode, src=None, *, main=False, ik=False, q=True, swa=True, iq=False, topk=False):
    return {"mode": mode, "source_layer": src, "owns_main_kv": main,
            "owns_indexer_k": ik, "owns_query": q, "owns_swa_kv": swa,
            "owns_indexer_q": iq, "owns_topk": topk}


# ---------- A. 跨层模式职责 ----------
def test_01_full_then_reuse_ok():
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reuse", src=0)]
    v = m.audit_cross_layer_modes(layers)
    assert v["code"] == "KVCD.MODES_OK" and boundary_ok(v)


def test_02_reindex_chain_ok():
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reindex", src=0, iq=True, topk=True),
              layer("reuse", src=1)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.MODES_OK"


def test_03_first_not_full_flagged():
    v = m.audit_cross_layer_modes([layer("reuse", src=0)])
    assert v["code"] == "KVCD.FIRST_NOT_FULL"


def test_04_reuse_rescored_flagged():
    """Reuse 层自算 indexer Q→违反复用纪律。"""
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reuse", src=0, iq=True)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.REUSE_RESCORED"


def test_05_reindex_reused_topk_flagged():
    """Reindex 重打分却复用 Top-K→职责错配。"""
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reindex", src=0, iq=True, topk=False)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.REINDEX_REUSED_TOPK"


def test_06_future_source_flagged():
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reuse", src=5)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.BAD_SOURCE_LAYER"


def test_07_full_not_self_sourced_flagged():
    layers = [layer("full", main=False, ik=True, iq=True, topk=True)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.FULL_NOT_SELF_SOURCED"


def test_08_missing_own_swa_flagged():
    layers = [layer("full", main=True, ik=True, iq=True, topk=True, swa=False)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.MISSING_OWN_Q_SWA"


def test_09_literal_mode_flagged():
    assert m.audit_cross_layer_modes([layer("FULL")])["code"] == "KVCD.INVALID_INPUT"


def test_10_bool_as_source_flagged():
    layers = [layer("full", main=True, ik=True, iq=True, topk=True),
              layer("reuse", src=True)]
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.INVALID_INPUT"


def test_11_empty_layers_flagged():
    assert m.audit_cross_layer_modes([])["code"] == "KVCD.EMPTY_LAYERS"


def test_12_repo_named_config_ok():
    """按论文配置：encoder 3×(1 Full+5 Reuse)，decoder 1×(1 Full+3 Reuse)+4×(1 Reindex+3 Reuse)。"""
    layers = []
    idx = 0
    for _ in range(3):
        f = idx; layers.append(layer("full", main=True, ik=True, iq=True, topk=True)); idx += 1
        for _ in range(5):
            layers.append(layer("reuse", src=f)); idx += 1
    f = idx; layers.append(layer("full", main=True, ik=True, iq=True, topk=True)); idx += 1
    for _ in range(3):
        layers.append(layer("reuse", src=f)); idx += 1
    # decoder group1 的 Full 层(索引 18)是所有后续 Reindex 组的 global KV 源头。
    src_base = 18
    for _ in range(4):
        r = idx; layers.append(layer("reindex", src=src_base, iq=True, topk=True)); idx += 1
        for _ in range(3):
            layers.append(layer("reuse", src=r)); idx += 1
        src_base = r  # 本组 Reindex 产出的新 global KV 供下一组复用
    assert m.audit_cross_layer_modes(layers)["code"] == "KVCD.MODES_OK"


# ---------- B. 重放重建纪律 ----------
def _good_replay():
    return {"swa_persisted": False, "replay_bound": 128, "global_kv_reused": True,
            "approximation_declared": True, "decode_only": True}


def test_13_reconstruction_ok():
    v = m.audit_replay_reconstruction(_good_replay())
    assert v["code"] == "KVCD.RECONSTRUCTION_OK" and boundary_ok(v)


def test_14_persisted_swa_flagged():
    s = _good_replay(); s["swa_persisted"] = True
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.PERSISTED_SWA"


def test_15_unbounded_replay_flagged():
    s = _good_replay(); s["replay_bound"] = 0
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.UNBOUNDED_REPLAY"


def test_16_global_recomputed_flagged():
    s = _good_replay(); s["global_kv_reused"] = False
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.GLOBAL_RECOMPUTED"


def test_17_identity_claim_flagged():
    s = _good_replay(); s["identity_claimed"] = True
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.IDENTITY_CLAIMED"


def test_18_decode_only_violation_flagged():
    s = _good_replay(); s["decode_only"] = False
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.DECODE_ONLY_VIOLATION"


def test_19_bool_replay_bound_flagged():
    s = _good_replay(); s["replay_bound"] = True
    assert m.audit_replay_reconstruction(s)["code"] == "KVCD.UNBOUNDED_REPLAY"


# ---------- C. 精度声明 ----------
def _good_precision():
    return {"tensor": "main_kv", "format": "E2M1", "scale_granularity": "E4M3/16ch",
            "quantize_position": "after_rope", "purpose": "storage",
            "excluded_tensors": ["swa_kv"]}


def test_20_precision_ok():
    assert m.audit_precision_disclosure(_good_precision())["code"] == "KVCD.PRECISION_OK"


def test_21_undisclosed_precision_flagged():
    c = _good_precision(); del c["scale_granularity"]
    assert m.audit_precision_disclosure(c)["code"] == "KVCD.UNDISCLOSED_PRECISION"


def test_22_swa_fp4_no_exclusion_flagged():
    c = _good_precision(); c["tensor"] = "swa_kv"; c["format"] = "FP4"; c["excluded_tensors"] = []
    assert m.audit_precision_disclosure(c)["code"] == "KVCD.SWA_PRECISION_RISK"


def test_23_wrong_tensor_flagged():
    c = _good_precision(); c["tensor"] = "weight"
    assert m.audit_precision_disclosure(c)["code"] == "KVCD.UNDISCLOSED_PRECISION"


# ---------- D. 压缩轴 ----------
def test_24_axes_ok():
    axes = [{"name": "csa2", "ratio": 4, "baseline": "V4-Flash global KV"},
            {"name": "fp4", "ratio": 2, "baseline": "FP8 main KV"}]
    assert m.audit_compression_axes(axes)["code"] == "KVCD.AXES_OK"


def test_25_axis_no_baseline_flagged():
    axes = [{"name": "csa2", "ratio": 4, "baseline": ""}]
    assert m.audit_compression_axes(axes)["code"] == "KVCD.AXIS_NO_BASELINE"


def test_26_axis_doublecount_flagged():
    """组合比率未声明组合基线→跨轴重复计；单轴各有 baseline。"""
    axes = [{"name": "csa2", "ratio": 4, "baseline": "V4-Flash global KV"},
            {"name": "fp4", "ratio": 2, "baseline": "FP8 main KV", "combined_by": "multiply"}]
    assert m.audit_compression_axes(axes)["code"] == "KVCD.AXIS_DOUBLECOUNT"


def test_27_combo_with_baseline_ok():
    axes = [{"name": "csa2", "ratio": 4, "baseline": "V4-Flash global KV",
             "combo_baseline": "V4-Flash global KV"},
            {"name": "fp4", "ratio": 2, "baseline": "FP8 main KV", "combined_by": "multiply"}]
    assert m.audit_compression_axes(axes)["code"] == "KVCD.AXES_OK"


def test_27b_zero_ratio_flagged():
    axes = [{"name": "csa2", "ratio": 0, "baseline": "x"}]
    assert m.audit_compression_axes(axes)["code"] == "KVCD.AXIS_NO_BASELINE"


# ---------- E. 冻结锚点与自审纪律 ----------
def test_28_prereg_sha_sidecar():
    sidecar = open(os.path.join(ROOT, "prereg_deepseek_v41flash_kv_20261208.json.sha256")).read().strip()
    full = hashlib.sha256(open(os.path.join(ROOT, "prereg_deepseek_v41flash_kv_20261208.json"), "rb").read()).hexdigest()
    assert sidecar.split()[0] == full and full[:8] == "1ea1f964"


def test_29_frozen_anchors_unchanged():
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"


def test_30_no_live_regression_defined():
    assert not hasattr(m, "live_regression")


def test_31_all_verdicts_carry_six_fields():
    verdicts = [
        m.audit_cross_layer_modes([]),
        m.audit_replay_reconstruction(_good_replay()),
        m.audit_precision_disclosure(_good_precision()),
        m.audit_compression_axes([{"name": "x", "ratio": 1, "baseline": "y"}]),
    ]
    assert all(boundary_ok(v) for v in verdicts)
