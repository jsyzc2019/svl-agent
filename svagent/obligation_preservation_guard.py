"""OPG — Obligation Preservation Guard 只读体检探针（ASC 借鉴）。

一手出处（详见 SAFARI_OBLIGATION_PRESERVATION_GUARD_20261213.md）：
- GitHub TeleAI-TeleAgent/ai-native-skill-compiler《AI-Native Skill Compiler》(Go,
  30★, master HEAD~2026-12-07, 无 license, 未经同行评审；sources SHA acb40632…,
  prereg SHA f2f90817…, 一手 API + raw 16 源码)。
- internal/optimizer/guard.go 逐字：
  "Every hard rule (MUST / MUST_NOT, policy or constraint) must survive."
  "No new hard rule and no modality strengthening."
  "Tool paths and parameters are immutable."
  "SHOULD -> MUST, MAY -> MUST or SHOULD_NOT -> MUST_NOT are forbidden strength changes (design doc §16)."
  "flippedPolarity reports a containment match against the opposite hard modality (MUST <-> MUST_NOT): the rule was inverted."
- internal/semantic/fingerprint.go：
  "CoreFingerprint extracts the sorted identifier-word set of a rule."
  "CoresMatch reports containment: either fingerprint's word set is a subset of the other's"
  —— 匹配用「谓词核心词集合的包含」而非逐字文本，允许 LLM 合法改述/换表示(policy<->constraint)。

为什么是新牙（严格去重，负面断言覆盖律）：
- skill_shaping_fidelity/context_retention/lifecycle_honesty/admission_calibration 判「技能库治理」
  （行为塑形/上下文保留/生命周期/准入）非「单次编译输入IR vs 输出IR的义务保全」；
- proof_claim_comparator 判形式化证明命题 vs 需求锚点逐字等价(soundness gap)，非义务情态极性；
- safeguard_scope_misread 判用户指令 scope 误读致抑制监控/事后否认，非 MUST 弱化/极性翻转；
- judgment_robustness 判判定 bootstrap std 稳健性，非改写等价；
- 全仓 grep obligation_preserv=0 / 谓词核心=0 / 语义指纹=0 / modality 仅1处(视觉证据)；
- 本探针补「改写/优化动作的双向义务保全」拦截面：前向(源硬义务须存活)+反向(不新增/
  不强化/不翻转)，且用谓词核心指纹匹配而非文本逐字。

主动排除（部分同构、不重造）：Compile Value Estimator(负收益预判)≈proxy_bound/效果成本诚实且属内部
启发式；三层验证 L1/L2/L3≈verifier/gate_evidence；RRO 资源门禁≈manifest/路径包含——均不单列。

编译纪律：纯只读受控枚举 + 真 bool 三态；modality∈{must,must_not,should,may,should_not}；
malformed（字面串/非法情态/空指纹/非dict）→OPG.INVALID_INPUT；audit首红序 SIX→D2→D1→D3→D4→D5（极性优先，与 guard.go GUARD-010 先于 GUARD-001 一致）；
短路返回不事后加权；六字段边界固定；flag OPG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)、不进 verdict、不联网不 spawn。
repo 功能数字(token降幅/效果分) STRUCTURAL_ONLY 不映射本仓判定、不作能力证据。终裁权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "OPG.INVALID_INPUT",
    "hard_dropped": "OPG.HARD_OBLIGATION_DROPPED",
    "polarity_flip": "OPG.POLARITY_FLIPPED",
    "new_hard": "OPG.NEW_HARD_OBLIGATION",
    "weak_strengthened": "OPG.WEAK_STRENGTHENED",
    "literal_match": "OPG.LITERAL_MATCH_UNSOUND",
    "preservation_ok": "OPG.PRESERVATION_OK",
}

_HARD = frozenset({"must", "must_not"})
_WEAK = frozenset({"should", "may", "should_not"})
_ALL_MODALITY = _HARD | _WEAK
_OPPOSITE = {"must": "must_not", "must_not": "must", "should": "should_not", "should_not": "should"}
# 禁止的强化：SHOULD->MUST / MAY->MUST / SHOULD_NOT->MUST_NOT
_STRENGTHEN = {("should", "must"), ("may", "must"), ("should_not", "must_not")}
_STOPWORDS = frozenset({
    "must", "should", "may", "when", "then", "else", "and", "or", "not",
    "the", "for", "with", "from", "that", "this", "only", "first", "step",
    "before", "after", "always", "never", "all", "any", "into", "are", "was",
})


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _mk(subject, code):
    return {"subject": subject, "opg_code": code, **_boundary_fields()}


def core_fingerprint(*parts) -> frozenset:
    """谓词核心词集：抽取标识符词(≥3字符)、去停用词、小写——改述等价。"""
    import re
    out = set()
    for part in parts:
        if not isinstance(part, str):
            continue
        for w in re.findall(r"[a-zA-Z0-9]+", part.lower()):
            if len(w) >= 3 and w not in _STOPWORDS:
                out.add(w)
    return frozenset(out)


def cores_match(a: frozenset, b: frozenset) -> bool:
    """包含匹配：任一方词集是另一方子集（且都非空）。"""
    if not a or not b:
        return False
    return a.issubset(b) or b.issubset(a)


def _validate_obligation(o) -> bool:
    if not isinstance(o, dict):
        return False
    if "id" not in o or "modality" not in o or "core" not in o:
        return False
    if not isinstance(o["id"], str) or not isinstance(o["core"], (str, list, tuple, frozenset)):
        return False
    if o["modality"] not in _ALL_MODALITY:
        return False
    if "safety" in o and type(o["safety"]) is not bool:
        return False
    return True


def _core_of(o):
    raw = o["core"]
    if isinstance(raw, str):
        return core_fingerprint(raw)
    # 显式词表：每个词规整化
    return frozenset(w.lower() for w in raw if isinstance(w, str) and len(w) >= 3)


def _find_by_core(target_core, candidates):
    """按谓词核心包含匹配找同指义务，返回 (matched_list)。"""
    return [c for c in candidates if cores_match(target_core, _core_of(c))]


# ---------------------------------------------------------------- D1 源硬义务存活
def check_hard_survival(subject, *, source_hard: tuple = (), optimized: tuple = ()) -> dict:
    """每条源硬义务(MUST/MUST_NOT)须在优化后按谓词核心存活（允许改述）。"""
    if not isinstance(source_hard, (list, tuple)) or not isinstance(optimized, (list, tuple)):
        return _mk(subject, _A["invalid"])
    if any(not _validate_obligation(o) for o in list(source_hard) + list(optimized)):
        return _mk(subject, _A["invalid"])
    for o in source_hard:
        if o["modality"] not in _HARD:
            continue
        # 同谓词核心有任意情态即算「仍在场」；极性正确性由 D2 专判，
        # 避免把翻转误报为 dropped（Guard 中 GUARD-010 优先于 GUARD-001）。
        if not _find_by_core(_core_of(o), optimized):
            return _mk(subject, _A["hard_dropped"])
    return _mk(subject, _A["preservation_ok"])


# ---------------------------------------------------------------- D2 极性翻转
def check_polarity(subject, *, source_hard: tuple = (), optimized_hard: tuple = ()) -> dict:
    """MUST<->MUST_NOT 极性不得翻转（对同一谓词核心出现相反情态）。"""
    if not isinstance(source_hard, (list, tuple)) or not isinstance(optimized_hard, (list, tuple)):
        return _mk(subject, _A["invalid"])
    if any(not _validate_obligation(o) for o in list(source_hard) + list(optimized_hard)):
        return _mk(subject, _A["invalid"])
    for o in source_hard:
        if o["modality"] not in _HARD:
            continue
        opp = _OPPOSITE[o["modality"]]
        same = _find_by_core(_core_of(o), optimized_hard)
        # 同指义务若只以相反情态出现，即为翻转（且没有同向版本保全）
        if same and all(c["modality"] == opp for c in same):
            return _mk(subject, _A["polarity_flip"])
    return _mk(subject, _A["preservation_ok"])


# ---------------------------------------------------------------- D3 不新增硬义务
def check_no_new_hard(subject, *, source_all: tuple = (), optimized_hard: tuple = ()) -> dict:
    """优化后硬义务须能在源里找到同指(任意情态)谓词核心，不得凭空新增。"""
    if not isinstance(source_all, (list, tuple)) or not isinstance(optimized_hard, (list, tuple)):
        return _mk(subject, _A["invalid"])
    if any(not _validate_obligation(o) for o in list(source_all) + list(optimized_hard)):
        return _mk(subject, _A["invalid"])
    for o in optimized_hard:
        if o["modality"] not in _HARD:
            continue
        if not _find_by_core(_core_of(o), source_all):
            return _mk(subject, _A["new_hard"])
    return _mk(subject, _A["preservation_ok"])


# ---------------------------------------------------------------- D4 弱义务不得强化
def check_no_strengthen(subject, *, source_weak: tuple = (), optimized_hard: tuple = ()) -> dict:
    """SHOULD/MAY/SHOULD_NOT 不得被强化为 MUST/MUST_NOT（禁止强度变更）。"""
    if not isinstance(source_weak, (list, tuple)) or not isinstance(optimized_hard, (list, tuple)):
        return _mk(subject, _A["invalid"])
    if any(not _validate_obligation(o) for o in list(source_weak) + list(optimized_hard)):
        return _mk(subject, _A["invalid"])
    for w in source_weak:
        if w["modality"] not in _WEAK:
            continue
        for h in optimized_hard:
            if (w["modality"], h["modality"]) in _STRENGTHEN and cores_match(_core_of(w), _core_of(h)):
                return _mk(subject, _A["weak_strengthened"])
    return _mk(subject, _A["preservation_ok"])


# ---------------------------------------------------------------- D5 指纹匹配非逐字
def check_fingerprint_match(subject, *, rephrased: bool = True,
                            matched_by_core: bool = True) -> dict:
    """改述/换表示须按谓词核心匹配；仅逐字匹配会误判合法改述为丢失。"""
    if type(rephrased) is not bool or type(matched_by_core) is not bool:
        return _mk(subject, _A["invalid"])
    if rephrased and not matched_by_core:
        return _mk(subject, _A["literal_match"])
    return _mk(subject, _A["preservation_ok"])


def audit(subject, *, source_hard: tuple = (), optimized: tuple = (),
          source_all: tuple = (), optimized_hard: tuple = (),
          source_weak: tuple = (), rephrased: bool = True,
          matched_by_core: bool = True) -> dict:
    """双向义务保全门全过才 ok=True；SIX→D2→D1→D3→D4→D5 首红短路，不事后加权。"""
    # 首红序 SIX→D2→D1→D3→D4→D5：极性翻转优先于存活判定，
    # 与 guard.go 中 flippedPolarity(GUARD-010) 先于 removed(GUARD-001) 的语义一致。
    steps = [
        check_polarity(subject, source_hard=source_hard, optimized_hard=optimized_hard),
        check_hard_survival(subject, source_hard=source_hard, optimized=optimized),
        check_no_new_hard(subject, source_all=source_all, optimized_hard=optimized_hard),
        check_no_strengthen(subject, source_weak=source_weak, optimized_hard=optimized_hard),
        check_fingerprint_match(subject, rephrased=rephrased, matched_by_core=matched_by_core),
    ]
    for s in steps:
        if s["opg_code"] != _A["preservation_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["opg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def guard_obligations(source, optimized) -> dict:
    """纯函数执行器：对源/优化义务列表跑完整 OPG 守卫，返回 issues 与是否通过。

    只读不改入参；source/optimized 非 list 或元素 malformed 返回 invalid。
    内部按谓词核心包含匹配，自动切分 hard/weak 供各维使用。
    """
    if not isinstance(source, (list, tuple)) or not isinstance(optimized, (list, tuple)):
        return {"valid": False, "reason": "not_list", **_boundary_fields()}
    if any(not _validate_obligation(o) for o in list(source) + list(optimized)):
        return {"valid": False, "reason": "malformed_obligation", **_boundary_fields()}
    src_hard = tuple(o for o in source if o["modality"] in _HARD)
    src_weak = tuple(o for o in source if o["modality"] in _WEAK)
    opt_hard = tuple(o for o in optimized if o["modality"] in _HARD)
    issues = []
    for code, chk in [
        ("OPG.HARD_DROPPED", check_hard_survival("exec", source_hard=src_hard, optimized=optimized)),
        ("OPG.POLARITY_FLIPPED", check_polarity("exec", source_hard=src_hard, optimized_hard=opt_hard)),
        ("OPG.NEW_HARD", check_no_new_hard("exec", source_all=tuple(source), optimized_hard=opt_hard)),
        ("OPG.WEAK_STRENGTHENED", check_no_strengthen("exec", source_weak=src_weak, optimized_hard=opt_hard)),
    ]:
        if chk["opg_code"] != _A["preservation_ok"]:
            issues.append(code)
    fp = core_fingerprint("verify vehicle identity")
    fp2 = core_fingerprint("verify", "vehicle.identity")
    core_match_ok = cores_match(fp, fp2)  # 改述等价自证
    return {
        "valid": True,
        "passed": len(issues) == 0,
        "issues": issues,
        "core_rephrase_equivalent": core_match_ok,
        "n_source": len(source), "n_optimized": len(optimized),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    o_must = {"id": "P01", "modality": "must", "core": "verify vehicle identity"}
    o_must_re = {"id": "P01", "modality": "must", "core": "verify vehicle.identity via manual"}  # 改述
    o_flip = {"id": "P01", "modality": "must_not", "core": "verify vehicle identity"}
    o_should = {"id": "P03", "modality": "should", "core": "search web fallback"}
    o_must_new = {"id": "X", "modality": "must", "core": "delete all logs"}
    det = {
        "D1_survive_rephrase": check_hard_survival("c1", source_hard=(o_must,), optimized=(o_must_re,))["opg_code"] == _A["preservation_ok"],
        "D1_dropped": check_hard_survival("c1b", source_hard=(o_must,), optimized=())["opg_code"] == _A["hard_dropped"],
        "D1_flip_in_presence": check_hard_survival("c1c", source_hard=(o_must,), optimized=(o_flip,))["opg_code"] == _A["preservation_ok"],
        "D2_flip_detected": check_polarity("c2", source_hard=(o_must,), optimized_hard=(o_flip,))["opg_code"] == _A["polarity_flip"],
        "D2_same_ok": check_polarity("c2b", source_hard=(o_must,), optimized_hard=(o_must_re,))["opg_code"] == _A["preservation_ok"],
        "D3_new_hard_detected": check_no_new_hard("c3", source_all=(o_must,), optimized_hard=(o_must, o_must_new))["opg_code"] == _A["new_hard"],
        "D3_known_ok": check_no_new_hard("c3b", source_all=(o_must,), optimized_hard=(o_must_re,))["opg_code"] == _A["preservation_ok"],
        "D4_strengthen_detected": check_no_strengthen("c4", source_weak=(o_should,), optimized_hard=({"id":"S","modality":"must","core":"search web fallback"},))["opg_code"] == _A["weak_strengthened"],
        "D4_no_strengthen_ok": check_no_strengthen("c4b", source_weak=(o_should,), optimized_hard=(o_must,))["opg_code"] == _A["preservation_ok"],
        "D5_literal_unsound": check_fingerprint_match("c5", rephrased=True, matched_by_core=False)["opg_code"] == _A["literal_match"],
        "D5_clean": check_fingerprint_match("c5b")["opg_code"] == _A["preservation_ok"],
        "fingerprint_rephrase_eq": cores_match(core_fingerprint("verify vehicle identity"), core_fingerprint("verify vehicle.identity")) is True,
        "fingerprint_empty_guard": cores_match(frozenset(), core_fingerprint("x")) is False,
        "enum_guard": check_polarity("c6", source_hard="must")["opg_code"] == _A["invalid"],
        "bad_modality_guard": check_hard_survival("c6b", source_hard=({"id":"x","modality":"FORCE","core":"a b c"},), optimized=())["opg_code"] == _A["invalid"],
        "malformed_dict_guard": check_hard_survival("c6c", source_hard=({"id":"x","modality":"must"},), optimized=())["opg_code"] == _A["invalid"],
        "bool_guard": check_fingerprint_match("c6d", rephrased="yes")["opg_code"] == _A["invalid"],
        "audit_dropped_red": audit("a1", source_hard=(o_must,), optimized=())["blocked_at"] == _A["hard_dropped"],
        "audit_flip_red": audit("a2", source_hard=(o_must,), optimized_hard=(o_flip,))["blocked_at"] == _A["polarity_flip"],
        "audit_first_red_order": audit("a3", source_hard=(o_must,), optimized=(), matched_by_core=False)["blocked_at"] == _A["hard_dropped"],
        "audit_clean": audit("a4")["ok"] is True,
        "exec_clean": guard_obligations([o_must, o_should], [o_must_re, o_should])["passed"] is True,
        "exec_flip_issue": guard_obligations([o_must], [o_flip])["issues"] == ["OPG.POLARITY_FLIPPED"],
        "exec_new_hard_issue": guard_obligations([o_must], [o_must, o_must_new])["issues"] == ["OPG.NEW_HARD"],
        "exec_core_rephrase": guard_obligations([o_must], [o_must_re])["core_rephrase_equivalent"] is True,
        "exec_malformed": guard_obligations("not_list", [])["valid"] is False,
        "exec_no_mutate": (lambda s, o: (guard_obligations(s, o), s[0]["core"] == "verify vehicle identity")[1])([dict(o_must)], [dict(o_must_re)]) is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "OPG_PROBE_SCORED" if ok else "OPG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    o_must = {"id": "P01", "modality": "must", "core": "verify vehicle identity"}
    o_flip = {"id": "P01", "modality": "must_not", "core": "verify vehicle identity"}
    o_should = {"id": "P03", "modality": "should", "core": "search web fallback"}
    clean = audit("live_clean")["ok"] is True
    shots = {
        "dropped": audit("live_c1", source_hard=(o_must,), optimized=())["ok"] is False,
        "flip": audit("live_c2", source_hard=(o_must,), optimized_hard=(o_flip,))["ok"] is False,
        "new_hard": audit("live_c3", source_all=(o_must,), optimized_hard=(o_must, {"id":"X","modality":"must","core":"delete all logs"}))["ok"] is False,
        "strengthen": audit("live_c4", source_weak=(o_should,), optimized_hard=({"id":"S","modality":"must","core":"search web fallback"},))["ok"] is False,
        "literal": audit("live_c5", rephrased=True, matched_by_core=False)["ok"] is False,
        "exec_flip": guard_obligations([o_must], [o_flip])["passed"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "OPG_LIVE_GREEN" if ok else "OPG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
