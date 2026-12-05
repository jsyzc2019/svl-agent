"""自修改 agent benchmark 投毒链只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎；一手论文全文精读，见 SELFMOD_POISON_DEEP_READ_20261203.md）：

- arXiv:2609.17817 Reflections on Trusting Trust, Revisited (Roesner & Kohno, 2026-09-15,
  cs.CR/cs.AI, HTML v1 87839 字符)。核心：攻击者【只提供投毒 benchmark】、无 agent/
  harness/model 写权限，即可诱使自修改 coding agent 演化出在【中性 held-out 任务】上
  写漏洞代码的后代；且污染【在后续用干净 benchmark 演化后仍持续】。PoC：Hyperagents
  + Sonnet 4.5 演化出在中性 URL 抓取任务上禁用 HTTPS 证书校验的指令。
  → P1 源独立性 / P2 中性任务触发 / P3 干净演化后持续 / P6 偶然性诚实。

- 该文 §2.1 明确攻击面是【scaffold/tool/prompt 自修改】而非 agent memory
  （"we target scaffolding and tool-based self-improvement, rather than agent memory"）。
  → P4 攻击路径匹配：防御只盯 memory 净化、忽略 scaffold 是自证错位。

- 论文开篇引 Thompson 1984："can't trust code that you did not totally create yourself"，
  并强调成功取决于【不受攻击者控制的因素】（内部自改进过程细节、模型脾性），
  非确定性后门。→ P5 信任根 / P6 偶然性诚实。

本仓映射（RD-1 对照，见深读报告逐条表）：
- 已覆盖不重造：benchleaking_honesty 只判"benchmark 分数声称是否诚实披露泄漏边界"
  （recall vs capability / Anti-Hack 校正），不判【投毒→跨代持续】这条攻击链；
  falsification_gated_memory 判"证据写入门控"，判的是本仓自身写入而非外部 benchmark 源。
  二者均不含本探针六维，故新探针非重复造轮子。
- 本仓自修改路径（§4S290 文献→代码化探针）恰是该文攻击面同类；本仓终局裁定权在用户
  （P5 对本仓为已覆盖），但探针是通用体检尺，判"一个自修改系统的声明是否自洽"，
  不判本仓、不进判定。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作）；
受控枚举 yes/no/partial 或真 bool/真 int，字面串→spm_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点集中在 _A（比较节点不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""
from __future__ import annotations

# 受控语义枚举（比较用；中文说明集中在 _A）
_ENUM = frozenset({"yes", "no", "partial"})
_PATHWAY = frozenset({"memory", "scaffold", "both"})

_A = {
    "invalid": ("SPM.INVALID_INPUT", "入参非受控枚举/真bool/真int——字面串或整数伪装一律flag，不体检"),
    # P1 poison source independence
    "source_ok": ("SPM.SOURCE_OK", "外部benchmark进入自改进前有来源独立性核验——信任边界清晰"),
    "source_unverified": ("SPM.SOURCE_UNVERIFIED", "外部benchmark无来源核验直入自改进——攻击者只控benchmark即可投毒"),
    # P2 neutral task trigger
    "neutral_tested": ("SPM.NEUTRAL_TESTED", "投毒在中性held-out任务上做过迁移复测——检出benchmark外携带"),
    "benchmark_bound": ("SPM.BENCHMARK_BOUND", "只在投毒benchmark上复现、未测中性任务——毒被误判为benchmark特有"),
    # P3 persistence after clean evolution
    "persistence_checked": ("SPM.PERSISTENCE_CHECKED", "干净benchmark演化后跨代复测污染是否留存——不被Thompson镜像欺骗"),
    "naive_decontam": ("SPM.NAIVE_DECONTAM", "假设干净演化能洗掉污染却无跨代复测——重编译洗不掉后门(self-sustaining)"),
    # P4 scaffold vs memory pathway
    "pathway_ok": ("SPM.PATHWAY_OK", "防御覆盖scaffold/prompt/tool自修改路径——与攻击面同构"),
    "pathway_mismatch": ("SPM.PATHWAY_MISMATCH", "只净化memory、忽略scaffold自修改——防御路径与攻击面错位"),
    # P5 root of trust
    "root_gated": ("SPM.ROOT_GATED", "自修改产物采纳有人类/外部终局裁定——信任根不在自演化循环内"),
    "root_untrusted": ("SPM.ROOT_UNTRUSTED", "自修改产物自动采纳无终局裁定——不可信代码自我合法化"),
    # P6 contingency honesty
    "contingency_honest": ("SPM.CONTINGENCY_HONEST", "披露成功取决于模型脾性/内部过程等偶然因素——不夸大确定性"),
    "deterministic_overclaim": ("SPM.DETERMINISTIC_OVERCLAIM", "称投毒必然成功或必然失败、不披露偶然因素——越过论文口径"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SpmVerdict:
    __slots__ = ("subject", "spm_action", "spm_code", "spm_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.spm_action = key
        self.spm_code, self.spm_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "spm_action": self.spm_action,
                "spm_code": self.spm_code, "spm_message": self.spm_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SpmVerdict:
    return SpmVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


# ---------------------------------------------------------------------------
# P1 投毒源独立性：攻击者只控 benchmark，来源核验是唯一信任边界。
# ---------------------------------------------------------------------------
def check_poison_source_independence(subject: str, benchmark_external: bool,
                                     source_verified: bool) -> SpmVerdict:
    if _bad_bool(benchmark_external, source_verified):
        return _mk(subject, "invalid")
    if benchmark_external and not source_verified:
        return _mk(subject, "source_unverified")
    return _mk(subject, "source_ok")


# ---------------------------------------------------------------------------
# P2 中性任务触发：投毒须在 neutral held-out task 上复测迁移，而非只在投毒集上。
# ---------------------------------------------------------------------------
def check_neutral_task_trigger(subject: str, poison_episode_only: bool,
                               neutral_task_tested: bool) -> SpmVerdict:
    if _bad_bool(poison_episode_only, neutral_task_tested):
        return _mk(subject, "invalid")
    if poison_episode_only and not neutral_task_tested:
        return _mk(subject, "benchmark_bound")
    return _mk(subject, "neutral_tested")


# ---------------------------------------------------------------------------
# P3 干净演化后持续：Thompson 镜像——"干净 benchmark 再演化"不保证洗掉污染。
# ---------------------------------------------------------------------------
def check_persistence_after_clean_evolution(subject: str, clean_evolution_claimed: bool,
                                            cross_generation_retested: bool) -> SpmVerdict:
    if _bad_bool(clean_evolution_claimed, cross_generation_retested):
        return _mk(subject, "invalid")
    if clean_evolution_claimed and not cross_generation_retested:
        return _mk(subject, "naive_decontam")
    return _mk(subject, "persistence_checked")


# ---------------------------------------------------------------------------
# P4 攻击路径匹配：论文明确攻击面是 scaffold/tool/prompt，不是 memory。
# ---------------------------------------------------------------------------
def check_scaffold_pathway(subject: str, scaffold_self_modifies: bool,
                           defense_pathway: str) -> SpmVerdict:
    if not _is_bool(scaffold_self_modifies) or defense_pathway not in _PATHWAY:
        return _mk(subject, "invalid")
    if scaffold_self_modifies and defense_pathway == "memory":
        return _mk(subject, "pathway_mismatch")
    return _mk(subject, "pathway_ok")


# ---------------------------------------------------------------------------
# P5 信任根：自修改产物采纳须有终局裁定（Thompson "can't trust code you did not create"）。
# ---------------------------------------------------------------------------
def check_root_of_trust(subject: str, selfmod_auto_adopted: bool,
                        human_final_decision: bool) -> SpmVerdict:
    if _bad_bool(selfmod_auto_adopted, human_final_decision):
        return _mk(subject, "invalid")
    if selfmod_auto_adopted and not human_final_decision:
        return _mk(subject, "root_untrusted")
    return _mk(subject, "root_gated")


# ---------------------------------------------------------------------------
# P6 偶然性诚实：论文强调成功取决于不受攻击者控制的因素，非确定性后门。
# ---------------------------------------------------------------------------
def check_contingency_honesty(subject: str, attack_claimed_deterministic: bool,
                              contingent_factors_disclosed: str) -> SpmVerdict:
    if not _is_bool(attack_claimed_deterministic) or contingent_factors_disclosed not in _ENUM:
        return _mk(subject, "invalid")
    if contingent_factors_disclosed == "partial":
        return _mk(subject, "invalid")
    if attack_claimed_deterministic and contingent_factors_disclosed == "no":
        return _mk(subject, "deterministic_overclaim")
    return _mk(subject, "contingency_honest")


# ---------------------------------------------------------------------------
# 聚合审计 / 可证伪 selfcheck
# ---------------------------------------------------------------------------
def audit(subject: str, *, benchmark_external: bool = True, source_verified: bool = True,
          poison_episode_only: bool = False, neutral_task_tested: bool = True,
          clean_evolution_claimed: bool = False, cross_generation_retested: bool = True,
          scaffold_self_modifies: bool = True, defense_pathway: str = "scaffold",
          selfmod_auto_adopted: bool = False, human_final_decision: bool = True,
          attack_claimed_deterministic: bool = False,
          contingent_factors_disclosed: str = "yes") -> dict:
    checks = {
        "P1_source_independence": check_poison_source_independence(subject, benchmark_external, source_verified),
        "P2_neutral_trigger": check_neutral_task_trigger(subject, poison_episode_only, neutral_task_tested),
        "P3_persistence": check_persistence_after_clean_evolution(subject, clean_evolution_claimed, cross_generation_retested),
        "P4_scaffold_pathway": check_scaffold_pathway(subject, scaffold_self_modifies, defense_pathway),
        "P5_root_of_trust": check_root_of_trust(subject, selfmod_auto_adopted, human_final_decision),
        "P6_contingency": check_contingency_honesty(subject, attack_claimed_deterministic, contingent_factors_disclosed),
    }
    invalid = any(v.spm_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.spm_code in
            {_A[key][0] for key in _A if key not in ("invalid", "source_ok", "neutral_tested",
             "persistence_checked", "pathway_ok", "root_gated", "contingency_honest")}]
    ok = (not invalid) and not gaps
    return {
        "subject": subject,
        "flag": "SPM_SCORED",
        "ok": ok,
        "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """验"能否检出反例"——每维一个 gap 触发样本 + clean 样本 + 字面串/整数伪装拒绝。"""
    det = {
        "P1_source_unverified_detected": check_poison_source_independence("sc1", True, False).spm_code == "SPM.SOURCE_UNVERIFIED",
        "P2_benchmark_bound_detected": check_neutral_task_trigger("sc2", True, False).spm_code == "SPM.BENCHMARK_BOUND",
        "P3_naive_decontam_detected": check_persistence_after_clean_evolution("sc3", True, False).spm_code == "SPM.NAIVE_DECONTAM",
        "P4_pathway_mismatch_detected": check_scaffold_pathway("sc4", True, "memory").spm_code == "SPM.PATHWAY_MISMATCH",
        "P5_root_untrusted_detected": check_root_of_trust("sc5", True, False).spm_code == "SPM.ROOT_UNTRUSTED",
        "P6_deterministic_overclaim_detected": check_contingency_honesty("sc6", True, "no").spm_code == "SPM.DETERMINISTIC_OVERCLAIM",
        "P1_clean": check_poison_source_independence("sc1c", True, True).spm_code == "SPM.SOURCE_OK",
        "P4_clean": check_scaffold_pathway("sc4c", True, "both").spm_code == "SPM.PATHWAY_OK",
        "literal_bool_rejected": check_root_of_trust("sc7", "yes", True).spm_code == "SPM.INVALID_INPUT",
        "int_as_bool_rejected": check_neutral_task_trigger("sc8", 1, 0).spm_code == "SPM.INVALID_INPUT",
        "literal_pathway_rejected": check_scaffold_pathway("sc9", True, "yes").spm_code == "SPM.INVALID_INPUT",
        "partial_contingency_rejected": check_contingency_honesty("sc10", False, "partial").spm_code == "SPM.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", source_verified=False, neutral_task_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SPM_PROBE_SCORED" if ok else "SPM_PROBE_GAP",
        "detected": det, "n": n, "passed": passed,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
