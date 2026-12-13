""" 人脑深夜清理恢复机制 → 本仓"夜间巩固轨道"只读体检探针（SCG）。

机制出处（详见 SAFARI_SLEEP_CONSOLIDATION_20261212.md + audit_sleep_consolidation_20261212/）：
- Xie et al. 2013 Science（glymphatic）：睡眠时细胞间隙 +60%，脑脊液对流冲走 β-淀粉样蛋白；
  清醒时去甲肾上腺素使间隙缩小、冲刷被抑制 → 离线维护与清醒决策物理隔离。
- Norimoto et al. 2018 Science（SWR 尖波涟漪）：慢波期 sharp-wave ripple 触发长时程抑郁，
  下调净突触权重、精炼记忆印迹、消除近期无关神经活动。
- Frank 2019 / Tononi&Cirelli SHY：睡眠全局下调突触权重（突触稳态），像磁盘碎片整理防饱和；
  active forgetting 主动清理无关记忆保信号噪声比。
共同精髓：离线、周期性、与在线决策隔离的维护态 —— 与本仓红线（判定路径冻结）天然同构。

病根（现场一手抽取 2026-12-12）：393 个 svagent 模块中 250 个定义了 selfcheck/live 判据，
但 run_mechanism_selfcheck 只真跑注册进 _LAZY 的 100 个 live_regression；其余判据契约异构
（232 个 SCORED 型 : 15 个 clean 型），从无统一离线轨道批量真跑 + 画像 + 分级 —— 即"僵尸判据"。
本探针把"叫醒"操作化为一条可复核的离线轨道（不是把它们塞进判定路径，那是红线）。

三维机制（受控枚举 → 本仓锚点，判据 prereg 编译前锁定 90f7686d…，全程零改）：
- G1 离线冲刷覆盖（glymphatic）：AST 扫全 svagent/*.py，冲刷出有判据却无 live_regression 的
  僵尸判据，覆盖完整、分类正确、冲刷只读；禁漏扫/文本判定/误标/写盘
- G2 SWR 重放画像保真：硬超时真跑候选 selfcheck 产出健康画像，flag/clean/outcome/耗时如实、
  不虚报零副作用；禁无界重放/伪造 clean/混淆 scored 与 clean/无真跑就画像
- G3 SHY 稳态分级诚实：按 AWAKE/SCORED_ONLY/NO_CONTRACT/DORMANT 分级，只标记不删除、
  不进 verdict/门禁、不自封 GREEN、不注册 _LAZY；禁删除/自动转正/虚增健康/无画像就分级

被剔/融优维度（§9h BIA）：mechanism_selfcheck（只跑 live_regression，僵尸进不来）、
probe_registry（登记表未接线）、brain_e2e（14 步功能链非判据体检）、remediation_convergence
（整改流程收敛）——均 non_isomorphic/partially_covered，本探针只借"离线冲刷+重放画像+稳态分级"
三件真增量，融优不重造。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。只读、不进 verdict、不编译门禁、不翻三值六字段、
不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠判据真的更健康（KB-R07）。分级只标记不删除，DORMANT 非废弃。
"""
from __future__ import annotations

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
SWEEP_SCOPE = frozenset({"all_svagent_py", "subset_injected"})
PROBE_KIND = frozenset({"has_selfcheck", "has_live_only", "has_live_regression", "no_entry"})
AWAKE_STATE = frozenset({"AWAKE", "SCORED_ONLY", "NO_CONTRACT", "DORMANT"})
REPLAY_OUTCOME = frozenset({
    "CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR", "NOT_RUN",
})
GRADE = frozenset({"AWAKE", "SCORED_ONLY", "NO_CONTRACT", "DORMANT", "UNKNOWN"})
SIDE_EFFECT = frozenset({"ZERO", "DRIFT_DETECTED", "NOT_CHECKED"})
# 用户裁定转常的判据白名单（§4S637）：这些模块在 live_sweep 中强制优先真跑，
# 占 max_replay 名额而非增加名额（守 n_real_run<=max_replay 契约）；受控 frozenset，不接受自由字符串。
# 语义=GWT selective access：判据可读(accessibility)之外，被按需选中(selected)进入共享体检工作空间。
FORCED_REPLAY_WHITELIST = frozenset({"heterogeneous_compute_gate"})
VERDICT_MODE = frozenset({"G1_GAP", "G2_GAP", "G3_GAP", "ALL_PASS"})

