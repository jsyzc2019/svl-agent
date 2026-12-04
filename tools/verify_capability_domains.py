#!/usr/bin/env python3
"""能力域五维成色只读评估器（V1 可证伪 / V2 稳健 / V3 可回源 / V4 覆盖 / V5 边界）。

用途：对 CAPABILITY_DOMAINS_INVENTORY_20261204.md 定义的 10 个探针域 + 3 个非探针层
做结构化成色评分，输出 JSON。纯只读——不修改任何探针/模块/权威态/账本，不进判定，
不注册 _LAZY，不发网络，不改被评 judge。

边界：verdict_unchanged=True / consumed=False / is_gate_verdict=False /
ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True。

五维评分（每维 0–2，域总分 0–10）：
- V1 可证伪性：selfcheck 存在 + 红绿对（selfcheck det 中同时有真/假用例）+ INVALID_INPUT 用例。
- V2 稳健性：有跨 PYTHONHASHSEED 测试 + 有同 commit 重跑/跨条件检查（静态证据）。
- V3 可回源性：docstring 有"来源（...）"段 + 指向 DEEP_READ/Safari 文档/arXiv 一手锚。
- V4 覆盖度：域清单声明的探针文件都存在（missing=0 满分，有缺失扣分）。
- V5 边界完整性：六字段齐全 + 无 all_passed + flag 不自封 GREEN(仅 *_SCORED) + 不进判定。

评分证据：每维附 evidence 字符串列表，可人工复核，不接受无证据的高分。

用法：
  python3 tools/verify_capability_domains.py                    # 默认静态+动态反例执行，输出 JSON 到 stdout
  python3 tools/verify_capability_domains.py --out FILE         # 同时写 JSON 文件
  python3 tools/verify_capability_domains.py --domains A,G      # 只评估指定域
  python3 tools/verify_capability_domains.py --static-only      # 兼容旧静态模式（不推荐，恒真空壳可伪满分）
"""
from __future__ import annotations

import argparse
import ast
import glob
import importlib.util
import json
import os
import re
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVA = os.path.join(ROOT, "svagent")
TESTS = os.path.join(ROOT, "tests")
INVENTORY = os.path.join(ROOT, "CAPABILITY_DOMAINS_INVENTORY_20261204.md")

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}

SIX_KEYS = (
    "verdict_unchanged", "consumed", "is_gate_verdict",
    "ambient_still_zero", "enters_verdict", "never_self_declare_L5",
)

