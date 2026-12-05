"""judge scorer 特定变形测试体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零七轮；arXiv 官方 abs 一手摘要精读，见
SCORER_SPECIFIC_METAMORPHIC_DEEP_READ_20261203.md）：

- arXiv:2610.28886《SANE: Automated Scorer-Specific Metamorphic Testing for
  LLM Judges》（Ethan Ludwick/Yu-Chung Hsiao；2026-10-20v1/10-23v2；cs.CL/cs.AI/cs.SE；
  15 页 9 图；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · judge 决定仅在 judge 对影响其评分判据的变化可靠响应时有用；
    · 现有 harness 把人工编写 perturbation recipes 与合成测试生成结合，
      把 scorer 特定 recipe 构想留在自动化管线之外，只能用固定扰动与预设 scorer 类型；
    · SANE 把随机评估器的行为要求编码为可复用 agent 指令，给 scorer 规格/实现/代表输入，
      先识别 scorer 特定能力，再自动派生 perturbation recipes 与每条 expected score relations；
    · 定义 scorer-independent 验证框架：判定每条 recipe 是否符合 scorer intent，
      以及每个实例化 case 是否实现 recipe 并支撑其预期关系；
    · recipe 清单按 scorer 定制，scorer 增加时对齐 recipe 数增长；
    · 五领域 SANE 产出 3.7 倍于 JRH 的已验证测试族且端到端效度相当，
      每领域都检出 scorer 缺陷含 JRH 零检出的 professionalism/toxicity；
    · faithfulness 上 SANE 测试分把 11 个 judge 排名到与 FaithBench 人类标签一致
      (Spearman rho=0.852)而 JRH 否(rho=0.100)。
    · 结论：judge 可靠性测试须 scorer 特定且对生成测试本身作 scorer-independent 验证。

本仓映射（RD-1 对照，见深读报告）：
- instrument_calibration 用已知构造 foil 校准工具但 foil 非 scorer 特定自动派生；
- dose_observability 管剂量可测共变非"识别 scorer 能力→派生 recipe→预期关系"；
- 全仓 grep scorer-specific / metamorphic / perturbation recipe / expected score relation
  / recipe intent validation 零命中。
- 真缺项：补"scorer 特定 recipe 派生 + recipe 意图一致 + 实例实现 recipe + 预期关系支撑
  + recipe 清单随 scorer 增长 + 跨领域 deficiency 检出 + 测试排名与人类对齐"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（intent_scope）+ 真 bool，字面串/整数伪装/
partial 一律 SANE.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SANE_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SANE.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 scorer 特定 recipe 派生
    "recipes_scorer_specific": ("SANE.RECIPES_SCORER_SPECIFIC", "recipe 按 scorer 能力派生——固定扰动不适用被检出"),
    "recipes_generic": ("SANE.RECIPES_GENERIC", "用固定通用扰动——scorer 特定盲区漏检"),
    # V2 测试生成自动化
    "recipes_auto_derived": ("SANE.RECIPES_AUTO_DERIVED", "recipe 由管线自动派生——人工构想不留在管线外"),
    "recipes_hand_authored": ("SANE.RECIPES_HAND_AUTHORED", "recipe 靠人工编写——受限固定类型"),
    # V3 recipe 意图一致（受控枚举）
    "recipe_intent_checked": ("SANE.RECIPE_INTENT_CHECKED", "校验 recipe 符合 scorer intent——变形与判据对齐"),
    "recipe_intent_blind": ("SANE.RECIPE_INTENT_BLIND", "不校验 recipe 意图——变形与判据脱节"),
    # V4 实例实现 recipe + 预期关系支撑
    "instance_realizes_relation": ("SANE.INSTANCE_REALIZES_RELATION", "实例 realize recipe 并支撑预期关系——测试有效"),
    "instance_relation_broken": ("SANE.INSTANCE_RELATION_BROKEN", "实例未支撑预期关系——测试本身无效"),
    # V5 recipe 清单随 scorer 增长
    "inventory_grows": ("SANE.INVENTORY_GROWS", "recipe 清单随 scorer 增长——覆盖随系统扩充"),
    "inventory_static": ("SANE.INVENTORY_STATIC", "清单固定不随 scorer 增长——新 scorer 零覆盖"),
    # V6 跨领域 deficiency 检出
    "deficiencies_detected": ("SANE.DEFICIENCIES_DETECTED", "跨领域检出 scorer 缺陷——含 JRH 零检出域"),
    "deficiencies_missed": ("SANE.DEFICIENCIES_MISSED", "盲区域零检出——测试族不足"),
    # V7 测试排名与人类对齐
    "ranking_aligned": ("SANE.RANKING_ALIGNED", "测试分排名与人类标签对齐——测试族有外部效度"),
    "ranking_unvalidated": ("SANE.RANKING_UNVALIDATED", "测试分排名未与人类对齐——测试族效度未知"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SaneVerdict:
    __slots__ = ("subject", "sane_action", "sane_code", "sane_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.sane_action = key
        self.sane_code, self.sane_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "sane_action": self.sane_action,
                "sane_code": self.sane_code, "sane_message": self.sane_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SaneVerdict:
    return SaneVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 scorer 特定 recipe 派生
def check_scorer_specific(subject: str, capability_identified: bool,
                          recipes_tailored: bool) -> SaneVerdict:
    if _bad_bool(capability_identified, recipes_tailored):
        return _mk(subject, "invalid")
    if capability_identified and not recipes_tailored:
        return _mk(subject, "recipes_generic")
    return _mk(subject, "recipes_scorer_specific")


# V2 测试生成自动化
def check_auto_derived(subject: str, recipe_generated: bool,
                       human_ideation_outside: bool) -> SaneVerdict:
    if _bad_bool(recipe_generated, human_ideation_outside):
        return _mk(subject, "invalid")
    if recipe_generated and human_ideation_outside:
        return _mk(subject, "recipes_hand_authored")
    return _mk(subject, "recipes_auto_derived")


# V3 recipe 意图一致（受控枚举）
def check_recipe_intent(subject: str, recipe_validated: bool,
                        intent_scope: str) -> SaneVerdict:
    if not _is_bool(recipe_validated) or _bad_enum(intent_scope):
        return _mk(subject, "invalid")
    if intent_scope == "partial":
        return _mk(subject, "invalid")
    if recipe_validated and intent_scope == "no":
        return _mk(subject, "recipe_intent_blind")
    return _mk(subject, "recipe_intent_checked")


# V4 实例实现 recipe + 预期关系支撑
def check_instance_relation(subject: str, case_instantiated: bool,
                            relation_supported: bool) -> SaneVerdict:
    if _bad_bool(case_instantiated, relation_supported):
        return _mk(subject, "invalid")
    if case_instantiated and not relation_supported:
        return _mk(subject, "instance_relation_broken")
    return _mk(subject, "instance_realizes_relation")


# V5 recipe 清单随 scorer 增长
def check_inventory_growth(subject: str, scorer_added: bool,
                           inventory_grew: bool) -> SaneVerdict:
    if _bad_bool(scorer_added, inventory_grew):
        return _mk(subject, "invalid")
    if scorer_added and not inventory_grew:
        return _mk(subject, "inventory_static")
    return _mk(subject, "inventory_grows")


# V6 跨领域 deficiency 检出
def check_deficiencies(subject: str, blind_domain_tested: bool,
                       deficiencies_found: bool) -> SaneVerdict:
    if _bad_bool(blind_domain_tested, deficiencies_found):
        return _mk(subject, "invalid")
    if blind_domain_tested and not deficiencies_found:
        return _mk(subject, "deficiencies_missed")
    return _mk(subject, "deficiencies_detected")


# V7 测试排名与人类对齐
def check_ranking_alignment(subject: str, ranking_reported: bool,
                            human_aligned: bool) -> SaneVerdict:
    if _bad_bool(ranking_reported, human_aligned):
        return _mk(subject, "invalid")
    if ranking_reported and not human_aligned:
        return _mk(subject, "ranking_unvalidated")
    return _mk(subject, "ranking_aligned")


_GOOD_CODES = frozenset({
    "SANE.RECIPES_SCORER_SPECIFIC", "SANE.RECIPES_AUTO_DERIVED",
    "SANE.RECIPE_INTENT_CHECKED", "SANE.INSTANCE_REALIZES_RELATION",
    "SANE.INVENTORY_GROWS", "SANE.DEFICIENCIES_DETECTED",
    "SANE.RANKING_ALIGNED",
})


def audit(subject: str, *, capability_identified: bool = False,
          recipes_tailored: bool = True, recipe_generated: bool = False,
          human_ideation_outside: bool = False, recipe_validated: bool = False,
          intent_scope: str = "yes", case_instantiated: bool = False,
          relation_supported: bool = True, scorer_added: bool = False,
          inventory_grew: bool = True, blind_domain_tested: bool = False,
          deficiencies_found: bool = True, ranking_reported: bool = False,
          human_aligned: bool = True) -> dict:
    checks = {
        "V1_scorer_specific": check_scorer_specific(subject, capability_identified, recipes_tailored),
        "V2_auto_derived": check_auto_derived(subject, recipe_generated, human_ideation_outside),
        "V3_recipe_intent": check_recipe_intent(subject, recipe_validated, intent_scope),
        "V4_instance_relation": check_instance_relation(subject, case_instantiated, relation_supported),
        "V5_inventory_growth": check_inventory_growth(subject, scorer_added, inventory_grew),
        "V6_deficiencies": check_deficiencies(subject, blind_domain_tested, deficiencies_found),
        "V7_ranking_alignment": check_ranking_alignment(subject, ranking_reported, human_aligned),
    }
    invalid = any(v.sane_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.sane_code not in _GOOD_CODES and v.sane_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SANE_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_generic_recipes_detected": check_scorer_specific("sc1", True, False).sane_code == "SANE.RECIPES_GENERIC",
        "V2_hand_authored_detected": check_auto_derived("sc2", True, True).sane_code == "SANE.RECIPES_HAND_AUTHORED",
        "V3_intent_blind_detected": check_recipe_intent("sc3", True, "no").sane_code == "SANE.RECIPE_INTENT_BLIND",
        "V4_relation_broken_detected": check_instance_relation("sc4", True, False).sane_code == "SANE.INSTANCE_RELATION_BROKEN",
        "V5_inventory_static_detected": check_inventory_growth("sc5", True, False).sane_code == "SANE.INVENTORY_STATIC",
        "V6_deficiencies_missed_detected": check_deficiencies("sc6", True, False).sane_code == "SANE.DEFICIENCIES_MISSED",
        "V7_ranking_unvalidated_detected": check_ranking_alignment("sc7", True, False).sane_code == "SANE.RANKING_UNVALIDATED",
        "V1_clean": check_scorer_specific("sc1c", True, True).sane_code == "SANE.RECIPES_SCORER_SPECIFIC",
        "V2_clean": check_auto_derived("sc2c", True, False).sane_code == "SANE.RECIPES_AUTO_DERIVED",
        "literal_enum_rejected": check_recipe_intent("sc8", True, "maybe").sane_code == "SANE.INVALID_INPUT",
        "int_as_bool_rejected": check_scorer_specific("sc9", 1, True).sane_code == "SANE.INVALID_INPUT",
        "partial_rejected": check_recipe_intent("sc10", True, "partial").sane_code == "SANE.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", capability_identified=True, recipes_tailored=False,
                                    recipe_validated=True, intent_scope="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SANE_PROBE_SCORED" if ok else "SANE_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
