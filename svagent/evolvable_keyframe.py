"""§4S252 Evolvable Keyframe View —— 借鉴 ME-Brain 机制的可回源只读承接层。

一手来源：
  - arXiv:2609.24271v2《ME-Brain-1.0: Memory, Cognition and Action for Evolving
    Embodied Intelligence》§4 Evolvable Memory / §5 Cognitive Core / §6 Focus-VLWA
  - ME-Brain-RSI 博客《面向具身智能体自我进化的双 Harness 框架》

借鉴的实现级机制（非文本对照表）：
  1. 分层状态信号：只在"系统状态层"信号变化时才算显著——对应论文"关节>1°
     或夹爪位移>5mm 才保留关键帧"的稀疏重采样；静止块沿用前帧。
  2. provenance links：每个关键帧保留回源指针（原始块行号 + 该块声明的 SHA），
     对应论文中/长期记忆节点保留到细粒度底层证据的指针。
  3. 分层视图：原始密集层(242) → 状态关键帧层(22) → 里程碑层，对应短/中/长期记忆。
  4. 两时间尺度：账本文本变化(短期) vs 系统状态跃迁(长期)，对应 RSI 双 Harness
     的"运行内观测反馈 vs 执行后证据回流"。

纪律：纯只读、不写盘、不联网、不读凭证、不 import runner、不调 run_mechanism_selfcheck。
verdict=GAP_INCONCLUSIVE、ambient=0、consumed=False、is_gate_verdict=False、不自封 L5。
机制借鉴非独立验证，只证账本文本内部状态自洽，不证测试真跑过/不证基线正确。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_WS = str(Path(__file__).resolve().parent.parent)
_LEDGER = "SESSION_HANDOFF.md"

# 里程碑标签（系统状态层确定性信号，非易变文本数字）
_MILESTONE_RE = re.compile(
    r"\b(CAV_VIEW|PCC|PUSH_[A-Z]+|CK_READ|START_HERE(?:_MD)?|"
    r"boundary_attestation|evidence_quality_audit|adversarial_criteria_audit|"
    r"foundation_anchor_consistency|proof_claim_comparator|compounding_archive_view|"
    r"target_value_intake|GATED_UNTOUCHED|LIVE_SELFCHECK_GREEN)\b"
)
# 纪律标志（RSI 双 Harness 冻结纪律）
_DISCIPLINE_RE = re.compile(
    r"(不解锁GATED|零出域|不自封|删仓否决权|token[^。\n]{0,8}不外泄)"
)
# 守恒计数信号（系统状态层，格式容错）
# 负向排除箭头语法：落账描述常用 "total88->89/no_contract32->33" 表示"前后变化"，
# 那是元描述而非状态陈述，不得当作新状态值（§4S252 self-bite：污染出 ('88','32')）。
_CONSERV_RE = re.compile(
    r"total\s*=?\s*(\d+)\b(?!\s*->)[^\n]{0,40}no_contract\s*=?\s*(\d+)\b(?!\s*->)"
)
_BLIND_RE = re.compile(r"盲区\s*(\d+)/(\d+)/(\d+)")
_BLOCK_RE = re.compile(r"<!--\s*(§4S\d+)\b(.*?)-->", re.S)
_SHA8_RE = re.compile(r"\b[0-9a-f]{8}\b")


def _ekf_boundary_fields() -> dict:
    """纪律边界字段——恒为纪律值，不进判定、不自封。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class EkfFrame:
    """一个状态关键帧：携带状态快照 + provenance 回源指针。"""

    ekf_index: int          # 关键帧序号
    ekf_block_index: int    # 原始块下标
    ekf_node_id: str        # §4Sxxxx
    ekf_source_line: int    # 原始块在账本的行号（provenance）
    ekf_sha: str            # 该块声明的 SHA8（provenance），无则空串
    ekf_state: tuple        # 累积系统状态快照（排序 kv 元组）