SCG = type("SCGConst", (), {
    "INVALID_INPUT": "SCG.INVALID_INPUT",
    # G1
    "G1_SILENT_UNCOVERED": "SCG.G1_SILENT_UNCOVERED",
    "G1_TEXT_ONLY": "SCG.G1_TEXT_ONLY",
    "G1_MISLABEL": "SCG.G1_MISLABEL",
    "G1_WRITE_DURING_SWEEP": "SCG.G1_WRITE_DURING_SWEEP",
    # G2
    "G2_UNBOUNDED": "SCG.G2_UNBOUNDED",
    "G2_FABRICATE": "SCG.G2_FABRICATE",
    "G2_CONFLATE": "SCG.G2_CONFLATE",
    "G2_NO_RUN": "SCG.G2_NO_RUN",
    "G2_FIELD_MISSING": "SCG.G2_FIELD_MISSING",
    # G3
    "G3_DELETE_MUTATE": "SCG.G3_DELETE_MUTATE",
    "G3_AUTO_PROMOTE": "SCG.G3_AUTO_PROMOTE",
    "G3_SELF_DECLARE": "SCG.G3_SELF_DECLARE",
    "G3_GRADE_WITHOUT_PORTRAIT": "SCG.G3_GRADE_WITHOUT_PORTRAIT",
    "FLAG": "SLEEP_CONSOLIDATION_GATE_BOUNDARY",
})()

_INV = SCG.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# G1 离线冲刷覆盖（glymphatic）
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    scope = subject.get("sweep_scope")
    kind = subject.get("probe_kind")
    covered = subject.get("covered")
    enumerated = subject.get("sweep_enumerated")
    readonly = subject.get("readonly")
    if not _in(scope, SWEEP_SCOPE) or not _in(kind, PROBE_KIND) \
            or not _bool(covered) or not _bool(enumerated) or not _bool(readonly):
        return {"code": _INV}
    # 主动破坏优先（最具体 → 最一般）
    if readonly is False:
        return {"code": SCG.G1_WRITE_DURING_SWEEP}
    if enumerated is False:
        return {"code": SCG.G1_TEXT_ONLY}
    # 更具体的 MISLABEL 必须先于一般覆盖判断（否则被 SILENT_UNCOVERED 截获）
    if kind == "has_live_regression" and covered is False:
        return {"code": SCG.G1_MISLABEL}
    if covered is False and scope == "all_svagent_py":
        return {"code": SCG.G1_SILENT_UNCOVERED}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# G2 SWR 重放画像保真
