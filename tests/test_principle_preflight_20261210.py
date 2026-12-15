"""元原则反哺预检器 PPF 守卫测试（§4S599）。

覆盖：单一词表源（复用凝炼器 PRINCIPLES/core，零漂移）、覆盖画像结构、
未声明≠违规的诚实边界、元反馈 principle_coverage、增量 targets 对接、
纯只读无网络无写盘、冻结面/三值/六字段守恒。

标准 import 避开加载计数探针的双字面串判据；不触碰真实冻结面。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import knowledge_distill as kd  # noqa: E402
import principle_preflight as ppf  # noqa: E402


@pytest.fixture(scope="module")
def idx():
    return json.loads((ROOT / "knowledge_index.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def report(idx):
    return ppf.preflight(idx=idx)


# ---- 单一词表源（零漂移）----
def test_vocab_single_source():
    assert "knowledge_distill.PRINCIPLES" in ppf.__doc__ or "knowledge_distill" in ppf.preflight.__doc__
    src = (ROOT / "tools" / "principle_preflight.py").read_text(encoding="utf-8")
    assert "import knowledge_distill as kd" in src
    # 不得另造词表常量（PRINCIPLES 只在凝炼器定义）
    assert "PRINCIPLES = [" not in src


def test_core_specs_match_distill(idx):
    report = ppf.preflight(idx=idx)
    specs = ppf.core_principles()
    core = kd.distill(idx)["core_principles"]
    assert {s["principle"] for s in specs} == set(core)
    assert len(specs) == len(core) == 8


# ---- 覆盖画像结构 ----
def test_schema_counts(report):
    assert report["schema"] == "principle-preflight/v1"
    c = report["counts"]
    # 探针数随知识库增量入库增长（§4S604 Hindsight HMEM 375→379，§4S606 OpenShell OSP 379→380，
    #   §4S608 AlphaLab ALP 380→381，§4S611 darwin-skill DAR 381→382，
    #   §4S613 BIA 已覆盖项四环节 382→383，§4S617 AQuA 递归研究治理 383→384，
    #   §4S619 AIG 规则治理借鉴 384→385，§4S621 Verification Plateau/verifier-lag 385→386，
    #   §4S622 Hegel Machine/assumption-lineage 386→387，
    #   §4S623 Self-Evolve Safely/misevolution 387→388，
    #   §4S624 Experience Compression Spectrum/压缩谱系 388→389，
    #   §4S625 Consistency Gap/一致性缺口 389→390，
    #   §4S626 MemRSI 策略-harness 协同进化 390→391），
    #   §4S627 Hermes Agent 闭环学习循环 391→392，
    #   §4S628 aiXdecision-4b 决策接口与 harness 证据链 392→393，
    #   §4S629 人脑睡眠清理机制/夜间巩固轨道 SCG 393→394，
    #   §4S630 夜间巩固轨道转正 OCP 394→395，
    #   §4S631 Agent自进化四框架决策链 EVO-FW 395→396，
    #   §4S632 Terminal-RSI 边界判据 TRSI 396→397，
    #   §4S633 TWMI-Bench 多图协调评测边界判据 TWMI 397→398，
    #   §4S634 Science Robotics 交互边界 SRI 398→399，§4S636 异构计算 HC 399→400，
    #   §4S637 GWT 选择性访问 GSA 400→401，§4S638 动态名单调度 DRR 401→402，
    #   §4S639 配对消融对照 DRA 402→403，
    #   §4S640-644 五轮借鉴(GMDR/CFR/TVS/CRH/EVC)+§4S646 CAL 经 knowledge_cycle --sync --apply 增量入库 403→409，
    #   §4S647 SSI 配置选择排序完整性借鉴经 knowledge_cycle --sync --apply 增量入库 409→410，
    #   §4S648 OPG 双向义务保全借鉴经 knowledge_cycle --sync --apply 增量入库 410→411，
    #   §4S649 MEI 迁移评测治理借鉴经 knowledge_cycle --sync --apply 增量入库 411→412，
    #   §4S650 PRTG 论文派生rubric任务治理借鉴经 knowledge_cycle --sync --apply 增量入库 412→413，
    #   §4S651 RFG REVIEW_FLAG规则二分借鉴经 knowledge_cycle --sync --apply 增量入库 413→414，
    #   §4S657 R2 HarnessKG 超图记忆演化治理借鉴(HME)经 knowledge_cycle --sync --apply 增量入库 414→415，
    #   §4S658 R3 rogue swarm 测量篡改治理借鉴(MTRR)经 knowledge_cycle --sync --apply 增量入库 415→416，
    #   §4S659 R4 DeepSeek-V4.1-Flash-1214 模型卡借鉴(IAP)经 knowledge_cycle --build 全量重建入库 416→417，
    #   §4S660 CANN 四项目组深读(BEI)经 knowledge_cycle --build 全量重建入库 417→418，
    #   §4S661 WorldTruth 失败保真基准借鉴(FFE)经 knowledge_cycle --build 全量重建入库 418→419，
    #   §4S662 Relic(arXiv:2609.32965)+两仓库借鉴(PEB)经 knowledge_cycle --build 全量重建入库 419→420，
    #   §4S663 M-RSI+RSI-Compass借鉴(DVE)经 knowledge_cycle --build 全量重建入库 420→421，
    #   §4S664 3D Coding综述借鉴(CEI)经 knowledge_cycle --sync --apply 增量入库 421→422，
    #   §4S665 组织智能综述二次精研(SID取源去重纪律)经 knowledge_cycle --sync --apply 增量入库 422→423，
    #   §4S666 隔离沙箱夜间巩固轨道报告(FCB反馈闭环冷启动自举)经 knowledge_cycle --sync --apply 增量入库 423→424，
    #   §4S669 技能污染不可逆/pre-commit准入借鉴(SCHG)经 knowledge_cycle --sync --apply 增量入库 424→425，
    #   §4S670 问责层relay失效/结论载体污染借鉴(ARCG)经 knowledge_cycle --sync --apply 增量入库 425→426，
    #   §4S671 习得经验环境权限禁锢借鉴(AACG)经 knowledge_cycle --sync --apply 增量入库 426→427，
    #   §4S676 P2 受控回写就绪度只读探针(KRWP,本仓自研)经 knowledge_cycle --build 全量重建入库 427→428，
    #   §4S679 Safari 验证型 LICA 已落地改进声称审计探针(本仓自研)经 knowledge_cycle --build 全量重建入库 428→429，
    #   §4S685 Anthropic WP2026-04 RSI节奏诚实性候选探针(RSI_PACE,本仓自研)经 knowledge_cycle --sync --apply 增量入库 429→430，
    #   §4S686 Colombo arXiv:2611.23080v2 复杂度夹逼诚实性候选探针(COMBO,本仓自研)经 knowledge_cycle --sync --apply 增量入库 430→431，
    #   现场由 knowledge_index.json 抽取（knowledge_cycle --sync --apply 后 431），按仓库成长惯例更新快照，不放水
    assert c["probes_checked"] == 431
    assert c["core_principles"] == 8
    assert c["total_hits"] >= 0
    assert 0 <= c["all_principles_hit"] <= c["probes_checked"]


def test_profile_entry_structure(report):
    for e in report["profile"]:
        assert set(e) == {"probe", "evidence", "declared", "undeclared", "n_undeclared", "n_declared"}
        assert e["evidence"] == f"svagent/{e['probe']}.py"
        assert e["n_declared"] + e["n_undeclared"] == 8
        assert set(e["declared"]).isdisjoint(e["undeclared"])


def test_profile_sorted_by_declared_asc(report):
    ns = [e["n_declared"] for e in report["profile"]]
    assert ns == sorted(ns)


def test_governance_probe_hits_all(idx):
    # 治理探针 docstring 写满纪律，应 8 条全命中（语义正确，非放水）
    r = ppf.preflight(targets=["self_verification_audit", "terminology_namespace_gate"], idx=idx)
    for e in r["profile"]:
        assert e["n_declared"] == 8, e["probe"]


def test_capability_probe_hits_none(idx):
    # 能力研究探针讲判别机制、不含治理词，0 命中是语义正确的
    r = ppf.preflight(targets=["ai_text_detect"], idx=idx)
    e = r["profile"][0]
    assert e["n_declared"] == 0


# ---- 诚实边界：未声明≠违规 ----
def test_honest_boundary(report):
    b = report["boundary"]
    assert "不是合规体检" in b["profile_not_audit"]
    assert "≠违反" in b["undeclared_not_violation"]
    assert "不进 verdict" in b["not_verdict"]
    assert "不写任何文件" in b["readonly"]
    assert "终裁权在用户" in b["autonomy"]
    assert "coverage_tool" in b  # 负面断言覆盖律：声明工具与覆盖范围


def test_no_violation_language(report):
    # 输出不得出现"违规候选/合规判定"这类误导字段
    assert "candidates" not in report
    assert "with_gaps" not in report
    assert "violation" not in json.dumps(report["counts"])


# ---- 元反馈 ----
def test_principle_coverage_structure(report):
    pc = report["principle_coverage"]
    assert len(pc) == 8
    for g in pc:
        assert set(g) == {"principle", "n_probes_hit", "n_probes", "rarely_exemplified"}
        assert g["n_probes_hit"] + (g["n_probes"] - g["n_probes_hit"]) == g["n_probes"]
        assert isinstance(g["rarely_exemplified"], bool)


def test_rarely_flag_not_forced(report):
    # 本次 8 条原则覆盖均 >25%，rarely_exemplified 应全 False——不为凑发现而放水
    assert all(not g["rarely_exemplified"] for g in report["principle_coverage"])


# ---- 增量 targets 对接 ----
def test_targets_dedup_and_filter(idx):
    r = ppf.preflight(targets=["ai_text_detect", "ai_text_detect", "not_a_real_probe"], idx=idx)
    assert r["counts"]["probes_checked"] == 1  # 去重 + 过滤未知探针
    assert r["profile"][0]["probe"] == "ai_text_detect"


def test_deterministic(idx):
    r1 = ppf.preflight(idx=idx)
    r2 = ppf.preflight(idx=idx)
    assert r1["profile"] == r2["profile"]
    assert r1["principle_coverage"] == r2["principle_coverage"]


# ---- 纯只读无网络 ----
def test_source_readonly_no_network():
    src = (ROOT / "tools" / "principle_preflight.py").read_text(encoding="utf-8")
    for bad in ("urllib", "socket", "requests", "http.client", "subprocess"):
        assert bad not in src
    assert "write_text" not in src  # 不写任何文件（含派生产物）


def test_preflight_no_side_effect(idx, tmp_path, monkeypatch):
    # 调用前后 knowledge_principles.json 字节不变
    kp = ROOT / "knowledge_principles.json"
    before = kp.read_bytes()
    ppf.preflight(idx=idx)
    assert kp.read_bytes() == before


# ---- 守恒（冻结面/三值/六字段）----
def test_frozen_sha_unchanged():
    # 冻结面只读核对：不因新增工具而漂移
    import hashlib
    checks = {
        "kernel": ("life_kernel/kernel.py", "b030e858"),
        "constitution": ("life_kernel/constitution.json", "fe56291b"),
        "authoritative": ("authoritative_state.json", "5f7a2584"),
        "result": ("audit_l3_gap_targeted/result.json", "0f3ccb13"),
    }
    for _name, (rel, prefix) in checks.items():
        sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert sha.startswith(prefix), (rel, sha[:8])


def test_loading_count_22():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22
