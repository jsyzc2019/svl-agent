"""逐字重叠记忆化体检探针（VOG）—— 只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-04 精研并借鉴 github.com/gulucaptain/Best-Paper-Writing-Skill v1.2；
整包 SHA256 17accc57…，一手见 BEST_PAPER_WRITING_SKILL_DEEP_READ_20261204.md）：
evals/score_outputs.py + evals/README.md + SKILL.md「Learn structure, never copy」：
  · ref_8gram_overlap = |(draft 8-grams ∩ reference 8-grams) − input 8-grams|：
    与原文的 8-gram 重叠数，且排除输入中已出现的 n-gram（输入豁免——用户提供的事实/
    术语不算记忆化，避免把合理复述误判为抄袭）；
  · ref_longest_run = draft 与 reference 的最长连续公共词串；
  · 「reusing any run of ≥ 6 words from an exemplar is a violation」——学习信息顺序与
    节奏，不复制句子；
  · 记忆化检测是 score_outputs 的一环，与 invented number/citation、check_draft errors
    并列，共同构成 blind-comparison 的确定性评分；
  · anti-leak：5 篇留出论文排除出 exemplar bank，规则文件不含其数字/句子。

本仓去重（全仓 grep 一手核验，见深读报告）：
  benchleaking_honesty 管 benchmark 测试集泄漏进训练数据(recall≠capability)；
  transfer_holdout 管样本外固定复验；forensic_gates_ext5 管 memorization 语义声明；
  claim_wording_ladder 管措辞-证据校准。全仓 grep 最长公共词/longest.*word.*run/
  8gram/输入豁免 零命中。本探针只编译「生成文本与参考的逐字 8-gram/最长连续公共词
  + 输入已有 n-gram 豁免」这个确定性交接面，是尺子不是判定器。

纪律：纯只读；受控枚举 + 真 bool + 真整数，字面串/整数伪装一律 VOG.INVALID_INPUT；
输入为词序列(tuple/list of str)与集合，不读外部文件；短路返回；中文锚点集中 _A；
六字段边界固定；flag VOG_SCORED 不自封 GREEN；selfcheck 可证伪；无 live_regression；
终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": ("VOG.INVALID_INPUT", "入参非受控枚举/真bool/真整数/词序列——字面串或整数伪装一律flag,不体检"),
    # V1 8-gram 重叠（输入豁免）
    "no_memorization": ("VOG.NO_MEMORIZATION", "与参考的8-gram重叠在阈值内(已排除输入已有n-gram)——未逐字复制"),
    "memorized": ("VOG.MEMORIZED", "排除输入后8-gram重叠超阈值——逐字记忆化,违反learn structure never copy"),
    # V2 最长连续公共词
    "run_short": ("VOG.RUN_SHORT", "最长连续公共词串短于阈值——未整句复制"),
    "run_too_long": ("VOG.RUN_TOO_LONG", "最长连续公共词串>=6——复制参考的整段措辞"),
    # V3 输入豁免开关
    "exemption_on": ("VOG.EXEMPTION_ON", "输入已有n-gram被豁免——用户提供的事实/术语不算记忆化"),
    "exemption_off": ("VOG.EXEMPTION_OFF", "未开输入豁免——合理复述输入事实被误判为抄袭"),
    # V4 留出集隔离
    "heldout_excluded": ("VOG.HELDOUT_EXCLUDED", "留出论文不在示例库、规则不含其数字/句子——anti-leak成立"),
    "heldout_leaked": ("VOG.HELDOUT_LEAKED", "留出论文进入示例库或规则——测试集泄漏,评分失真"),
    # V5 阈值合法
    "threshold_valid": ("VOG.THRESHOLD_VALID", "n-gram阶数与最长串阈值是真整数且>0——检测配置合法"),
    "threshold_invalid": ("VOG.THRESHOLD_INVALID", "阈值非真整数或<=0——检测配置非法"),
    # V6 记忆化是评分一环（非唯一判据）
    "one_signal": ("VOG.ONE_SIGNAL", "记忆化与虚构数字/引用/风格错误并列——非唯一判据"),
    "sole_signal": ("VOG.SOLE_SIGNAL", "仅凭逐字重叠下结论——忽略虚构数字等其它判据"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _is_pos_int(v) -> bool:
    return type(v) is int and v > 0


def _is_nonneg_int(v) -> bool:
    return type(v) is int and v >= 0


def _is_words(v) -> bool:
    return isinstance(v, (tuple, list)) and all(type(x) is str for x in v)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "vog_code": code, "vog_message": msg}


def _grams(words, n):
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def _longest_run(a, b):
    ref = " " + " ".join(b) + " "
    best = 0
    for i in range(len(a)):
        k = best + 1
        while i + k <= len(a) and (" " + " ".join(a[i:i + k]) + " ") in ref:
            best = k
            k += 1
    return best


def check_overlap(subject, *, draft=(), reference=(), prompt=(), n=8,
                  max_overlap=0, exemption_on=True) -> dict:
    """V1/V3：排除输入已有 n-gram 后的 8-gram 重叠；未开豁免判失败。"""
    if not (_is_words(draft) and _is_words(reference) and _is_words(prompt)) or \
            not _is_pos_int(n) or not _is_nonneg_int(max_overlap) or \
            type(exemption_on) is not bool:
        return _mk(subject, "invalid")
    if not exemption_on:
        return _mk(subject, "exemption_off")
    g_draft, g_ref, g_prompt = _grams(draft, n), _grams(reference, n), _grams(prompt, n)
    overlap = len((g_draft & g_ref) - g_prompt)
    return _mk(subject, "memorized" if overlap > max_overlap else "no_memorization")


def check_longest_run(subject, *, draft=(), reference=(), limit=6) -> dict:
    """V2：最长连续公共词串 >= limit 判复制。"""
    if not (_is_words(draft) and _is_words(reference)) or not _is_pos_int(limit):
        return _mk(subject, "invalid")
    return _mk(subject, "run_too_long" if _longest_run(draft, reference) >= limit else "run_short")


def check_heldout(subject, *, heldout_in_bank=False, rule_mentions_heldout=False) -> dict:
    """V4：留出论文不得进示例库，规则不得含其数字/句子。"""
    if _bad_bool(heldout_in_bank, rule_mentions_heldout):
        return _mk(subject, "invalid")
    return _mk(subject, "heldout_leaked" if (heldout_in_bank or rule_mentions_heldout)
               else "heldout_excluded")


def check_threshold(subject, *, n=8, run_limit=6) -> dict:
    """V5：n-gram 阶数与最长串阈值是真整数且 >0。"""
    if not (_is_pos_int(n) and _is_pos_int(run_limit)):
        return _mk(subject, "invalid")
    return _mk(subject, "threshold_valid")


def check_one_signal(subject, *, memorization_checked=True,
                     fabricated_number_checked=True, citation_checked=True,
                     style_error_checked=True) -> dict:
    """V6：记忆化是评分一环，非唯一判据。"""
    if _bad_bool(memorization_checked, fabricated_number_checked,
                 citation_checked, style_error_checked):
        return _mk(subject, "invalid")
    others = fabricated_number_checked and citation_checked and style_error_checked
    if memorization_checked and not others:
        return _mk(subject, "sole_signal")
    return _mk(subject, "one_signal")


_GOOD = frozenset({
    "VOG.NO_MEMORIZATION", "VOG.RUN_SHORT", "VOG.EXEMPTION_ON",
    "VOG.HELDOUT_EXCLUDED", "VOG.THRESHOLD_VALID", "VOG.ONE_SIGNAL",
})


def audit(subject, *, draft=(), reference=(), prompt=(), n=8, max_overlap=0,
          exemption_on=True, run_limit=6, heldout_in_bank=False,
          rule_mentions_heldout=False, memorization_checked=True,
          fabricated_number_checked=True, citation_checked=True,
          style_error_checked=True) -> dict:
    checks = {
        "V1_overlap": check_overlap(subject, draft=draft, reference=reference, prompt=prompt,
                                    n=n, max_overlap=max_overlap, exemption_on=exemption_on),
        "V2_run": check_longest_run(subject, draft=draft, reference=reference, limit=run_limit),
        "V3_exempt": (check_overlap(subject, draft=draft, reference=reference, prompt=prompt,
                                    n=n, max_overlap=max_overlap, exemption_on=exemption_on)
                      if type(exemption_on) is bool else _mk(subject, "invalid")),
        "V4_heldout": check_heldout(subject, heldout_in_bank=heldout_in_bank,
                                    rule_mentions_heldout=rule_mentions_heldout),
        "V5_threshold": check_threshold(subject, n=n, run_limit=run_limit),
        "V6_signal": check_one_signal(subject, memorization_checked=memorization_checked,
                                      fabricated_number_checked=fabricated_number_checked,
                                      citation_checked=citation_checked,
                                      style_error_checked=style_error_checked),
    }
    invalid = any(v["vog_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["vog_code"] not in _GOOD and v["vog_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VOG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    # 8-gram 完全相同的句子：draft 与 reference 一致，prompt 为空 → 应判记忆化
    dup = tuple("we show that method alpha outperforms baseline beta by a large margin on three benchmarks".split())
    det = {
        "V1_memorized_detected": check_overlap("v1", draft=dup, reference=dup, prompt=(), max_overlap=0)["vog_code"] == "VOG.MEMORIZED",
        "V1_input_exempt": check_overlap("v1e", draft=dup, reference=dup, prompt=dup, max_overlap=0)["vog_code"] == "VOG.NO_MEMORIZATION",
        "V1_clean": check_overlap("v1c", draft=("a b c",), reference=("x y z",), prompt=(), max_overlap=0)["vog_code"] == "VOG.NO_MEMORIZATION",
        "V2_run_detected": check_longest_run("v2", draft=dup, reference=dup, limit=6)["vog_code"] == "VOG.RUN_TOO_LONG",
        "V2_clean": check_longest_run("v2c", draft=("a b",), reference=("c d",), limit=6)["vog_code"] == "VOG.RUN_SHORT",
        "V3_exemption_off_detected": check_overlap("v3", draft=dup, reference=dup, prompt=dup, exemption_on=False)["vog_code"] == "VOG.EXEMPTION_OFF",
        "V4_leak_detected": check_heldout("v4", heldout_in_bank=True)["vog_code"] == "VOG.HELDOUT_LEAKED",
        "V4_clean": check_heldout("v4c")["vog_code"] == "VOG.HELDOUT_EXCLUDED",
        "V5_threshold_detected": check_threshold("v5", n=0)["vog_code"] == "VOG.INVALID_INPUT",
        "V5_clean": check_threshold("v5c")["vog_code"] == "VOG.THRESHOLD_VALID",
        "V6_sole_detected": check_one_signal("v6", fabricated_number_checked=False,
                                              citation_checked=False, style_error_checked=False)["vog_code"] == "VOG.SOLE_SIGNAL",
        "V6_clean": check_one_signal("v6c")["vog_code"] == "VOG.ONE_SIGNAL",
        "words_guard": check_longest_run("vw", draft="not-a-seq", reference=())["vog_code"] == "VOG.INVALID_INPUT",
        "bool_guard": check_heldout("vb", heldout_in_bank=1)["vog_code"] == "VOG.INVALID_INPUT",
        "int_guard": check_threshold("vi", n=True)["vog_code"] == "VOG.INVALID_INPUT",
        "audit_gap_detected": audit("vg", draft=dup, reference=dup, prompt=(),
                                     heldout_in_bank=True, fabricated_number_checked=False,
                                     citation_checked=False, style_error_checked=False)["ok"] is False,
        "audit_clean": audit("vc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VOG_PROBE_SCORED" if ok else "VOG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    dup = tuple("we show that method alpha outperforms baseline beta by a large margin on three benchmarks".split())
    clean = audit("live_clean")["ok"] is True
    shots = {
        "memorization": audit("live_v1", draft=dup, reference=dup, prompt=())["ok"] is False,
        "run": audit("live_v2", draft=dup, reference=dup)["ok"] is False,
        "exemption_off": audit("live_v3", draft=dup, reference=dup, prompt=dup, exemption_on=False)["ok"] is False,
        "heldout": audit("live_v4", heldout_in_bank=True)["ok"] is False,
        "threshold": audit("live_v5", n=0)["ok"] is False,
        "sole_signal": audit("live_v6", fabricated_number_checked=False,
                             citation_checked=False, style_error_checked=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "VOG_LIVE_GREEN" if ok else "VOG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