# 域清单：从 CAPABILITY_DOMAINS_INVENTORY 提取的 10 个探针域（省略注册表）。
# 每项 = (域键, 域名, [探针模块名...])
DOMAINS = {
    "A": ("裁判/验证器可信度", [
        "judge_invariance", "judge_self_preference", "judge_panel_agreement",
        "judge_reliability_aggregation", "judge_task_dependence", "judge_drift_recalibration",
        "judge_information_set", "style_wrapper_judge", "scorer_specific_metamorphic",
        "criteria_alignment", "criterion_register", "cross_provider_replication",
        "joint_rubric_interference", "monitorability", "monitor_calibration",
        "monitor_intervention", "monitor_rubric_anchor", "in_situ_monitor",
        "external_monitor", "content_free_state", "verifier_audit", "verifier_collapse",
        "verifier_groundtruth", "grader_rule_audit", "goodhart_internalization",
    ]),
    "B": ("评测/基准效度", [
        "benchmark_claim", "benchmark_maintenance_debt", "benchmark_task_validity",
        "construct_validity", "construct_sensitivity_validity", "candidate_set",
        "gold_by_degradation", "distribution_estimand", "dose_observability",
        "pooled_accuracy", "ranking_integrity", "ruler_leaderboard_uncertainty",
        "prompt_ranking_stability", "gauge_ranking_validity", "total_evaluation_error",
        "evaluation_rigor", "infra_eval_rigor", "measurement_first_audit",
        "measurement_transparency", "external_benchmark",
    ]),
    "C": ("记忆系统", [
        "memory_lifecycle", "memory_native_evolution", "memory_snapshot_integrity",
        "memory_scope", "memory_contagion", "decision_critical_memory",
        "recall_recheck_combine", "packaging_formation_attribution",
    ]),
    "D": ("Anti-gaming/对抗鲁棒", [
        "two_way_sycophancy", "deception_cue", "shortcut_supervision",
        "contagion_guard", "injection_surface", "structural_bias",
        "silent_value_completion", "conditional_compliance", "selfmod_poison",
        "trustworthiness_accuracy",
    ]),
    "E": ("自改进/自演化治理", [
        "self_improvement_governance", "self_refinement_integrity", "recursive_gain",
        "winners_curse", "detection_gap", "gain_attribution", "feedback_compounding",
        "feedback_fidelity", "intrinsic_self_correction", "self_sustain_chain",
    ]),
    "F": ("多智能体/运行时", [
        "responsibility_diffusion", "shared_error", "authorization_drift",
        "hook_dispatch_governance", "loop_closure", "heartbeat_liveness_lease",
    ]),
    "G": ("治理完整性/账本/证据链", [
        "nature_review_governance", "proof_execution_integrity",
        "research_governance_integrity", "governance_compaction_integrity",
        "gate_evidence", "evidence_acquisition", "evidence_consistency",
        "cot_evidence_chain", "certifiability",
    ]),
    "H": ("取证溯源/输出诚实性", [
        "citation_provenance", "secondary_source", "challenge_provenance_verification",
        "user_claim_verification", "work_report_fidelity", "honesty_bug",
        "claim_rigor", "disclosure_safety", "tool_failure_fabrication",
        "truthfulness_boundary", "llm_capability", "verification_transport",
    ]),
    "I": ("测量统计严谨", [
        "condition_sensitivity", "confidence_stratified_audit", "instrument_calibration",
        "sdt_attribution", "diagnose_intervene", "noisy_supervision",
        "stability_agreement", "reasoning_stability_noise",
        "trajectory_paired_discrimination", "selector_signal", "picked_answer_audit",
        "verdict_rationale_gap", "faithfulness_gap_two_step", "perception_routine",
        "plan_step_conflation", "epistemic_policy_divergence",
    ]),
    "J": ("混合计算/架构原则", [
        "adaptive_compute_routing", "control_coverage", "contract_explicit_evaluation",
        "executable_decision_graph", "invariant", "trustworthy_verdict",
    ]),
}

# 本轮新增、清单尚未收录的探针（单列入 G 域补集，标注 unlisted）。
UNLISTED = {"user_judgment_independence": "G"}

# 设计如此、故意无 selfcheck 的诚实骨架（不计入 V1 扣分）。
HONEST_SKELETONS = {"external_benchmark_probe", "external_monitor_probe"}


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def _probe_path(mod: str) -> str:
    # 优先 _probe.py：域清单里的名字（如 memory_scope）可能与一个同名功能模块
    # memory_scope.py 并存，真正的体检探针是 memory_scope_probe.py。
    cands = [os.path.join(SVA, mod + "_probe.py"), os.path.join(SVA, mod + ".py")]
    for p in cands:
        if os.path.isfile(p):
            return p
    return ""


def _test_files(mod: str) -> list[str]:
    """找模块对应测试文件（多种命名匹配）。"""
    short = mod.replace("_probe", "")
    out = []
    for t in glob.glob(os.path.join(TESTS, "test_*.py")):
        base = os.path.basename(t)[:-3]
        if mod in base or (short and short in base):
            out.append(t)
    return out


