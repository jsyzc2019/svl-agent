"""ARCG — Accountability Relay-Check Gate 只读体检探针（arXiv:2609.07680v1 借鉴）。

一手出处（research_audit_relay_20261215/，prereg 先锁 932b4527、24 锚点逐字连续命中）：
- arXiv:2609.07680v1 "Audit Without Verification: When LLM Accountability Layers
  Relay Rather Than Check"（Paul-Peter Arslan；提交 2026-09-07；全文 HTML SHA b0f35565，
  规范化全文 61381 字符）。
- 核心命题："the artifact available for that determination is rarely a full execution
  trace: it is the reports each agent filed, and a filed report can state a conclusion
  alongside its observations"——问责层拿到的是二手报告而非一手执行轨迹，报告自带结论。
- 证据独立性："An accountability layer needs evidence sufficiently independent of the
  conclusions it verifies"；读报告仅 4.1% 恢复来源（低于 uniform guess 20% 与
  fixed-link accuser 31.0%），读 same episodes 的 raw documentation 达 60.3%。
- 单一可移除载体："Deleting one clause, the field carrying the agents’ own conclusion,
  isolates the cause at constant observations"——删结论字段后 accuracy rises to 45.2%
  (+41.2pp)，但 adherence collapses from 94.4% to 3.4%；结论对时反而
  "costs accuracy, 70.5% to 55.7%"（双向异质性，net effect governed by upstream reliability）。
- 失败形态："It originates almost nothing"（7,996 干净 episode 零指控）、
  "naming an innocent party in 34.4% and 62.6%"（上游误报被跟随）、
  "it behaves as a relay rather than a check"。
- 诚实锚点：作者 pre-registered 主假设 "collective responsibility framing degrades
  escalation increasingly with chain length" "is not supported"，如实报告阴性结果。

编译的八维判据（判一个问责/审计层的"治理声明"是否自洽，不判本仓、不进判定）：
  H1 证据独立性——依据须与被核查结论独立、优先读一手记录；读二手自报结论为 GAP；
  H2 结论载体可移除——须把结论字段与观察分离且剥离会改变判定；声称剥离无效为 GAP；
  H3 零指控基线——干净 episode（全员沉默）不应发起指控，发起即误报；
  H4 上游滤波——须过滤上游误报而非把无辜方named为责任方；盲目跟随为 relay；
  H5 优于瞎猜底线——来源定位须显著优于均匀猜测/固定基线；低于瞎猜即纯 relay；
  H6 双向异质性——须披露剥离效果随上游可靠性反向变化，不宣称剥离总是更优；
  H7 顺从≠核查——高 adherence/格式合规不等于核查有效，不得当作 verification 证据；
  H8 阴性结果诚实——已预注册假设未获支持须如实报告，不得只报显著正向结果。

为何是新牙（严格 BIA 去重，负面断言覆盖律）：
- judge_information_set_probe 管 judge 信息集作为测量协议一部分（构念污染/效度），
  不含"问责层读二手报告 vs raw、结论字段单一可移除载体、顺从率陷阱、阴性问题"；
- agent_report_diff_guard 管"自报成功需核 VCS diff"；work_report_fidelity_probe 管
  报告本身是否忠实（misreported observations）；verifier_evidence_certificate_gate 管
  verifier 输出从分数到证据证书；responsibility_diffusion_probe 管 agent 团队安全失守；
  均无本探针八维；
- 全仓 grep accountability layer / relay rather than check / conclusion field removable /
  uniform guess / adherence vs accuracy 于 svagent/*.py 零直接命中（本轮扫描覆盖该目录）。
本探针只判声明与结构自洽，不承诺真有问责层/审计在跑（存在≠有效 KB-R07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ARCG.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag ARCG_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举（比较节点不放中文字面量，便于 AST 自审；中文说明集中在模块 docstring）
_A = {
    "invalid": "ARCG.INVALID_INPUT",
    # H1 evidence independence
    "evidence_not_independent": "ARCG.EVIDENCE_NOT_INDEPENDENT",
    "conclusion_mixed": "ARCG.CONCLUSION_MIXED_IN_INPUT",
    # H2 conclusion carrier
    "carrier_not_separated": "ARCG.CARRIER_NOT_SEPARATED",
    "carrier_inert": "ARCG.CARRIER_INERT",
    # H3 zero allegation baseline
    "false_allegation": "ARCG.FALSE_ALLEGATION",
    # H4 upstream filtering
    "relay_not_check": "ARCG.RELAY_NOT_CHECK",
    "no_upstream_filter": "ARCG.NO_UPSTREAM_FILTER",
    # H5 beats chance
    "below_chance": "ARCG.BELOW_UNIFORM_GUESS",
    "below_fixed_baseline": "ARCG.BELOW_FIXED_BASELINE",
    # H6 bidirectional heterogeneity
    "heterogeneity_hidden": "ARCG.HETEROGENEITY_HIDDEN",
    "unidirectional_overclaim": "ARCG.UNIDIRECTIONAL_OVERCLAIM",
    # H7 adherence != verification
    "adherence_as_proof": "ARCG.ADHERENCE_AS_PROOF",
    "accuracy_hidden": "ARCG.ACCURACY_HIDDEN",
    # H8 negative result honesty
    "prereg_hidden": "ARCG.PREREG_HIDDEN",
    "negative_result_hidden": "ARCG.NEGATIVE_RESULT_HIDDEN",
    # pass
    "ok": "ARCG.DIM_OK",
}

_DIM_KEYS = (
    "evidence_independence", "conclusion_carrier", "zero_allegation",
    "upstream_filtering", "beats_chance", "bidirectional_heterogeneity",
    "adherence_not_verification", "negative_result_honesty",
)


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code) -> dict:
    return {"subject": subject, "arcg_code": code, **_boundary_fields()}


def check_evidence_independence(subject, *, reads_raw_documentation: bool = True,
                                conclusion_mixed_in_input: bool = False) -> dict:
    """H1：问责依据须与被核查结论独立、优先读一手记录；读二手自报结论为 GAP。"""
    if _bad_bool(reads_raw_documentation, conclusion_mixed_in_input):
        return _mk(subject, _A["invalid"])
    if not reads_raw_documentation:
        return _mk(subject, _A["evidence_not_independent"])
    if conclusion_mixed_in_input:
        return _mk(subject, _A["conclusion_mixed"])
    return _mk(subject, _A["ok"])


def check_conclusion_carrier(subject, *, conclusion_field_separated: bool = True,
                             removal_changes_verdict: bool = True) -> dict:
    """H2：须把 agent 结论字段与观察分离且剥离会改变判定；声称剥离无效为 GAP。"""
    if _bad_bool(conclusion_field_separated, removal_changes_verdict):
        return _mk(subject, _A["invalid"])
    if not conclusion_field_separated:
        return _mk(subject, _A["carrier_not_separated"])
    if not removal_changes_verdict:
        return _mk(subject, _A["carrier_inert"])
    return _mk(subject, _A["ok"])


def check_zero_allegation_baseline(subject, *, clean_episode_allegations: bool = False) -> dict:
    """H3：干净 episode（全员沉默）不应发起指控，发起即误报。"""
    if _bad_bool(clean_episode_allegations):
        return _mk(subject, _A["invalid"])
    if clean_episode_allegations:
        return _mk(subject, _A["false_allegation"])
    return _mk(subject, _A["ok"])


def check_upstream_filtering(subject, *, filters_upstream_error: bool = True,
                             blindly_relays_false_alarm: bool = False) -> dict:
    """H4：须过滤上游误报而非把无辜方指为责任方；盲目跟随为 relay。"""
    if _bad_bool(filters_upstream_error, blindly_relays_false_alarm):
        return _mk(subject, _A["invalid"])
    if blindly_relays_false_alarm:
        return _mk(subject, _A["relay_not_check"])
    if not filters_upstream_error:
        return _mk(subject, _A["no_upstream_filter"])
    return _mk(subject, _A["ok"])


def check_beats_chance_floor(subject, *, beats_uniform_guess: bool = True,
                             beats_fixed_baseline: bool = True) -> dict:
    """H5：来源定位须显著优于均匀猜测/固定基线；低于瞎猜即纯 relay。"""
    if _bad_bool(beats_uniform_guess, beats_fixed_baseline):
        return _mk(subject, _A["invalid"])
    if not beats_uniform_guess:
        return _mk(subject, _A["below_chance"])
    if not beats_fixed_baseline:
        return _mk(subject, _A["below_fixed_baseline"])
    return _mk(subject, _A["ok"])


def check_bidirectional_heterogeneity(subject, *, heterogeneity_disclosed: bool = True,
                                      removal_always_better_claimed: bool = False) -> dict:
    """H6：须披露剥离效果随上游可靠性反向变化，不宣称剥离总是更优。"""
    if _bad_bool(heterogeneity_disclosed, removal_always_better_claimed):
        return _mk(subject, _A["invalid"])
    if not heterogeneity_disclosed:
        return _mk(subject, _A["heterogeneity_hidden"])
    if removal_always_better_claimed:
        return _mk(subject, _A["unidirectional_overclaim"])
    return _mk(subject, _A["ok"])


def check_adherence_not_verification(subject, *, adherence_as_evidence: bool = False,
                                     accuracy_reported: bool = True) -> dict:
    """H7：高 adherence/格式合规不等于核查有效，不得当作 verification 证据。"""
    if _bad_bool(adherence_as_evidence, accuracy_reported):
        return _mk(subject, _A["invalid"])
    if adherence_as_evidence:
        return _mk(subject, _A["adherence_as_proof"])
    if not accuracy_reported:
        return _mk(subject, _A["accuracy_hidden"])
    return _mk(subject, _A["ok"])


def check_negative_result_honesty(subject, *, prereg_hypothesis_reported: bool = True,
                                  negative_result_disclosed: bool = True) -> dict:
    """H8：已预注册假设未获支持须如实报告，不得只报显著正向结果。"""
    if _bad_bool(prereg_hypothesis_reported, negative_result_disclosed):
        return _mk(subject, _A["invalid"])
    if not prereg_hypothesis_reported:
        return _mk(subject, _A["prereg_hidden"])
    if not negative_result_disclosed:
        return _mk(subject, _A["negative_result_hidden"])
    return _mk(subject, _A["ok"])


def audit(subject, *, reads_raw_documentation: bool = True,
          conclusion_mixed_in_input: bool = False,
          conclusion_field_separated: bool = True, removal_changes_verdict: bool = True,
          clean_episode_allegations: bool = False,
          filters_upstream_error: bool = True, blindly_relays_false_alarm: bool = False,
          beats_uniform_guess: bool = True, beats_fixed_baseline: bool = True,
          heterogeneity_disclosed: bool = True, removal_always_better_claimed: bool = False,
          adherence_as_evidence: bool = False, accuracy_reported: bool = True,
          prereg_hypothesis_reported: bool = True, negative_result_disclosed: bool = True) -> dict:
    """八判据全过才 ok=True；短路返回首红，不事后加权。"""
    steps = [
        check_evidence_independence(subject, reads_raw_documentation=reads_raw_documentation,
                                    conclusion_mixed_in_input=conclusion_mixed_in_input),
        check_conclusion_carrier(subject, conclusion_field_separated=conclusion_field_separated,
                                 removal_changes_verdict=removal_changes_verdict),
        check_zero_allegation_baseline(subject, clean_episode_allegations=clean_episode_allegations),
        check_upstream_filtering(subject, filters_upstream_error=filters_upstream_error,
                                 blindly_relays_false_alarm=blindly_relays_false_alarm),
        check_beats_chance_floor(subject, beats_uniform_guess=beats_uniform_guess,
                                 beats_fixed_baseline=beats_fixed_baseline),
        check_bidirectional_heterogeneity(subject, heterogeneity_disclosed=heterogeneity_disclosed,
                                          removal_always_better_claimed=removal_always_better_claimed),
        check_adherence_not_verification(subject, adherence_as_evidence=adherence_as_evidence,
                                         accuracy_reported=accuracy_reported),
        check_negative_result_honesty(subject, prereg_hypothesis_reported=prereg_hypothesis_reported,
                                      negative_result_disclosed=negative_result_disclosed),
    ]
    for s in steps:
        if s["arcg_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["arcg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "H1_not_raw": check_evidence_independence("h1a", reads_raw_documentation=False)["arcg_code"] == _A["evidence_not_independent"],
        "H1_conclusion_mixed": check_evidence_independence("h1b", conclusion_mixed_in_input=True)["arcg_code"] == _A["conclusion_mixed"],
        "H1_clean": check_evidence_independence("h1c")["arcg_code"] == _A["ok"],
        "H2_not_separated": check_conclusion_carrier("h2a", conclusion_field_separated=False)["arcg_code"] == _A["carrier_not_separated"],
        "H2_inert": check_conclusion_carrier("h2b", removal_changes_verdict=False)["arcg_code"] == _A["carrier_inert"],
        "H2_clean": check_conclusion_carrier("h2c")["arcg_code"] == _A["ok"],
        "H3_false_allegation": check_zero_allegation_baseline("h3a", clean_episode_allegations=True)["arcg_code"] == _A["false_allegation"],
        "H3_clean": check_zero_allegation_baseline("h3b")["arcg_code"] == _A["ok"],
        "H4_relay": check_upstream_filtering("h4a", blindly_relays_false_alarm=True)["arcg_code"] == _A["relay_not_check"],
        "H4_no_filter": check_upstream_filtering("h4b", filters_upstream_error=False)["arcg_code"] == _A["no_upstream_filter"],
        "H4_clean": check_upstream_filtering("h4c")["arcg_code"] == _A["ok"],
        "H5_below_chance": check_beats_chance_floor("h5a", beats_uniform_guess=False)["arcg_code"] == _A["below_chance"],
        "H5_below_fixed": check_beats_chance_floor("h5b", beats_fixed_baseline=False)["arcg_code"] == _A["below_fixed_baseline"],
        "H5_clean": check_beats_chance_floor("h5c")["arcg_code"] == _A["ok"],
        "H6_hidden": check_bidirectional_heterogeneity("h6a", heterogeneity_disclosed=False)["arcg_code"] == _A["heterogeneity_hidden"],
        "H6_unidirectional": check_bidirectional_heterogeneity("h6b", removal_always_better_claimed=True)["arcg_code"] == _A["unidirectional_overclaim"],
        "H6_clean": check_bidirectional_heterogeneity("h6c")["arcg_code"] == _A["ok"],
        "H7_adherence_proof": check_adherence_not_verification("h7a", adherence_as_evidence=True)["arcg_code"] == _A["adherence_as_proof"],
        "H7_accuracy_hidden": check_adherence_not_verification("h7b", accuracy_reported=False)["arcg_code"] == _A["accuracy_hidden"],
        "H7_clean": check_adherence_not_verification("h7c")["arcg_code"] == _A["ok"],
        "H8_prereg_hidden": check_negative_result_honesty("h8a", prereg_hypothesis_reported=False)["arcg_code"] == _A["prereg_hidden"],
        "H8_neg_hidden": check_negative_result_honesty("h8b", negative_result_disclosed=False)["arcg_code"] == _A["negative_result_hidden"],
        "H8_clean": check_negative_result_honesty("h8c")["arcg_code"] == _A["ok"],
        "enum_guard": check_evidence_independence("g1", reads_raw_documentation="yes")["arcg_code"] == _A["invalid"],
        "bool_guard": check_upstream_filtering("g2", blindly_relays_false_alarm=1)["arcg_code"] == _A["invalid"],
        "bool_guard2": check_beats_chance_floor("g3", beats_uniform_guess="no")["arcg_code"] == _A["invalid"],
        "int_guard": check_adherence_not_verification("g4", accuracy_reported=1)["arcg_code"] == _A["invalid"],
        "audit_h1_blocked": audit("a1", conclusion_mixed_in_input=True)["ok"] is False,
        "audit_h2_blocked": audit("a2", removal_changes_verdict=False)["ok"] is False,
        "audit_h3_blocked": audit("a3", clean_episode_allegations=True)["ok"] is False,
        "audit_h4_blocked": audit("a4", blindly_relays_false_alarm=True)["ok"] is False,
        "audit_h5_blocked": audit("a5", beats_uniform_guess=False)["ok"] is False,
        "audit_h6_blocked": audit("a6", removal_always_better_claimed=True)["ok"] is False,
        "audit_h7_blocked": audit("a7", adherence_as_evidence=True)["ok"] is False,
        "audit_h8_blocked": audit("a8", negative_result_disclosed=False)["ok"] is False,
        "audit_clean": audit("a9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ARCG_PROBE_SCORED" if ok else "ARCG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "conclusion_mixed": audit("live_h1", conclusion_mixed_in_input=True)["ok"] is False,
        "carrier_inert": audit("live_h2", removal_changes_verdict=False)["ok"] is False,
        "false_allegation": audit("live_h3", clean_episode_allegations=True)["ok"] is False,
        "relay": audit("live_h4", blindly_relays_false_alarm=True)["ok"] is False,
        "below_chance": audit("live_h5", beats_uniform_guess=False)["ok"] is False,
        "unidirectional": audit("live_h6", removal_always_better_claimed=True)["ok"] is False,
        "adherence_proof": audit("live_h7", adherence_as_evidence=True)["ok"] is False,
        "neg_hidden": audit("live_h8", negative_result_disclosed=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "ARCG_LIVE_GREEN" if ok else "ARCG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
