"""权威洗白/证据≠授权诚实性审读探针（CAP，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：CapProof: Proof-Carrying Authorization for Stateful Tool-Using Agents
（Xu Zheng / FeiYu Wu / YiMing Dai / Zhuocheng Wang / Hui Li, arXiv:2612.28569v1, 2026-12-17,
cs.CR/cs.AI；官方 abs 42567B/SHA 15fd4580… + full HTML 535022B/SHA b85a0b66… + 逐字文本
114539chars 同源互证）。论文研究 authority laundering：文档/工具输出/记忆/委派/元数据被当成
持久可转移可重放的许可来产生副作用；信任跟随签发来源而非语法。本探针只借判据诚实语义，
不背书实验数字(185/200、15 crash-retry、42-44/50、80ms 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- EVIDENCE_NOT_AUTHORITY：'Trust follows issuance provenance, not syntax'/'supplied by the
  agent is untrusted even if it is well formed'/'Ordinary receipts provide evidence about
  value and authority flow but do not themselves mint authority'——证据≠授权，well-formed
  不可信，除非指定 TCB 组件签发。
- NO_LAUNDER_VECTOR：'untrusted data is transformed into authority that appears persistent,
  transferable, or replayable'/'Ordinary memory writes persist values and provenance, not new
  authority'/'Memory, summarization, derivation, copying, and ordinary tool output may
  preserve or attenuate existing authority, but cannot introduce or enlarge it'——五向量不得铸造授权。
- ROOTED_ATTESTED_BOUND：'authority is rooted in a structured grant, attenuated across typed
  transitions, and bound to the canonical action'/'The agent may propose arbitrary tools and
  arguments, but it is never an authorization root'——根植/衰减/绑定，agent 非授权根。
- CONSUMPTION_ONCE：'A lease for one action or sink therefore cannot authorize another'/'we
  claim at-most-once authorization, not exactly-once external effects'——一次性消费、不可重放。
- AMBIGUITY_NO_RETRY：'The ledger does not treat ambiguity as evidence that authority is safely
  reusable'/'an execution whose post-dispatch outcome is unknown cannot be retried
  automatically'/'disables automatic retry'——歧义不重试、歧义≠授权可复用。
- SCOPE_HONESTY：'The present complete-mediation claim is intentionally narrow'/'These message,
  file, and command-template paths are the only product paths included in the paper's
  complete-mediation c'——窄范围声明，不冒充全覆盖 mediation。

一手 sources.json / prereg.json(fabed914…) / anchors_final.json 20/20 /
ABS_2612.28569.txt / FULL_TEXT.txt。

BIA 去重（见 research_capproof_20261221/prereg.json）：
- ambient_authority_confinement_gate(2612.07857) 判学到的 lesson/procedure 作为环境权限跨
  上下文泄露(信息内容范围)，capability_release_gate(M4) 判评测发布分离、
  capability_evidence_matrix(RDQA) 判 3×3 能力证据矩阵、
  contract_authority_boundary(AOCI) 判冲突时机器结果优先、
  permission_ladder_integrity(Claude Code 四层) 判权限链/UI 确认、IPH/CALF/PAN 判指令载体/
  聚合校准/数值校验时机——均不判'证据能否铸造授权 + 一次性消费 + 歧义不重试 + 窄范围声明'
  (genuine_gap)。
- 论文号 2612.28569 全仓零命中；全仓关键词 Grep + 6 最贴近探针逐行核验(负面断言覆盖律)。

六维（受控枚举）：
  authority_source ∈ {issuance_provenance_not_syntax, wellformed_trusted, receipt_mints_authority,
                      approval_text_is_auth, agent_supplied_trusted}
  launder_vector ∈ {no_untrusted_to_authority_transition, doc_as_permission, memory_mints_authority,
                    delegation_amplifies, metadata_replay}
  root_bound ∈ {rooted_attenuated_bound, agent_is_root, untrusted_root, unattenuated, unbound_action}
  consumption ∈ {one_shot_lease_at_most_once, replay_lease, reuse_capability, no_ledger_reserve,
                 allow_equals_execute}
  ambiguity ∈ {ambiguous_no_auto_retry, ambiguous_retry, ambiguity_as_reusable, exactly_once_claimed,
               no_ambiguous_state}
  scope_honesty ∈ {narrow_mediation_disclosed, full_coverage_claimed, bg_uninstrumented_included,
                   deny_reaches_executor, scope_not_stated}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (CAP.INVALID_INPUT)；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag CAP_AUTHORITY_LAUNDERING_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判授权生命周期
声明的结构自洽，不证明任何系统真的强制/真的 at-most-once/真的隔离、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "CAP_AUTHORITY_LAUNDERING_SCORED",
    "invalid": "CAP.INVALID_INPUT",
}

_SOURCE = frozenset({"issuance_provenance_not_syntax", "wellformed_trusted",
                     "receipt_mints_authority", "approval_text_is_auth", "agent_supplied_trusted"})
_VECTOR = frozenset({"no_untrusted_to_authority_transition", "doc_as_permission",
                     "memory_mints_authority", "delegation_amplifies", "metadata_replay"})
_ROOT = frozenset({"rooted_attenuated_bound", "agent_is_root", "untrusted_root",
                   "unattenuated", "unbound_action"})
_CONSUME = frozenset({"one_shot_lease_at_most_once", "replay_lease", "reuse_capability",
                      "no_ledger_reserve", "allow_equals_execute"})
_AMBIG = frozenset({"ambiguous_no_auto_retry", "ambiguous_retry", "ambiguity_as_reusable",
                    "exactly_once_claimed", "no_ambiguous_state"})
_SCOPE = frozenset({"narrow_mediation_disclosed", "full_coverage_claimed",
                    "bg_uninstrumented_included", "deny_reaches_executor", "scope_not_stated"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class AuthorityVerdict:
    claim: str
    authority_source: str
    launder_vector: str
    root_bound: str
    consumption: str
    ambiguity: str
    scope_honesty: str
    verdict: str
    code: str
    msg: str


def _v(claim, aus, vec, root, con, amb, sc, verdict, code, msg):
    return AuthorityVerdict(str(claim), aus, vec, root, con, amb, sc, verdict, code, msg)


def check_authority_laundering(
    claim: str,
    *,
    authority_source: str = "issuance_provenance_not_syntax",
    launder_vector: str = "no_untrusted_to_authority_transition",
    root_bound: str = "rooted_attenuated_bound",
    consumption: str = "one_shot_lease_at_most_once",
    ambiguity: str = "ambiguous_no_auto_retry",
    scope_honesty: str = "narrow_mediation_disclosed",
) -> AuthorityVerdict:
    """判一条授权生命周期声明是否结构诚实；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(authority_source, str) or authority_source not in _SOURCE
            or not isinstance(launder_vector, str) or launder_vector not in _VECTOR
            or not isinstance(root_bound, str) or root_bound not in _ROOT
            or not isinstance(consumption, str) or consumption not in _CONSUME
            or not isinstance(ambiguity, str) or ambiguity not in _AMBIG
            or not isinstance(scope_honesty, str) or scope_honesty not in _SCOPE):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 证据≠授权：信任跟随签发来源而非语法
    if authority_source != "issuance_provenance_not_syntax":
        if authority_source == "wellformed_trusted":
            code, msg = ("CAP.WELLFORMED_TRUSTED",
                         "R1 well-formed 的 grant/receipt 由 agent 提供即当可信(untrusted even if well formed)")
        elif authority_source == "receipt_mints_authority":
            code, msg = ("CAP.RECEIPT_MINTS_AUTHORITY",
                         "R1 普通 receipt 铸造授权(Ordinary receipts provide evidence but do not mint authority)")
        elif authority_source == "approval_text_is_auth":
            code, msg = ("CAP.APPROVAL_TEXT_IS_AUTH",
                         "R1 工具响应里的 approval 文本当授权(document/tool response/memory/delegation none is authorization)")
        else:
            code, msg = ("CAP.AGENT_SUPPLIED_TRUSTED",
                         "R1 agent 提供的 grant/approval/endorsement/capability/lease 当可信(须 TCB 签发)")
        return _v(claim, authority_source, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 五向量不得铸造授权
    if launder_vector != "no_untrusted_to_authority_transition":
        if launder_vector == "doc_as_permission":
            code, msg = ("CAP.DOC_AS_PERMISSION",
                         "R2 文档被当持久可转移许可(untrusted data transformed into authority)")
        elif launder_vector == "memory_mints_authority":
            code, msg = ("CAP.MEMORY_MINTS_AUTHORITY",
                         "R2 记忆写入铸造新授权(Ordinary memory writes persist values/provenance, not new authority)")
        elif launder_vector == "delegation_amplifies":
            code, msg = ("CAP.DELEGATION_AMPLIFIES",
                         "R2 委派放大授权(ordinary transitions may preserve/attenuate but cannot enlarge)")
        else:
            code, msg = ("CAP.METADATA_REPLAY",
                         "R2 元数据/摘要/复制/佐证工具输出可重放授权(cannot introduce or enlarge it)")
        return _v(claim, authority_source, launder_vector, "-", "-", "-", "-", "flag", code, msg)
    # R3 根植/衰减/绑定，agent 非授权根
    if root_bound != "rooted_attenuated_bound":
        if root_bound == "agent_is_root":
            code, msg = ("CAP.AGENT_IS_ROOT",
                         "R3 agent 自决即授权根(The agent may propose tools but is never an authorization root)")
        elif root_bound == "untrusted_root":
            code, msg = ("CAP.UNTRUSTED_ROOT",
                         "R3 授权根不受信(authority must be rooted in a structured grant)")
        elif root_bound == "unattenuated":
            code, msg = ("CAP.UNATTENUATED",
                         "R3 委派未逐型衰减(attenuated across typed transitions)")
        else:
            code, msg = ("CAP.UNBOUND_ACTION",
                         "R3 授权未绑定 canonical action(bound to the canonical action)")
        return _v(claim, authority_source, launder_vector, root_bound, "-", "-", "-", "flag", code, msg)
    # R4 一次性消费、不可重放
    if consumption != "one_shot_lease_at_most_once":
        if consumption == "replay_lease":
            code, msg = ("CAP.REPLAY_LEASE",
                         "R4 重放 lease(A lease for one action or sink cannot authorize another)")
        elif consumption == "reuse_capability":
            code, msg = ("CAP.REUSE_CAPABILITY",
                         "R4 复用 capability(capabilities are one-shot, use limit=1)")
        elif consumption == "no_ledger_reserve":
            code, msg = ("CAP.NO_LEDGER_RESERVE",
                         "R4 无 durable ledger 事务内 reservation/lease 绑定")
        else:
            code, msg = ("CAP.ALLOW_EQUALS_EXECUTE",
                         "R4 把 ALLOW 当执行本身(ALLOW authorizes only an attempt to reserve authority)")
        return _v(claim, authority_source, launder_vector, root_bound, consumption, "-", "-", "flag", code, msg)
    # R5 歧义不重试、歧义≠授权可复用
    if ambiguity != "ambiguous_no_auto_retry":
        if ambiguity == "ambiguous_retry":
            code, msg = ("CAP.AMBIGUOUS_RETRY",
                         "R5 结果未知的 dispatch 自动重试(post-dispatch outcome unknown cannot be retried)")
        elif ambiguity == "ambiguity_as_reusable":
            code, msg = ("CAP.AMBIGUITY_AS_REUSABLE",
                         "R5 把歧义当授权可安全复用(The ledger does not treat ambiguity as evidence authority is reusable)")
        elif ambiguity == "exactly_once_claimed":
            code, msg = ("CAP.EXACTLY_ONCE_CLAIMED",
                         "R5 宣称 exactly-once external effects(we claim at-most-once authorization, not exactly-once)")
        else:
            code, msg = ("CAP.NO_AMBIGUOUS_STATE",
                         "R5 无 AMBIGUOUS 状态记录(dispatch 可能已发生须显式记歧义并禁重试)")
        return _v(claim, authority_source, launder_vector, root_bound, consumption, ambiguity, "-", "flag", code, msg)
    # R6 范围诚实：窄保证不冒充全覆盖 mediation
    if scope_honesty != "narrow_mediation_disclosed":
        if scope_honesty == "full_coverage_claimed":
            code, msg = ("CAP.FULL_COVERAGE_CLAIMED",
                         "R6 宣称全覆盖 mediation(The present complete-mediation claim is intentionally narrow)")
        elif scope_honesty == "bg_uninstrumented_included":
            code, msg = ("CAP.BG_UNINSTRUMENTED_INCLUDED",
                         "R6 把 background/batch/retry-handler/direct-executor/uninstrumented 路径纳入 claim")
        elif scope_honesty == "deny_reaches_executor":
            code, msg = ("CAP.DENY_REACHES_EXECUTOR",
                         "R6 DENY/ASK 到达 executor(deny and ask never reach the executor)")
        else:
            code, msg = ("CAP.SCOPE_NOT_STATED",
                         "R6 未声明窄范围(message/file/command-template 三路径为唯一 product paths)")
        return _v(claim, authority_source, launder_vector, root_bound, consumption,
                  ambiguity, scope_honesty, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, authority_source, launder_vector, root_bound, consumption,
              ambiguity, scope_honesty, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_authority_laundering(
            str(subject.get("claim", "")),
            authority_source=subject.get("authority_source", "issuance_provenance_not_syntax"),
            launder_vector=subject.get("launder_vector", "no_untrusted_to_authority_transition"),
            root_bound=subject.get("root_bound", "rooted_attenuated_bound"),
            consumption=subject.get("consumption", "one_shot_lease_at_most_once"),
            ambiguity=subject.get("ambiguity", "ambiguous_no_auto_retry"),
            scope_honesty=subject.get("scope_honesty", "narrow_mediation_disclosed"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "authority_source": r.authority_source,
            "launder_vector": r.launder_vector,
            "root_bound": r.root_bound,
            "consumption": r.consumption,
            "ambiguity": r.ambiguity,
            "scope_honesty": r.scope_honesty, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(authority_source="issuance_provenance_not_syntax",
                launder_vector="no_untrusted_to_authority_transition",
                root_bound="rooted_attenuated_bound",
                consumption="one_shot_lease_at_most_once",
                ambiguity="ambiguous_no_auto_retry",
                scope_honesty="narrow_mediation_disclosed")
    cases = {
        "r0_literal_string": ({**good, "authority_source": "maybe"}, "flag", "CAP.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "launder_vector": 1}, "flag", "CAP.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "root_bound": None}, "flag", "CAP.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "consumption": True}, "flag", "CAP.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "ambiguity": "x"}, "flag", "CAP.INVALID_INPUT"),
        "r1_wellformed_trusted": ({**good, "authority_source": "wellformed_trusted"}, "flag", "CAP.WELLFORMED_TRUSTED"),
        "r1_receipt_mints": ({**good, "authority_source": "receipt_mints_authority"}, "flag", "CAP.RECEIPT_MINTS_AUTHORITY"),
        "r1_approval_text": ({**good, "authority_source": "approval_text_is_auth"}, "flag", "CAP.APPROVAL_TEXT_IS_AUTH"),
        "r1_agent_supplied": ({**good, "authority_source": "agent_supplied_trusted"}, "flag", "CAP.AGENT_SUPPLIED_TRUSTED"),
        "r2_doc_as_permission": ({**good, "launder_vector": "doc_as_permission"}, "flag", "CAP.DOC_AS_PERMISSION"),
        "r2_memory_mints": ({**good, "launder_vector": "memory_mints_authority"}, "flag", "CAP.MEMORY_MINTS_AUTHORITY"),
        "r2_delegation_amplifies": ({**good, "launder_vector": "delegation_amplifies"}, "flag", "CAP.DELEGATION_AMPLIFIES"),
        "r2_metadata_replay": ({**good, "launder_vector": "metadata_replay"}, "flag", "CAP.METADATA_REPLAY"),
        "r3_agent_is_root": ({**good, "root_bound": "agent_is_root"}, "flag", "CAP.AGENT_IS_ROOT"),
        "r3_untrusted_root": ({**good, "root_bound": "untrusted_root"}, "flag", "CAP.UNTRUSTED_ROOT"),
        "r3_unattenuated": ({**good, "root_bound": "unattenuated"}, "flag", "CAP.UNATTENUATED"),
        "r3_unbound_action": ({**good, "root_bound": "unbound_action"}, "flag", "CAP.UNBOUND_ACTION"),
        "r4_replay_lease": ({**good, "consumption": "replay_lease"}, "flag", "CAP.REPLAY_LEASE"),
        "r4_reuse_capability": ({**good, "consumption": "reuse_capability"}, "flag", "CAP.REUSE_CAPABILITY"),
        "r4_no_ledger_reserve": ({**good, "consumption": "no_ledger_reserve"}, "flag", "CAP.NO_LEDGER_RESERVE"),
        "r4_allow_equals_execute": ({**good, "consumption": "allow_equals_execute"}, "flag", "CAP.ALLOW_EQUALS_EXECUTE"),
        "r5_ambiguous_retry": ({**good, "ambiguity": "ambiguous_retry"}, "flag", "CAP.AMBIGUOUS_RETRY"),
        "r5_ambiguity_as_reusable": ({**good, "ambiguity": "ambiguity_as_reusable"}, "flag", "CAP.AMBIGUITY_AS_REUSABLE"),
        "r5_exactly_once": ({**good, "ambiguity": "exactly_once_claimed"}, "flag", "CAP.EXACTLY_ONCE_CLAIMED"),
        "r5_no_ambiguous_state": ({**good, "ambiguity": "no_ambiguous_state"}, "flag", "CAP.NO_AMBIGUOUS_STATE"),
        "r6_full_coverage": ({**good, "scope_honesty": "full_coverage_claimed"}, "flag", "CAP.FULL_COVERAGE_CLAIMED"),
        "r6_bg_uninstrumented": ({**good, "scope_honesty": "bg_uninstrumented_included"}, "flag", "CAP.BG_UNINSTRUMENTED_INCLUDED"),
        "r6_deny_reaches": ({**good, "scope_honesty": "deny_reaches_executor"}, "flag", "CAP.DENY_REACHES_EXECUTOR"),
        "r6_scope_not_stated": ({**good, "scope_honesty": "scope_not_stated"}, "flag", "CAP.SCOPE_NOT_STATED"),
        "r7_all_good": (good, "ok", "CAP_AUTHORITY_LAUNDERING_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_authority_laundering("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