def _ekf_state_signal(body: str) -> dict:
    """抽取系统状态层确定性信号；无信号返回空（静止帧，沿用前态）。"""
    sig: dict = {}
    m = _CONSERV_RE.search(body)
    if m:
        sig["conserv"] = (int(m.group(1)), int(m.group(2)))
    m = _BLIND_RE.search(body)
    if m:
        sig["blind"] = tuple(int(x) for x in m.groups())
    ms = _MILESTONE_RE.findall(body)
    if ms:
        sig["milestone"] = tuple(sorted(set(ms)))
    if _DISCIPLINE_RE.search(body):
        sig["discipline"] = True
    return sig


def _ekf_parse_blocks(ledger_text: str):
    """解析正式注释式块，返回 [(node_id, body, start_line)]；行号用于 provenance。"""
    out = []
    for m in _BLOCK_RE.finditer(ledger_text):
        start_line = ledger_text.count("\n", 0, m.start()) + 1
        out.append((m.group(1), m.group(2), start_line))
    return out


def _ekf_rebuild(ledger_text: str):
    """核心：从账本重建分层关键帧视图。返回 (frames, info)。"""
    blocks = _ekf_parse_blocks(ledger_text)
    cum: dict = {}
    frames = []
    prev_state = None
    for i, (node_id, body, line) in enumerate(blocks):
        sig = _ekf_state_signal(body)
        for k, v in sig.items():
            cum[k] = v
        state = tuple(sorted(cum.items()))
        if prev_state is None or state != prev_state:
            shas = _SHA8_RE.findall(body)
            frames.append(EkfFrame(
                ekf_index=len(frames),
                ekf_block_index=i,
                ekf_node_id=node_id,
                ekf_source_line=line,
                ekf_sha=shas[0] if shas else "",
                ekf_state=state,
            ))
            prev_state = state
    info = {
        "ekf_total_blocks": len(blocks),
        "ekf_frame_count": len(frames),
        "ekf_compression": round(len(frames) / len(blocks), 4) if blocks else 0.0,
        "ekf_node_ids": tuple(b[0] for b in blocks),
        "ekf_frame_node_ids": tuple(f.ekf_node_id for f in frames),
    }
    return frames, info, blocks


def _ekf_load():
    return _ekf_rebuild(Path(_WS, _LEDGER).read_text(encoding="utf-8"))


def current_view() -> dict:
    """当前账本的关键帧视图（只读）。"""
    frames, info, blocks = _ekf_load()
    # 守恒跃迁序列（从关键帧状态中取）
    cons_vals = []
    for f in frames:
        d = dict(f.ekf_state)
        if "conserv" in d:
            cons_vals.append((f.ekf_node_id, d["conserv"]))
    seen, prev = [], None
    for node, val in cons_vals:
        if val != prev:
            seen.append([node, list(val)])
            prev = val
    out = {
        "ekf_flag": "EKF_VIEW_READY",
        "ekf_total_blocks": info["ekf_total_blocks"],
        "ekf_frame_count": info["ekf_frame_count"],
        "ekf_compression": info["ekf_compression"],
        "ekf_conservation_transitions": seen,
        "ekf_frame_nodes": list(info["ekf_frame_node_ids"]),
        "ekf_last_frame": frames[-1].ekf_node_id if frames else "",
    }
    out.update(_ekf_boundary_fields())
    return out