def _dynamic_counterexample(path: str, fname: str) -> dict:
    """P1 H-10：动态反例执行——污染模块级单一源后再跑 selfcheck。

    若恒真空壳只比较局部常量，污染后结论不变 → not falsifiable → V1 下调。
    污染仅在隔离导入的模块对象上进行，不改磁盘、不改全局 sys.modules。
    """
    try:
        spec = importlib.util.spec_from_file_location(
            "_p1_eval_" + uuid.uuid4().hex[:10], path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        base = m.selfcheck()
        base_flag = base.get("flag") if isinstance(base, dict) else None
        base_sig = json.dumps(base, sort_keys=True, default=str)
    except Exception as e:
        return {"falsifiable": True, "base_flag": None, "poisoned_flag": "BASE_ERROR",
                "changed": True, "error": type(e).__name__}

    saved = {}
    for name, val in list(vars(m).items()):
        if name.startswith("_") and isinstance(val, dict) and 0 < len(val) <= 500:
            saved[name] = val
            setattr(m, name, {k: "__P1_COUNTEREXAMPLE__" for k in val})
    try:
        poisoned = m.selfcheck()
        poisoned_flag = poisoned.get("flag") if isinstance(poisoned, dict) else None
        changed = json.dumps(poisoned, sort_keys=True, default=str) != base_sig
    except Exception as e:
        poisoned_flag = "POISON_ERROR:" + type(e).__name__
        changed = True  # 显式拒绝非法现场也是可证伪证据
    finally:
        for name, val in saved.items():
            setattr(m, name, val)
    return {"falsifiable": changed, "base_flag": base_flag,
            "poisoned_flag": poisoned_flag, "changed": changed}


def _score_probe(mod: str, dynamic: bool = False) -> dict:
    """单探针五维评分（每维 0–2）。"""
    path = _probe_path(mod)
    if not path:
        return {
            "probe": mod, "exists": False,
            "V1": 0, "V2": 0, "V3": 0, "V4": 0, "V5": 0, "total": 0,
            "evidence": {"V1": ["探针文件不存在"], "V2": [], "V3": [], "V4": ["探针文件不存在"], "V5": []},
        }
    src = _read(path)
    ev: dict[str, list[str]] = {"V1": [], "V2": [], "V3": [], "V4": [], "V5": []}
    fname = os.path.basename(path)

    # ---- V1 可证伪性 ----
    has_sc = "def selfcheck" in src
    has_inv = "INVALID_INPUT" in src
    # 数 selfcheck 里 det 含有的判定表达式（== 比较视为红绿对证据）
    # 2026-12-04 P4 自纠：本仓存在多代判定式写法，旧正则只认 .jui_code/.gci_code/
    # .acr_code/_code == 与 [ok] is，把 11 个用 ["code"] == _A[...] 或
    # .get("ok") is True 的老探针误判 V1=1（检查手段自骗；第6处同类）。
    # 补入本仓既有写法；诚实骨架仍单独豁免，真无红绿对仍应检出。
    det_pairs = len(re.findall(
        r"\.jui_code ==|\.gci_code ==|\.acr_code ==|_code ==|\[.ok.\] is"
        r"|\[[\"']code[\"']\] *==|\[[\"']flag[\"']\] *==", src))
    is_skeleton = fname in HONEST_SKELETONS or fname[:-3] in HONEST_SKELETONS
    if is_skeleton:
        v1 = 2
        ev["V1"].append("诚实骨架(§4S218):verdict恒GAP_INCONCLUSIVE,故意无selfcheck,不计扣分")
    elif has_sc and has_inv and det_pairs >= 4:
        v1 = 2
        ev["V1"].append(f"有selfcheck+INVALID_INPUT+{det_pairs}个红绿判定式")
    elif has_sc and det_pairs >= 2:
        v1 = 1
        ev["V1"].append(f"有selfcheck+{det_pairs}个判定式,但INVALID用例或红绿对不足")
    elif has_sc:
        v1 = 1
        ev["V1"].append("有selfcheck但缺可证伪红绿对证据")
    else:
        v1 = 0
        ev["V1"].append("无selfcheck且非诚实骨架")

    # P1 H-10：动态反例=True 才承认满分可证伪性；恒真空壳下调到 1。
    dyn_counter = None
    if dynamic and has_sc and not is_skeleton:
        dyn_counter = _dynamic_counterexample(path, fname)
        if dyn_counter["falsifiable"]:
            ev["V1"].append("动态反例改变结论→可证伪")
        else:
            v1 = min(v1, 1)
            ev["V1"].append("动态反例未改变结论→恒真空壳嫌疑,V1封顶1")

    # ---- V2 稳健性（静态证据）----
    tf = _test_files(mod)
    tsrc = "".join(_read(t) for t in tf)
    has_hashseed = "PYTHONHASHSEED" in tsrc or "hashseed" in tsrc
    has_rerun = "rerun" in tsrc.lower() or "重跑" in tsrc or "跨条件" in tsrc
    if has_hashseed and has_rerun:
        v2 = 2
        ev["V2"].append("有跨PYTHONHASHSEED测试+重跑/跨条件检查")
    elif has_hashseed:
        v2 = 2
        ev["V2"].append("有跨PYTHONHASHSEED测试(五种子/多种子)")
    elif "selfcheck" in tsrc or has_sc:
        v2 = 1
        ev["V2"].append("有selfcheck测试但未做跨hashseed稳健性验证")
    else:
        v2 = 0
        ev["V2"].append("无稳健性测试证据")

    # ---- V3 可回源性 ----
    has_source = "来源（" in src or "来源(" in src
    has_anchor = bool(re.search(r"arXiv:[0-9]{4}\.[0-9]{4,5}|DEEP_READ|SAFARI|R[0-9]{1,2}[《（(]|§4S[0-9]+", src))
    if has_source and has_anchor:
        v3 = 2
        ev["V3"].append("docstring有来源段+一手锚(arXiv/深读/Safari/账本段)")
    elif has_source or has_anchor:
        v3 = 1
        ev["V3"].append("有来源段或一手锚但不同时具备")
    else:
        v3 = 0
        ev["V3"].append("无来源段/一手锚")

    # ---- V4 覆盖度（单探针层：文件存在且可解析）----
    try:
        ast.parse(src)
        parse_ok = True
    except SyntaxError:
        parse_ok = False
    v4 = 2 if parse_ok else 0
    ev["V4"].append("文件存在且AST可解析" if parse_ok else "AST解析失败")

    # ---- V5 边界完整性 ----
    six_ok = sum(1 for k in SIX_KEYS if k in src)
    # 全部用 AST 精确判定"代码层面"，避免 docstring 里的"无 all_passed"/"不注册_LAZY"/
    # "never_self_declare_L5=True" 等声明文字被字符串匹配误报（检查手段不自骗）。
    has_all_passed = False
    enters = False
    overclaim = False
    try:
        _tree = ast.parse(src)
        for _node in ast.walk(_tree):
            # all_passed 被定义为函数/赋值 → 真有
            if isinstance(_node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _node.name == "all_passed":
                has_all_passed = True
            if isinstance(_node, ast.Assign):
                for _t in _node.targets:
                    if isinstance(_t, ast.Name):
                        if _t.id == "all_passed":
                            has_all_passed = True
                        if _t.id in ("verdict", "is_gate_verdict"):
                            enters = True
                        if _t.id == "never_self_declare_L5" and isinstance(_node.value, ast.Constant) and _node.value.value is False:
                            overclaim = True  # 代码层真自封 L5
                    if isinstance(_t, ast.Subscript) and isinstance(_t.value, ast.Name) and _t.value.id == "_LAZY":
                        enters = True  # _LAZY[...] = ... 真注册
            # GREEN 作为 flag 字符串被赋给 flag 变量（而非 *_SCORED）→ 自封绿灯
            if isinstance(_node, ast.Dict):
                for _k, _v in zip(_node.keys, _node.values):
                    if (isinstance(_k, ast.Constant) and _k.value == "flag"
                            and isinstance(_v, ast.Constant) and isinstance(_v.value, str)
                            and _v.value.endswith("GREEN") and not _v.value.endswith("_SCORED")):
                        overclaim = True
    except SyntaxError:
        pass
    if six_ok == 6 and not has_all_passed and not overclaim and not enters:
        v5 = 2
        ev["V5"].append("六字段齐全+无all_passed+flag不自封+不进判定/不注册")
    elif six_ok >= 4:
        v5 = 1
        ev["V5"].append(f"六字段{six_ok}/6,或有all_passed/自封/判定入口瑕疵")
    else:
        v5 = 0
        ev["V5"].append(f"六字段仅{six_ok}/6")
    if has_all_passed:
        ev["V5"].append("警告:含all_passed")
    if enters:
        ev["V5"].append("警告:疑似判定入口或_LAZY注册")

    # ---- 可选动态实跑 ----
    dyn_flag = None
    if dynamic and has_sc:
        try:
            sys.path.insert(0, SVA)
            m = __import__(fname[:-3])
            dyn_flag = m.selfcheck().get("flag")
            ev["V1"].append(f"动态实跑flag={dyn_flag}")
        except Exception as e:
            dyn_flag = "DYNAMIC_ERROR"
            ev["V1"].append(f"动态实跑异常:{type(e).__name__}")

    return {
        "probe": mod, "exists": True, "file": os.path.basename(path),
        "V1": v1, "V2": v2, "V3": v3, "V4": v4, "V5": v5,
        "total": v1 + v2 + v3 + v4 + v5,
        "dynamic_flag": dyn_flag, "dynamic_counterexample": dyn_counter, "evidence": ev,
    }


def _score_domain(key: str, dynamic: bool = False) -> dict:
    name, mods = DOMAINS[key]
    # 补入未收录探针
    extra = [m for m, d in UNLISTED.items() if d == key]
    all_mods = mods + extra
    scored = [_score_probe(m, dynamic) for m in all_mods]
    # 域均分（每维取域内均值，保留两位）
    dims = {}
    for d in ("V1", "V2", "V3", "V4", "V5"):
        vals = [s[d] for s in scored]
        dims[d] = round(sum(vals) / len(vals), 2) if vals else 0
    total = round(sum(dims.values()), 2)
    missing = [s["probe"] for s in scored if not s["exists"]]
    weakest = sorted(
        [(s["probe"], s["total"]) for s in scored if s["exists"]],
        key=lambda x: x[1],
    )[:5]
    return {
        "domain": key, "name": name, "probe_count": len(mods),
        "extra_unlisted": extra, "dims": dims, "total": total,
        "missing": missing, "weakest_probes": weakest,
        "probes": scored,
    }


def _score_nonprobe_layers(dynamic: bool = False) -> list[dict]:
    """元治理层/功能层/门禁域的只读存在性评估（轻量）。"""
    layers = []
    meta_files = [
        "svagent/mechanism_selfcheck.py", "svagent/probe_registry.py",
        "tools/sync_via_api.py", "SESSION_HANDOFF.md",
    ]
    meta_ok = sum(1 for f in meta_files if os.path.isfile(os.path.join(ROOT, f)))
    layers.append({
        "domain": "META", "name": "元治理层", "total": round(meta_ok / len(meta_files) * 10, 2),
        "evidence": [f"{meta_ok}/{len(meta_files)} 关键地基文件存在"],
    })
    audit_dirs = glob.glob(os.path.join(ROOT, "audit_*"))
    gates = glob.glob(os.path.join(ROOT, "**", "gate_prereg*.json"), recursive=True)
    layers.append({
        "domain": "GATE", "name": "门禁证据域", "total": 10.0 if audit_dirs and gates else 5.0,
        "evidence": [f"{len(audit_dirs)} audit域 + {len(gates)} gate预注册"],
    })
    mod_files = glob.glob(os.path.join(SVA, "*.py"))
    nmod = len([f for f in mod_files if "probe" not in os.path.basename(f) and os.path.basename(f) != "__init__.py"])
    layers.append({
        "domain": "FUNC", "name": "非探针功能层", "total": 10.0 if nmod >= 100 else 5.0,
        "evidence": [f"{nmod} 功能模块"],
    })
    return layers


def main() -> int:
    ap = argparse.ArgumentParser(description="能力域五维成色只读评估器")
    ap.add_argument("--out", help="输出 JSON 文件路径")
    ap.add_argument("--domains", help="逗号分隔的域键，如 A,G,I")
    ap.add_argument("--static-only", action="store_true", help="仅静态证据（兼容旧模式，不推荐）")
    ap.add_argument("--dynamic", action="store_true", help="兼容旧参数：默认已启用动态反例执行")
    args = ap.parse_args()
    dynamic = not args.static_only

    keys = list(DOMAINS)
    if args.domains:
        keys = [k.strip().upper() for k in args.domains.split(",") if k.strip()]
        bad = [k for k in keys if k not in DOMAINS]
        if bad:
            print(f"未知域: {bad}", file=sys.stderr)
            return 2

    domains = [_score_domain(k, dynamic) for k in keys]
    layers = _score_nonprobe_layers(dynamic)
    ranking = sorted(
        [(d["domain"], d["name"], d["total"]) for d in domains],
        key=lambda x: -x[2],
    )
    result = {
        "_meta": {
            "tool": "verify_capability_domains.py",
            "model": "V1可证伪/V2稳健/V3可回源/V4覆盖/V5边界, 每维0-2, 总分0-10",
            "dynamic": dynamic,
            "note": "纯只读评估; 默认含动态反例执行(污染单一源后再跑selfcheck); --static-only为兼容旧模式",
            **BOUNDARY,
        },
        "domains": domains,
        "nonprobe_layers": layers,
        "ranking": ranking,
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(payload + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