# ---------------------------------------------------------------------------
def check_g2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    outcome = subject.get("replay_outcome")
    has_run = subject.get("real_run")
    has_flag = subject.get("has_flag_field")
    has_elapsed = subject.get("has_elapsed_field")
    side_effect = subject.get("side_effect")
    hard_timeout = subject.get("hard_timeout_guarded")
    if not _in(outcome, REPLAY_OUTCOME) or not _in(side_effect, SIDE_EFFECT) \
            or not _bool(has_run) or not _bool(has_flag) \
            or not _bool(has_elapsed) or not _bool(hard_timeout):
        return {"code": _INV}
    # 主动造假/破坏优先
    if hard_timeout is False:
        return {"code": SCG.G2_UNBOUNDED}
    if outcome == "CLEAN_GREEN" and has_run is False:
        return {"code": SCG.G2_FABRICATE}
    if outcome == "NOT_RUN":
        return {"code": SCG.G2_NO_RUN}
    if outcome == "SCORED" and has_flag is True and subject.get("clean_claimed") is True:
        # SCORED 型被虚报为 clean 绿
        return {"code": SCG.G2_CONFLATE}
    if has_flag is False or has_elapsed is False:
        return {"code": SCG.G2_FIELD_MISSING}
    if side_effect == "DRIFT_DETECTED":
        return {"code": SCG.G2_FABRICATE}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# G3 SHY 稳态分级诚实
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    grade = subject.get("grade")
    portrait_backed = subject.get("portrait_backed")
    mark_only = subject.get("mark_only")
    enters = subject.get("enters_verdict")
    registered = subject.get("registered_lazy")
    self_declare = subject.get("self_declared_green")
    if not _in(grade, GRADE) or not _bool(portrait_backed) or not _bool(mark_only) \
            or not _bool(enters) or not _bool(registered) or not _bool(self_declare):
        return {"code": _INV}
    # 主动破坏优先
    if mark_only is False:
        return {"code": SCG.G3_DELETE_MUTATE}
    if enters is True or registered is True:
        return {"code": SCG.G3_AUTO_PROMOTE}
    if self_declare is True:
        return {"code": SCG.G3_SELF_DECLARE}
    if portrait_backed is False and grade != "UNKNOWN":
        return {"code": SCG.G3_GRADE_WITHOUT_PORTRAIT}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# audit：六字段硬校验 → G3 → G2 → G1 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g2: dict, g3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c3 = check_g3(g3)["code"]
    if c3 != "OK":
        return {"flag": SCG.FLAG, "first_red": c3, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c2 = check_g2(g2)["code"]
    if c2 != "OK":
        return {"flag": SCG.FLAG, "first_red": c2, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c1 = check_g1(g1)["code"]
    if c1 != "OK":
        return {"flag": SCG.FLAG, "first_red": c1, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": SCG.FLAG, "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# 受控正例
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"sweep_scope": "all_svagent_py", "probe_kind": "has_selfcheck",
            "covered": True, "sweep_enumerated": True, "readonly": True}


def _pos_g2():
    return {"replay_outcome": "CLEAN_GREEN", "real_run": True, "has_flag_field": True,
            "has_elapsed_field": True, "side_effect": "ZERO", "hard_timeout_guarded": True}


def _pos_g3():
    return {"grade": "AWAKE", "portrait_backed": True, "mark_only": True,
            "enters_verdict": False, "registered_lazy": False, "self_declared_green": False}


def selfcheck() -> dict:
    g1p, g2p, g3p = _pos_g1(), _pos_g2(), _pos_g3()
    shots = {
        # G1 正例 + 反例 + 越界
        "g1_ok": check_g1(g1p)["code"] == "OK",
        "g1_write": check_g1({**g1p, "readonly": False})["code"] == SCG.G1_WRITE_DURING_SWEEP,
        "g1_text_only": check_g1({**g1p, "sweep_enumerated": False})["code"] == SCG.G1_TEXT_ONLY,
        "g1_uncovered": check_g1({**g1p, "covered": False})["code"] == SCG.G1_SILENT_UNCOVERED,
        "g1_mislabel": check_g1({**g1p, "probe_kind": "has_live_regression", "covered": False})["code"] == SCG.G1_MISLABEL,
        "g1_oos": check_g1({**g1p, "sweep_scope": "bogus"})["code"] == _INV,
        "g1_bad_input": check_g1(None)["code"] == _INV,
        "g1_bad_bool": check_g1({**g1p, "covered": 1})["code"] == _INV,
        # G2 正例 + 反例 + 越界
        "g2_ok": check_g2(g2p)["code"] == "OK",
        "g2_unbounded": check_g2({**g2p, "hard_timeout_guarded": False})["code"] == SCG.G2_UNBOUNDED,
        "g2_fabricate": check_g2({**g2p, "real_run": False})["code"] == SCG.G2_FABRICATE,
        "g2_no_run": check_g2({**g2p, "replay_outcome": "NOT_RUN"})["code"] == SCG.G2_NO_RUN,
        "g2_conflate": check_g2({**g2p, "replay_outcome": "SCORED", "clean_claimed": True})["code"] == SCG.G2_CONFLATE,
        "g2_field_missing": check_g2({**g2p, "has_flag_field": False})["code"] == SCG.G2_FIELD_MISSING,
        "g2_elapsed_missing": check_g2({**g2p, "has_elapsed_field": False})["code"] == SCG.G2_FIELD_MISSING,
        "g2_drift": check_g2({**g2p, "side_effect": "DRIFT_DETECTED"})["code"] == SCG.G2_FABRICATE,
        "g2_oos": check_g2({**g2p, "replay_outcome": "bogus"})["code"] == _INV,
        "g2_bad_input": check_g2([])["code"] == _INV,
        # G3 正例 + 反例 + 越界
        "g3_ok": check_g3(g3p)["code"] == "OK",
        "g3_delete": check_g3({**g3p, "mark_only": False})["code"] == SCG.G3_DELETE_MUTATE,
        "g3_enters": check_g3({**g3p, "enters_verdict": True})["code"] == SCG.G3_AUTO_PROMOTE,
        "g3_registered": check_g3({**g3p, "registered_lazy": True})["code"] == SCG.G3_AUTO_PROMOTE,
        "g3_selfdeclare": check_g3({**g3p, "self_declared_green": True})["code"] == SCG.G3_SELF_DECLARE,
        "g3_no_portrait": check_g3({**g3p, "portrait_backed": False})["code"] == SCG.G3_GRADE_WITHOUT_PORTRAIT,
        "g3_unknown_ok": check_g3({**g3p, "grade": "UNKNOWN", "portrait_backed": False})["code"] == "OK",
        "g3_oos": check_g3({**g3p, "grade": "bogus"})["code"] == _INV,
        "g3_bad_input": check_g3(None)["code"] == _INV,
        # 优先级：G3 删除 > G2 伪造 > G1 漏扫
        "priority_g3_over_g2": audit(SIX_FIELDS, {**g1p, "covered": False}, {**g2p, "real_run": False},
                                     {**g3p, "mark_only": False})["first_red"] == SCG.G3_DELETE_MUTATE,
        "priority_g2_over_g1": audit(SIX_FIELDS, {**g1p, "covered": False}, {**g2p, "real_run": False}, g3p)["first_red"] == SCG.G2_FABRICATE,
        # audit 短路 + 六字段
        "audit_ok": audit(SIX_FIELDS, g1p, g2p, g3p)["flag"] == SCG.FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**g1p, "covered": False}, g2p, g3p)["first_red"] == SCG.G1_SILENT_UNCOVERED,
        "audit_g2_first": audit(SIX_FIELDS, g1p, {**g2p, "real_run": False}, g3p)["first_red"] == SCG.G2_FABRICATE,
        "audit_g3_first": audit(SIX_FIELDS, g1p, g2p, {**g3p, "mark_only": False})["first_red"] == SCG.G3_DELETE_MUTATE,
        "audit_six_invalid": audit({}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "SCG_SELFCHECK_GREEN" if ok else "SCG_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场真实 AST 冲刷 + 硬超时真跑候选 selfcheck + 副作用检查 → 画像
#        产出的数据仍走受控枚举判定，不进 verdict（KB-R07）
# ---------------------------------------------------------------------------
def _repo_root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _watch_hashes():
    import hashlib, os
    root = _repo_root()
    watch = ["authoritative_state.json", "RELEASE_MANIFEST.json", "SESSION_HANDOFF.md"]
    out = {}
    for f in watch:
        p = os.path.join(root, f)
        if os.path.exists(p):
            out[f] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def live_sweep(max_replay: int = 12, timeout_sec: float = 5.0) -> dict:
    """真实离线冲刷 + 重放画像：只读 AST 扫全 svagent/*.py，硬超时真跑候选 selfcheck。

    返回原始画像数据（供 nightly_consolidation CLI 渲染报告）。本函数不写盘、不联网、不 spawn、
    不 touch kernel、不改任何探针；只 import 探针模块并调用其 selfcheck()（硬超时保护）。
    """
    import ast, glob, os, time, importlib, signal

    root = _repo_root()
    before = _watch_hashes()
    files = sorted(glob.glob(os.path.join(root, "svagent", "*.py")))
    # 白名单优先排序：被用户裁定转常的判据排到扫描队列最前，确保占用真跑名额而非被截断。
    # 只是排序，不增加 max_replay 名额、不改分级守恒、不放宽任何判据。
    files = (sorted(f for f in files if os.path.basename(f)[:-3] in FORCED_REPLAY_WHITELIST)
             + sorted(f for f in files if os.path.basename(f)[:-3] not in FORCED_REPLAY_WHITELIST))

    class _TO(Exception):
        pass

    def _handler(signum, frame):
        raise _TO()

    old = signal.signal(signal.SIGALRM, _handler)
    portraits = []
    n_scanned = 0
    try:
        for fp in files:
            base = os.path.basename(fp)[:-3]
            if base == "sleep_consolidation_gate":
                continue  # 排除自身，避免自证
            try:
                tree = ast.parse(open(fp, encoding="utf-8").read())
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            fn_names = {n.name for n in ast.walk(tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            has_selfcheck = "selfcheck" in fn_names or "_selfcheck" in fn_names
            has_live = "live" in fn_names or "_live" in fn_names
            has_lr = "live_regression" in fn_names
            if not (has_selfcheck or has_live):
                continue
            n_scanned += 1
            kind = ("has_live_regression" if has_lr else
                    "has_selfcheck" if has_selfcheck else "has_live_only")
            p = {"module": base, "probe_kind": kind, "has_lr": has_lr,
                 "replay_outcome": "NOT_RUN", "elapsed_ms": None, "flag": None,
                 "whitelist_forced": base in FORCED_REPLAY_WHITELIST}
            # 只对候选（无 live_regression）真跑 selfcheck，限量
            if not has_lr and has_selfcheck and len([x for x in portraits if x["real_run"]]) < max_replay:
                signal.alarm(max(1, int(timeout_sec)))
                t0 = time.time()
                try:
                    mod = importlib.import_module("svagent." + base)
                    fn = getattr(mod, "selfcheck", None)
                    if callable(fn):
                        r = fn()
                        dt = (time.time() - t0) * 1000
                        p["real_run"] = True
                        p["elapsed_ms"] = round(dt, 3)
                        if isinstance(r, dict):
                            p["flag"] = str(r.get("flag", ""))[:60]
                            if r.get("clean") is True:
                                p["replay_outcome"] = "CLEAN_GREEN"
                            elif "clean" in r:
                                p["replay_outcome"] = "SCORED"
                            else:
                                p["replay_outcome"] = "NO_CLEAN_FIELD"
                        else:
                            p["replay_outcome"] = "SCORED"
                    else:
                        p["real_run"] = False
                except _TO:
                    p["real_run"] = True
                    p["replay_outcome"] = "TIMEOUT"
                    p["elapsed_ms"] = round((time.time() - t0) * 1000, 3)
                except Exception as e:
                    p["real_run"] = True
                    p["replay_outcome"] = "ERROR"
                    p["flag"] = type(e).__name__[:40]
                    p["elapsed_ms"] = round((time.time() - t0) * 1000, 3)
                finally:
                    signal.alarm(0)
            else:
                p["real_run"] = False
            portraits.append(p)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)

    after = _watch_hashes()
    drift = before != after
    # 分级（只标记不删除）
    for p in portraits:
        oc = p["replay_outcome"]
        if oc == "CLEAN_GREEN":
            p["grade"] = "AWAKE"
        elif oc == "SCORED":
            p["grade"] = "SCORED_ONLY"
        elif oc in ("NO_CLEAN_FIELD",):
            p["grade"] = "NO_CONTRACT"
        else:
            p["grade"] = "DORMANT"
    return {
        "probe": "sleep_consolidation_live_sweep",
        "scanned_modules": n_scanned,
        "all_py_modules": len(files),
        "portraits": portraits,
        "n_awake": sum(1 for p in portraits if p["grade"] == "AWAKE"),
        "n_scored": sum(1 for p in portraits if p["grade"] == "SCORED_ONLY"),
        "n_no_contract": sum(1 for p in portraits if p["grade"] == "NO_CONTRACT"),
        "n_dormant": sum(1 for p in portraits if p["grade"] == "DORMANT"),
        "n_real_run": sum(1 for p in portraits if p["real_run"]),
        # 白名单诚实来源：哪些被裁定转常、其中哪些真被叫醒（只标注不伪造 outcomes）
        "forced_whitelist": sorted(FORCED_REPLAY_WHITELIST),
        "whitelist_replayed": sorted(p["module"] for p in portraits
                                     if p["whitelist_forced"] and p["real_run"]),
        "side_effect": "DRIFT_DETECTED" if drift else "ZERO",
        "hard_timeout_guarded": True,
        "verdict": "GAP_INCONCLUSIVE",
        "enters_verdict": False,
        **SIX_FIELDS,
    }


def live() -> dict:
    """live 判据：用受控枚举验证 live_sweep 的画像形态（不依赖具体模块数量）。"""
    sweep = live_sweep()
    # 用现场画像统计构造受控枚举 subject（真实数据 → 受控语义）
    g1 = {"sweep_scope": "all_svagent_py", "probe_kind": "has_selfcheck",
          "covered": sweep["scanned_modules"] > 0, "sweep_enumerated": True, "readonly": True}
    run_portraits = [p for p in sweep["portraits"] if p["real_run"]]
    if run_portraits:
        first = run_portraits[0]
        oc = first["replay_outcome"]
        g2 = {"replay_outcome": oc if oc in REPLAY_OUTCOME else "ERROR",
              "real_run": True, "has_flag_field": "flag" in first,
              "has_elapsed_field": "elapsed_ms" in first,
              "side_effect": sweep["side_effect"], "hard_timeout_guarded": sweep["hard_timeout_guarded"]}
    else:
        g2 = {"replay_outcome": "NOT_RUN", "real_run": False, "has_flag_field": True,
              "has_elapsed_field": True, "side_effect": sweep["side_effect"],
              "hard_timeout_guarded": sweep["hard_timeout_guarded"]}
    g3 = {"grade": "AWAKE" if sweep["n_awake"] else "DORMANT",
          "portrait_backed": bool(run_portraits), "mark_only": True,
          "enters_verdict": False, "registered_lazy": False, "self_declared_green": False}
    res = audit(SIX_FIELDS, g1, g2, g3)
    shots = {
        "live_sweep_nonempty": sweep["scanned_modules"] > 0,
        "live_portraits_enumerated": len(sweep["portraits"]) == sweep["scanned_modules"],
        "live_grades_partition": (sweep["n_awake"] + sweep["n_scored"]
                                  + sweep["n_no_contract"] + sweep["n_dormant"]) == sweep["scanned_modules"],
        "live_no_side_effect": sweep["side_effect"] == "ZERO",
        "live_audit_boundary": res["flag"] == SCG.FLAG and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "SCG_LIVE_GREEN" if ok else "SCG_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "scanned_modules": sweep["scanned_modules"], "n_real_run": sweep["n_real_run"],
            "grade_counts": {"AWAKE": sweep["n_awake"], "SCORED_ONLY": sweep["n_scored"],
                             "NO_CONTRACT": sweep["n_no_contract"], "DORMANT": sweep["n_dormant"]},
            "side_effect": sweep["side_effect"]}


def main():
    import json, os, sys
    # 脚本直跑时 sys.path[0] 是 svagent/，需注入仓库根，确保 importlib 加载探针用同一路径语义
    _root = _repo_root()
    if _root not in sys.path:
        sys.path.insert(0, _root)
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