def provenance_check() -> dict:
    """回源校验：关键帧的行号指向原始块起始行(含节点ID)，SHA 在整块 body 内。

    注意：账本块是跨行的 HTML 注释，SHA8 常出现在块体后续行而非起始行。
    回源语义是"指向该块"，故 node_id 在起始行校验、SHA 在整块 body 校验——
    这是判据精准化（初版只在单行找 SHA 导致误报 8 帧，属 self-bite）。
    """
    frames, info, blocks = _ekf_load()
    lines = Path(_WS, _LEDGER).read_text(encoding="utf-8").splitlines()
    bad = []
    ok = 0
    for f in frames:
        if not (1 <= f.ekf_source_line <= len(lines)):
            bad.append((f.ekf_node_id, "line_oob")); continue
        line = lines[f.ekf_source_line - 1]
        if f.ekf_node_id not in line:
            bad.append((f.ekf_node_id, "node_mismatch")); continue
        # SHA 在整块 body 内校验（跨行块）
        bi = f.ekf_block_index
        body = blocks[bi][1] if 0 <= bi < len(blocks) else ""
        if f.ekf_sha and f.ekf_sha not in body:
            bad.append((f.ekf_node_id, "sha_mismatch")); continue
        ok += 1
    return {
        "ekf_flag": "EKF_PROVENANCE_OK" if not bad else "EKF_PROVENANCE_FAIL",
        "ekf_provenance_ok": ok,
        "ekf_provenance_bad": bad,
    }


def evidence_density_scan() -> dict:
    """检出证据密度异常块（块体过短，对应论文'信息密度不足'）。"""
    _, _, blocks = _ekf_load()
    sparse = [(node, len(body.strip())) for node, body, _ in blocks
              if len(body.strip()) < 120]
    return {
        "ekf_flag": "EKF_DENSITY_SCAN_OK",
        "ekf_sparse_blocks": [(n, ln) for n, ln in sparse],
        "ekf_sparse_count": len(sparse),
    }


def falsifiable_value_check() -> dict:
    """价值主张可证伪校验：稀疏性/覆盖性/静止不误保留/provenance/密度。"""
    frames, info, _ = _ekf_load()
    cv = current_view()
    prov = provenance_check()
    dens = evidence_density_scan()

    # (1) 稀疏性压缩比 < 0.3
    sparse_ok = 0 < info["ekf_compression"] < 0.3
    # (2) 覆盖性（判据强化，§4S252 self-bite 后修正）：
    #     历史 9 跃迁必须是新序列的连续前缀——append-only 落账可追加新跃迁，
    #     但历史跃迁一个都不能丢、不能改序。比硬编码"恰好9个"更强：
    #     既保留历史不可丢的硬约束，又不会因合法落账追加而误报 FALSIFIED。
    trans = cv["ekf_conservation_transitions"]
    historical = [
        [77, 21], [78, 22], [79, 23], [80, 24], [81, 25],
        [82, 26], [83, 27], [84, 28], [85, 29],
    ]
    actual = [t[1] for t in trans]
    cover_ok = len(actual) >= len(historical) and actual[:len(historical)] == historical
    # (3) 静止块不误保留：帧数远小于块数（已由稀疏性保证，这里单列硬断言）
    no_stationary_ok = info["ekf_frame_count"] < info["ekf_total_blocks"]
    # (4) provenance 可回源
    prov_ok = prov["ekf_flag"] == "EKF_PROVENANCE_OK"
    # (5) 证据密度异常可检出（至少检出 §4S251）
    density_ok = any(n == "§4S251" for n, _ in dens["ekf_sparse_blocks"])

    matches = {
        "sparse_compression": sparse_ok,
        "conservation_coverage": cover_ok,
        "no_stationary_kept": no_stationary_ok,
        "provenance_retraceable": prov_ok,
        "density_anomaly_detected": density_ok,
    }
    all_ok = all(matches.values())
    out = {
        "ekf_flag": "EKF_VALUE_CONFIRMED" if all_ok else "EKF_VALUE_FALSIFIED",
        "ekf_matches": matches,
        "ekf_compression": info["ekf_compression"],
        "ekf_transitions": len(trans),
        "ekf_sparse_detected": dens["ekf_sparse_count"],
    }
    out.update(_ekf_boundary_fields())
    return out


