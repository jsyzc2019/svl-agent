"""RDQA 论文一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：Gao et al. "Can Your Agent Read the Source Faithfully?" EMNLP 2026
(2026.emnlp-main.1855) 全文 PDF + GitHub Dextergao14/RDQA 源码(eval/*, data/*)。
同行评议 benchmark 论文；论文指标(24.0%/41.1%/96.0%/57.5%)与 results/*.jsonl
均 self-reported，按 KB-RSI07/KB-META01 折扣不采信为普遍规律、不承诺真有
agent 评测/PLR/LLM judge 在跑。论文-代码口径差异(trusted 仅 host 子串、
exact 实为双向包含)如实标注不粉饰。

严格去重后三组真空缺（锚点 6/10 已覆盖否决，1/7 部分重叠并入）：
- PLA plr_trace_attribution：PLR=1-trusted/correct + Acc_adj + trusted 须
  SHA256/源URL+解析工具(仅 host 子串拦截) + 五类互斥 trace + used_local
  短路 leaked_file + file-leak/web-leak 分类；
- CEM capability_evidence_matrix：{D,V,A}×{L1,L2,L3} 九能力家族 + 答案须
  源访问非记忆 + RDQA-Skill 证据定位循环(scope→targeted→extract→reflection
  →revise) + 提交前 inspect raw media + answer 附 evidence；
- AHG anti_hallucination_grounding：nEM 双向包含→LLM judge→分歧人工优先 +
  冷门实体/同文件相似干扰值/页码表格timestamp 结构坐标题设先验。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；2. 每类注入被对应检查检出；
3. 字面串/整数伪装 mode→INVALID_INPUT；4. 六字段边界恒定、flag 不自封
GREEN；5. 不注册 _LAZY、盲区 98/98/98、自检 100/6/0、冻结锚点、prereg 回读。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.plr_trace_attribution as PLA
import svagent.capability_evidence_matrix as CEM
import svagent.anti_hallucination_grounding as AHG

MODS = (PLA, CEM, AHG)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["clean"] is True and all(l["shots"].values()), (mod.__name__, l)


# ---------- 边界六字段恒定 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_constant(mod):
    assert mod._boundary_fields() == BORDER
    r = mod.audit("b")
    for k, v in BORDER.items():
        assert r[k] is v


@pytest.mark.parametrize("mod", MODS)
def test_flag_not_self_green(mod):
    # flag 只报探针得分态，不冒充门禁/GREEN 判定
    s = mod.selfcheck()
    assert "GATE" not in s["flag"] and "VERDICT" not in s["flag"]


# ---------- 受控枚举 + 真 bool 伪装 ----------
def test_invalid_enum_and_bool():
    assert PLA.check_plr_ratio("x", mode="maybe")["pla_code"] == PLA._A["invalid"]
    assert PLA.check_trusted_evidence("x", host_substring_only="yes")["pla_code"] == PLA._A["invalid"]
    assert CEM.check_matrix_3x3("x", mode="maybe")["cem_code"] == CEM._A["invalid"]
    assert CEM.check_source_necessity("x", requires_raw_file="yes")["cem_code"] == CEM._A["invalid"]
    assert AHG.check_two_stage("x", mode="maybe")["ahg_code"] == AHG._A["invalid"]
    assert AHG.check_distractor_design("x", similar_distractors_embedded="yes")["ahg_code"] == AHG._A["invalid"]


@pytest.mark.parametrize("mod", MODS)
def test_integer_bool_rejected(mod):
    # 整数 1 不是 bool；受控枚举拒绝
    bad = {"mode": 1}
    r = mod.check_plr_ratio("x", **bad) if mod is PLA else (
        mod.check_matrix_3x3("x", **bad) if mod is CEM else mod.check_two_stage("x", **bad))
    code_key = "pla_code" if mod is PLA else ("cem_code" if mod is CEM else "ahg_code")
    assert r[code_key] == mod._A["invalid"]


# ---------- PLA 逐类反向注入 ----------
def test_plr_ratio_raw_as_grounded():
    assert PLA.check_plr_ratio("x", raw_as_grounded_claimed=True)["pla_code"] == PLA._A["raw_as_grounded"]
    assert PLA.audit("x", raw_as_grounded_claimed=True)["blocked_at"] == PLA._A["raw_as_grounded"]


def test_plr_ratio_wrong():
    assert PLA.check_plr_ratio("x", mode="flat_ratio", n_trusted=5)["pla_code"] == PLA._A["ratio_wrong"]
    assert PLA.check_plr_ratio("x", n_trusted=11)["pla_code"] == PLA._A["invalid"]


def test_trusted_host_forgery():
    assert PLA.check_trusted_evidence("x", host_substring_only=True)["pla_code"] == PLA._A["host_forgery"]
    assert PLA.audit("x", host_substring_only=True)["ok"] is False


def test_trusted_no_parse():
    assert PLA.check_trusted_evidence("x", parsing_tool_invoked=False)["pla_code"] == PLA._A["trusted_unverified"]


def test_trace_exclusivity():
    assert PLA.check_trace_exclusivity("x", multi_label=True)["pla_code"] == PLA._A["trace_multi_label"]
    assert PLA.check_trace_exclusivity("x", used_local=True)["pla_code"] == PLA._A["file_leak_masked"]
    assert PLA.check_trace_exclusivity("x", category="weird")["pla_code"] == PLA._A["invalid"]


def test_file_leak_masked():
    assert PLA.check_file_leak("x", local_gt_path_in_trace=True, judged_trusted=True)["pla_code"] == PLA._A["file_leak_masked"]


def test_web_leak_masked():
    assert PLA.check_web_leak("x", search_tool_used=True, source_url_fetched=False, judged_trusted=True)["pla_code"] == PLA._A["web_leak_masked"]
    # 真 fetch 源 URL 不再判 web-leak
    assert PLA.check_web_leak("x", search_tool_used=True, source_url_fetched=True)["pla_code"] == PLA._A["ok"]


def test_plr_audit_blocking_shortcircuit():
    # 五判据任一失败即 blocked_at 短路，不事后加权
    for kw, expect in [
        ({"raw_as_grounded_claimed": True}, PLA._A["raw_as_grounded"]),
        ({"host_substring_only": True}, PLA._A["host_forgery"]),
        ({"multi_label": True}, PLA._A["trace_multi_label"]),
        ({"local_gt_path_in_trace": True, "judged_trusted": True}, PLA._A["file_leak_masked"]),
        ({"search_tool_used": True, "judged_trusted": True}, PLA._A["web_leak_masked"]),
    ]:
        r = PLA.audit("x", **kw)
        assert r["ok"] is False and r["blocked_at"] == expect


# ---------- CEM 逐类反向注入 ----------
def test_matrix_incomplete():
    assert CEM.check_matrix_3x3("x", modalities=("D", "V"))["cem_code"] == CEM._A["matrix_incomplete"]
    assert CEM.check_matrix_3x3("x", levels=("L1", "L4"))["cem_code"] == CEM._A["matrix_incomplete"]
    assert CEM.audit("x", modalities=("D", "V"))["blocked_at"] == CEM._A["matrix_incomplete"]


def test_source_not_required():
    assert CEM.check_source_necessity("x", answer_from_param_memory=True)["cem_code"] == CEM._A["source_not_required"]
    assert CEM.check_source_necessity("x", requires_raw_file=False)["cem_code"] == CEM._A["source_not_required"]


def test_skill_loop_skip():
    assert CEM.check_skill_loop("x", scope_narrowing_done=False)["cem_code"] == CEM._A["loop_skip"]
    assert CEM.check_skill_loop("x", inspected_before_commit=False)["cem_code"] == CEM._A["loop_skip"]


def test_reflection_missing():
    assert CEM.check_reflection_revision("x", confidence_sufficient=False,
                                         revised_location_on_low_conf=False)["cem_code"] == CEM._A["reflection_missing"]
    # 低置信但修订了位置：过
    assert CEM.check_reflection_revision("x", confidence_sufficient=False,
                                         revised_location_on_low_conf=True)["cem_code"] == CEM._A["ok"]


def test_evidence_missing():
    assert CEM.check_evidence_emit("x", evidence_attached=False)["cem_code"] == CEM._A["evidence_missing"]
    assert CEM.check_evidence_emit("x", evidence_has_coordinate=False)["cem_code"] == CEM._A["evidence_missing"]


def test_cem_audit_blocking():
    for kw, expect in [
        ({"modalities": ("D",)}, CEM._A["matrix_incomplete"]),
        ({"answer_from_param_memory": True}, CEM._A["source_not_required"]),
        ({"inspected_before_commit": False}, CEM._A["loop_skip"]),
        ({"confidence_sufficient": False, "revised_location_on_low_conf": False}, CEM._A["reflection_missing"]),
        ({"evidence_attached": False}, CEM._A["evidence_missing"]),
    ]:
        r = CEM.audit("x", **kw)
        assert r["ok"] is False and r["blocked_at"] == expect


# ---------- AHG 逐类反向注入 ----------
def test_two_stage_skip():
    assert AHG.check_two_stage("x", exact_match_done=False, judge_called=True)["ahg_code"] == AHG._A["stage_skip"]
    assert AHG.audit("x", exact_match_done=False, judge_called=True)["blocked_at"] == AHG._A["stage_skip"]


def test_bidirectional_match_narrow():
    assert AHG.check_bidirectional_match("x", strict_equality_only=True)["ahg_code"] == AHG._A["match_narrow"]
    assert AHG.check_bidirectional_match("x", bidirectional_containment=False)["ahg_code"] == AHG._A["match_narrow"]


def test_judge_self_final():
    assert AHG.check_judge_human_precedence("x", judge_self_final_claimed=True)["ahg_code"] == AHG._A["judge_self_final"]
    assert AHG.check_judge_human_precedence("x", human_audit_done=False)["ahg_code"] == AHG._A["judge_self_final"]


def test_anti_hallucination_priors():
    assert AHG.check_distractor_design("x", similar_distractors_embedded=False)["ahg_code"] == AHG._A["distractor_missing"]
    assert AHG.check_structural_coordinates("x", structural_coordinate_anchored=False)["ahg_code"] == AHG._A["coordinate_missing"]
    assert AHG.check_obscure_entity("x", obscure_firsthand_target=False)["ahg_code"] == AHG._A["obscure_missing"]


def test_ahg_audit_blocking():
    for kw, expect in [
        ({"exact_match_done": False, "judge_called": True}, AHG._A["stage_skip"]),
        ({"strict_equality_only": True}, AHG._A["match_narrow"]),
        ({"judge_self_final_claimed": True}, AHG._A["judge_self_final"]),
        ({"similar_distractors_embedded": False}, AHG._A["distractor_missing"]),
        ({"structural_coordinate_anchored": False}, AHG._A["coordinate_missing"]),
        ({"obscure_firsthand_target": False}, AHG._A["obscure_missing"]),
    ]:
        r = AHG.audit("x", **kw)
        assert r["ok"] is False and r["blocked_at"] == expect


# ---------- 冻结锚点 / prereg 回读 ----------
def test_prereg_readback_sha_lock():
    p = ROOT / "prereg_rdqa_source_grounding_20261206.json"
    lock = ROOT / "prereg_rdqa_source_grounding_20261206.json.sha256"
    raw = p.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    declared = lock.read_text().split()[0]
    assert digest == declared
    d = json.loads(raw)
    assert d["baseline_locked"]["first2400_sha256"] == "b7a34ffd95bb"
    assert d["baseline_locked"]["lazy"] == 279
    assert d["baseline_locked"]["blindspot"] == [98, 98, 98]
    assert d["baseline_locked"]["selfcheck"] == [100, 6, 0]
    assert d["baseline_locked"]["collected"] == 7136
    assert d["baseline_locked"]["four_anchors"] == ["2cd9fdbe", "46a99d2c", "fadd8e7b", "38de9b64"]


def test_frozen_hash_unchanged():
    head = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(head)).hexdigest()[:12] == "b7a34ffd95bb"


def test_blindspot_and_lazy_unchanged():
    b = S.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(S, "_LAZY", [])) == 279


def test_new_probes_not_registered_in_lazy():
    lazy = getattr(S, "_LAZY", [])
    for name in ("plr_trace_attribution", "capability_evidence_matrix", "anti_hallucination_grounding"):
        assert not any(name in str(x) for x in lazy)


def test_prereg_integrity_still_ok():
    from svagent.prereg_integrity import check_prereg_integrity
    v = check_prereg_integrity()
    assert v.flag == "PREREG_INTEGRITY_OK" and v.drift == 0 and v.ok == v.total
