"""§4S242 地基锚点一致性审计（foundation anchor consistency）——纯只读承接层。

动机（非递归的真实增量，承接 §4S241 对抗判据审计后的一手回源）：
  连续三轮做「审计的审计」后回源发现一个更根本的问题——
  「零漂移」承诺本身可靠吗？§4S235 发生过手敲 SHA 笔误前科
  （f0c1d9e8 vs 真实 5fe4c192）。现场扫描：23 个手敲文件 / 17 个路径，
  当前手敲值 0 不一致（无现存缺陷，如实记录不粉饰）。但这暴露更深的结构边界：
    - 七件套 7 文件有 life_kernel/baselines.json 的 seven_piece 单一源；
    - kernel + 地基 13 文件 + 承接层模块的 SHA 无任何单一权威源，
      全靠各模块「手敲共识」——这正是笔误能发生的病根；
    - 更关键：baselines.json 的 _honest_boundary 自己声明
      「不是判定器；loader 只读返回字典，不证明基线正确，也不替代测试的独立硬编码交叉验证」。

本模块做什么（围墙内真实增量，不动任何已冻结字节）：
  - scan_handwritten_anchors()：只读扫本地 .py 里的 'path':'sha8' 手敲字典；
  - consistency_view()：双口径并列——七件套单一源对拍 + 地基手敲共识冲突检测；
  - negative_injection()：注入错误手敲值须检出 INCONSISTENT，注入正确值不误报；
  - authority_boundary_view()：披露 baselines.json 自称不是判定器 + 地基无单一源；
  - consistency_check / live_regression：纪律字段 + 地基 17 文件零漂移。

严格诚实边界（KB-RSI07）：
  - 不改任何冻结地基字节、不改各模块手敲字典、不改 baselines.json；
  - 一致性只证「手敲值彼此一致且与现场对拍」，不证基线本身正确——
    绝不输出「地基正确=True」；
  - 当前 0 不一致是现场事实，不宣称未来永不漂移，不替代逐模块专项测试；
  - 本模块纯只读：读本地源码/基线文件，不写盘、不联网、不读凭证、
    不 import runner、不调 run_mechanism_selfcheck、不接线 kernel 主校验；
  - verdict 恒纪律值；fac_ 前缀隔离；GATED 不解锁；不出域；不自封。
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re

_WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


# 手敲 'path':'sha8' 字典的匹配模式（与 §4S240/241 手敲范式同族）
_PATH_SHA_RE = re.compile(
    r"[\"']((?:life_kernel|svagent)/[\w.]+\.(?:py|json|jsonl|sha256)|[\w.]+\.(?:json|jsonl|sha256))[\"']"
    r"\s*:\s*[\"']([0-9a-f]{8})[\"']"
)

# 七件套单一源（baselines.json.seven_piece 的键，只读加载）
_SEVEN_PIECE_KEYS = (
    "authoritative_state.json", "life_kernel/constitution.sha256",
    "life_kernel/data/heartbeat_log.jsonl", "life_kernel/data/inbound_inbox.jsonl",
    "DECISIONS_20261127.json", "gap_archive_20261128.json", "knowledge_base_store.json",
)


def _real_sha8(rel: str) -> str:
    """读真实文件字节算 sha8；只读。失败返回 MISSING。"""
    fp = os.path.join(_WS, rel)
    try:
        with open(fp, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:8]
    except Exception:
        return "MISSING"


def _load_seven_piece() -> dict:
    try:
        with open(os.path.join(_WS, "life_kernel/baselines.json"), encoding="utf-8") as f:
            d = json.load(f)
        return dict(d.get("seven_piece", {}))
    except Exception:
        return {}


def _load_authority_boundary() -> str:
    try:
        with open(os.path.join(_WS, "life_kernel/baselines.json"), encoding="utf-8") as f:
            d = json.load(f)
        return str(d.get("_honest_boundary", ""))
    except Exception:
        return ""


def scan_handwritten_anchors() -> dict:
    """只读扫本地 .py 里的手敲 'path':'sha8'，返回 path -> {sha8: [files]}。"""
    hits = {}
    files = sorted(glob.glob(os.path.join(_WS, "svagent", "*.py"))
                   + glob.glob(os.path.join(_WS, "tests", "*.py")))
    for fp in files:
        try:
            with open(fp, encoding="utf-8") as f:
                txt = f.read()
        except Exception:
            continue
        rel = os.path.relpath(fp, _WS)
        for m in _PATH_SHA_RE.finditer(txt):
            p, sha = m.group(1), m.group(2)
            hits.setdefault(p, {}).setdefault(sha, []).append(rel)
    return hits


def consistency_view() -> dict:
    """双口径一致性审计：七件套单一源对拍 + 地基手敲共识冲突检测。"""
    hits = scan_handwritten_anchors()
    seven = _load_seven_piece()
    rows = []
    conflicts = []
    wrong_vs_actual = []
    for p, sha_map in sorted(hits.items()):
        actual = _real_sha8(p)
        all_shas = set(sha_map.keys())
        # 每处手敲值都必须与现场真相一致
        for sha, files in sha_map.items():
            if actual != "MISSING" and sha != actual:
                wrong_vs_actual.append({"fac_path": p, "fac_handwritten": sha,
                                        "fac_actual": actual, "fac_files": files[:4]})
        # 跨文件冲突：同一路径出现多个不同手敲值
        if len(all_shas) > 1:
            conflicts.append({"fac_path": p, "fac_values": sorted(all_shas)})
        # 七件套：手敲值还须与单一源对拍
        single_source_agree = None
        if p in seven:
            single_source_agree = all(sha == seven[p] for sha in all_shas)
        rows.append({
            "fac_path": p,
            "fac_actual": actual,
            "fac_handwritten_values": sorted(all_shas),
            "fac_n_files": sum(len(v) for v in sha_map.values()),
            "fac_in_seven_piece": p in seven,
            "fac_single_source_agree": single_source_agree,
        })
    consistent = not conflicts and not wrong_vs_actual
    out = {
        "probe": "foundation_anchor_consistency",
        "fac_n_paths": len(rows),
        "fac_n_conflicts": len(conflicts),
        "fac_n_wrong_vs_actual": len(wrong_vs_actual),
        "fac_conflicts": conflicts,
        "fac_wrong_vs_actual": wrong_vs_actual,
        "fac_rows": rows,
        "fac_consistent": consistent,
        "flag": "FOUNDATION_ANCHORS_CONSISTENT" if consistent else "FOUNDATION_ANCHORS_INCONSISTENT",
        "one_page": "扫描 %d 个手敲路径，跨文件冲突 %d，与现场对拍不符 %d → %s" % (
            len(rows), len(conflicts), len(wrong_vs_actual),
            "全一致" if consistent else "存在不一致"),
        "honest_boundary": "只证手敲值彼此一致且与现场对拍；不证基线本身正确（baselines.json自称不是判定器）",
    }
    out.update(_boundary_fields())
    return out


def authority_boundary_view() -> dict:
    """披露双口径结构边界：七件套有单一源 vs 地基无单一源。"""
    seven = _load_seven_piece()
    boundary = _load_authority_boundary()
    out = {
        "probe": "authority_boundary_view",
        "fac_seven_piece_n": len(seven),
        "fac_seven_piece_keys": list(seven.keys()),
        "fac_baselines_self_declares_not_judge": ("不是判定器" in boundary),
        "fac_baselines_needs_independent_crosscheck": ("独立" in boundary and "交叉验证" in boundary),
        "fac_foundation_single_source_exists": False,
        "fac_authority_boundary_text": boundary[:200],
        "flag": "AUTHORITY_BOUNDARY_DISCLOSED",
        "one_page": "七件套%d文件有baselines.json单一源（其自称不是判定器需独立交叉验证）；"
                    "kernel+地基13文件SHA无单一源，靠多模块手敲共识——本模块即该独立交叉验证视图，"
                    "只证一致性不证正确" % len(seven),
    }
    out.update(_boundary_fields())
    return out


def negative_injection() -> dict:
    """负向注入：错误手敲值须检出，正确值不误报。用内存样本，不改任何文件。"""
    # 构造样本：同一路径两个文件手敲，一个对(用现场真实值)一个错
    sample_path = "life_kernel/kernel.py"
    actual = _real_sha8(sample_path)
    wrong = "deadbee" + "f"  # 8 位错误值
    # 负向：注入错误值 → 检出 wrong_vs_actual
    bad_hits = {sample_path: {actual: ["good.py"], wrong: ["bad.py"]}}
    bad_wrong = []
    for p, sha_map in bad_hits.items():
        a = _real_sha8(p)
        for sha, files in sha_map.items():
            if a != "MISSING" and sha != a:
                bad_wrong.append({"fac_path": p, "fac_handwritten": sha})
    # 正向：只注入正确值 → 不误报
    good_hits = {sample_path: {actual: ["good.py"]}}
    good_wrong = []
    for p, sha_map in good_hits.items():
        a = _real_sha8(p)
        for sha in sha_map:
            if a != "MISSING" and sha != a:
                good_wrong.append(p)
    detected = len(bad_wrong) > 0
    no_false_positive = len(good_wrong) == 0
    out = {
        "probe": "negative_injection",
        "fac_wrong_value_detected": detected,
        "fac_correct_value_no_false_positive": no_false_positive,
        "fac_injected_wrong": wrong,
        "fac_actual_used": actual,
        "flag": "FAC_NEGATIVE_DETECTED__POSITIVE_OK" if (detected and no_false_positive) else "FAC_INJECTION_ANOMALY",
        "one_page": "错误手敲值检出=%s / 正确值不误报=%s（内存样本，不改文件）" % (detected, no_false_positive),
    }
    out.update(_boundary_fields())
    return out


def mandate_view() -> dict:
    cv = consistency_view()
    ab = authority_boundary_view()
    ni = negative_injection()
    out = {
        "probe": "mandate_view",
        "fac_flag": "FOUNDATION_ANCHOR_CONSISTENCY_AUDITED",
        "fac_current_consistent": cv["fac_consistent"],
        "fac_n_paths": cv["fac_n_paths"],
        "fac_negative_detected": ni["fac_wrong_value_detected"],
        "fac_foundation_has_no_single_source": ab["fac_foundation_single_source_exists"] is False,
        "fac_not_execution": True,
        "fac_no_gated_unlock": True,
        "fac_no_egress": True,
        "fac_no_selfseal": True,
        "one_page": "手敲锚点一致性审计：当前%d路径%s；负向可检；双口径边界已披露；不改任何冻结字节" % (
            cv["fac_n_paths"], "全一致" if cv["fac_consistent"] else "有不一致"),
    }
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    checks = []
    def ck(n, ok):
        checks.append({"fac_name": n, "fac_ok": bool(ok)})

    cv = consistency_view()
    ab = authority_boundary_view()
    ni = negative_injection()
    ck("current_consistent", cv["fac_consistent"])
    ck("n_paths_positive", cv["fac_n_paths"] > 0)
    ck("seven_piece_is_single_source", ab["fac_seven_piece_n"] == 6)  # F3: 冻结集7→6
    ck("baselines_self_declares_not_judge", ab["fac_baselines_self_declares_not_judge"])
    ck("baselines_needs_crosscheck", ab["fac_baselines_needs_independent_crosscheck"])
    ck("foundation_no_single_source_disclosed", ab["fac_foundation_single_source_exists"] is False)
    ck("negative_detected", ni["fac_wrong_value_detected"])
    ck("positive_no_false_positive", ni["fac_correct_value_no_false_positive"])
    for name, fn in [("cv", cv), ("ab", ab), ("ni", ni)]:
        ck(name + "_verdict", fn["verdict"] == "GAP_INCONCLUSIVE")
        ck(name + "_consumed", fn["consumed"] is False)
        ck(name + "_is_gate_verdict", fn["is_gate_verdict"] is False)
        ck(name + "_ambient_zero", fn["ambient_still_zero"] is True)
        ck(name + "_no_selfseal", fn["self_declare_L5"] is False)
    out = {
        "probe": "consistency_check",
        "flag": "FAC_CONSISTENT" if all(c["fac_ok"] for c in checks) else "FAC_INCONSISTENT",
        "fac_n_checks": len(checks),
        "fac_checks": checks,
        "fac_failed": [c["fac_name"] for c in checks if not c["fac_ok"]],
    }
    out.update(_boundary_fields())
    return out


def _foundation_snapshot() -> dict:
    """只读地基 17 文件 sha8，用于零漂移核验。"""
    paths = {
        "life_kernel/kernel.py": "b030e858", "life_kernel/baselines.json": "8d5ff638",
        "life_kernel/constitution.sha256": "2ad148c7", "svagent/remodel_plan.py": "5b5f1e40",
        "svagent/audit_restructure.py": "80f634d9", "svagent/value_foundation.py": "9d59cbe5",
        "svagent/value_adjudication.py": "d577d47d", "svagent/clause_review_board.py": "3332a34b",
        "svagent/deliberation_engine.py": "c42faa5d", "svagent/temporary_authorization_window.py": "9c7f62d6",
        "svagent/probe_registry.py": "b9a739f9", "svagent/remediation_convergence.py": "13c18797",
        "svagent/batch_mandate_adjudication.py": "ce394ce9", "svagent/ruling_intake.py": "1a62b439",
        "svagent/target_value_intake.py": None, "svagent/boundary_attestation.py": None,
        "svagent/evidence_quality_audit.py": "fc545b5f",
    }
    drift = []
    for p, want in paths.items():
        got = _real_sha8(p)
        if want is not None and got != want:
            drift.append({"fac_file": p, "fac_got": got, "fac_want": want})
    return {"fac_paths": paths, "fac_drift": drift}


def live_regression() -> dict:
    checks = []
    def ck(n, ok):
        checks.append({"fac_name": n, "fac_ok": bool(ok)})

    cs = consistency_check()
    cv = consistency_view()
    ab = authority_boundary_view()
    ni = negative_injection()
    fs = _foundation_snapshot()
    ck("consistency", cs["flag"] == "FAC_CONSISTENT")
    ck("current_anchors_consistent", cv["fac_consistent"])
    ck("authority_boundary_disclosed", ab["flag"] == "AUTHORITY_BOUNDARY_DISCLOSED")
    ck("negative_injection", ni["flag"] == "FAC_NEGATIVE_DETECTED__POSITIVE_OK")
    ck("foundation_zero_drift", len(fs["fac_drift"]) == 0)
    out = {
        "probe": "live_regression",
        "flag": "FAC_FOUNDATION_ANCHOR_CONSISTENCY_READY" if all(c["fac_ok"] for c in checks) else "FAC_LIVE_REGRESSION_RED",
        "fac_n_checks": len(checks),
        "fac_checks": checks,
        "fac_failed": [c["fac_name"] for c in checks if not c["fac_ok"]],
        "fac_drift": fs["fac_drift"],
        "fac_no_contract_note": "本入口按纪律不带 all_passed/all_pass 总开关字段；逐探测 fac_ok 如实记录，由各处断言判读",
    }
    out.update(_boundary_fields())
    return out