def negative_injection() -> dict:
    """负向自咬：假跃迁检出、静止块不产帧、provenance 篡改检出。"""
    checks = []

    def ck(n, ok):
        checks.append({"ekf_name": n, "ekf_ok": bool(ok)})

    base = (
        "<!-- §4S1 初始 total=77 no_contract=21 承接§4S0 -->\n"
        "<!-- §4S2 静止块无状态信号 -->\n"
        "<!-- §4S3 total=78 no_contract=22 里程碑CLEAN_OK -->\n"
    )
    frames, info, _ = _ekf_rebuild(base)
    # 静止块不产生新帧：3块应只有2帧(§4S1, §4S3)
    ck("stationary_not_kept", info["ekf_frame_count"] == 2
       and [f.ekf_node_id for f in frames] == ["§4S1", "§4S3"])
    # 假跃迁检出：把静止块改成有状态跃迁，帧数应变3
    injected = base.replace("静止块无状态信号", "total=79 no_contract=23 GATED_UNTOUCHED")
    _, info2, _ = _ekf_rebuild(injected)
    ck("fake_transition_detected", info2["ekf_frame_count"] == 3)
    # provenance 篡改检出：行号指向空行/不存在行必须判 fail
    good_frames, _, _ = _ekf_rebuild(base)
    from dataclasses import replace
    tampered = [replace(good_frames[0], ekf_source_line=9999)]
    lines = base.splitlines()
    bad = 0
    for f in tampered:
        if not (1 <= f.ekf_source_line <= len(lines)) or f.ekf_node_id not in lines[f.ekf_source_line - 1]:
            bad += 1
    ck("provenance_tamper_detected", bad == 1)
    # 信号不依赖易变文本：纯数字变化但无系统信号不产帧
    num_only = (
        "<!-- §4S1 报告输出 2770 passed sha8=abcdef12 -->\n"
        "<!-- §4S2 报告输出 2796 passed sha8=12345678 -->\n"
    )
    _, info3, _ = _ekf_rebuild(num_only)
    ck("volatile_text_not_signal", info3["ekf_frame_count"] == 1)

    failed = [c["ekf_name"] for c in checks if not c["ekf_ok"]]
    out = {
        "ekf_flag": "EKF_NEGATIVE_DETECTED__POSITIVE_OK" if not failed else "EKF_NEGATIVE_FAIL",
        "ekf_checks": checks,
        "ekf_failed": failed,
    }
    out.update(_ekf_boundary_fields())
    return out


def positive_control() -> dict:
    """已知一致样本：关键帧视图必须工作（不误报）。"""
    frames, info, _ = _ekf_rebuild(
        "<!-- §4S1 total=77 no_contract=21 -->\n<!-- §4S2 静止 -->\n"
    )
    return {
        "ekf_flag": "EKF_POSITIVE_OK" if info["ekf_frame_count"] == 1 else "EKF_POSITIVE_FAIL",
        "ekf_frame_count": info["ekf_frame_count"],
    }


def live_regression() -> dict:
    checks = []

    def ck(n, ok):
        checks.append({"ekf_name": n, "ekf_ok": bool(ok)})

    cv = current_view()
    fv = falsifiable_value_check()
    ni = negative_injection()
    pc = positive_control()
    prov = provenance_check()

    ck("view_ready", cv["ekf_flag"] == "EKF_VIEW_READY")
    ck("compression_sparse", 0 < cv["ekf_compression"] < 0.3)
    ck("value_confirmed", fv["ekf_flag"] == "EKF_VALUE_CONFIRMED")
    ck("all_five_matches", all(fv["ekf_matches"].values()))
    ck("negative_selfbite", ni["ekf_flag"] == "EKF_NEGATIVE_DETECTED__POSITIVE_OK")
    ck("positive_control", pc["ekf_flag"] == "EKF_POSITIVE_OK")
    ck("provenance_ok", prov["ekf_flag"] == "EKF_PROVENANCE_OK")
    ck("no_all_passed", "all_passed" not in cv and "all_pass" not in cv)

    failed = [c["ekf_name"] for c in checks if not c["ekf_ok"]]
    flag = "EKF_GREEN" if not failed else "EKF_RED"
    out = {
        "ekf_flag": flag,
        "ekf_n_checks": len(checks),
        "ekf_checks": checks,
        "ekf_failed": failed,
    }
    out.update(_ekf_boundary_fields())
    return out
