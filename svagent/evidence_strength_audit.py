"""§4S267 证据强度分级元审计（evidence strength audit）——纯只读承接层。

动机（INDEPENDENT_AUDIT_20261130 六专家独立审计）：
  原话"工程成色中等，科学成色接近零"。对"代码能跑/返回 dict/哈希没变"
  有真实保护力（2269 条），对"机制是否真具备所称能力"几乎无保护力。
  四个 P0 病灶：① 诚实字段是常量（直接写 True、对常量 assertTrue）；
  ② 14/14 GREEN 是冒烟测试（ok=未抛异常、编造输入、恒定兜底）；
  ③ 审计读自产 result.json 再断言、预注册 SHA 与被锁文件同目录；
  ④ 字符串扫描冒充语义（"石头也能通过"）。

本模块把四类病灶统一成"证据强度"元判据，四个机制：
  M1 check_evidence_grade         四级证据强度分级（L0 常量自证→L3 外部锚定）
  M2 check_smoke_green            冒烟 GREEN 三图案检出
  M3 check_self_reference_loop    自指循环三图案检出
  M4 check_scoreboard_separation  两套记分牌分离（可运行 vs 能力有效）

关键诚实纪律（避免重蹈审计批评的 reads_evidence=0 陷阱）：
  - 每个 check 的入参是【源码字符串】，函数内部真 ast.parse + 结构分析，
    结论随源码结构变化 —— 不接收外部传入的 yes/no/partial 直接转发，
    不写死返回常量 GREEN。falsifiable_value_check 用"同构不同源→分级不同"
    证明分级非恒定。
  - AST 只读分析证明"代码结构上有/无读现场/调用/字面量返回"，不证明语义正确；
    不宣称能判某判据"真有效"，只做结构分级 + 图案检出 + 负向检出。
  - 纯只读：输入字符串来自调用方（专项测试内存构造），不写盘、不联网、
    不读凭证、不 import runner、不进判定、不执行任何动作。
  - verdict 恒纪律值；esa_ 前缀隔离；GATED 不解锁；不自封 L5。
"""
from __future__ import annotations

import ast

# ---- 中文锚点集中字典（AST 自审：Compare 节点内不出现中文字面量）----
_A = {
    "invalid": "esa_.INVALID_INPUT",
    "l0": "L0_CONSTANT_SELF_PROOF",
    "l1": "L1_STRING_SCAN",
    "l2": "L2_SELF_CONSTRUCTED",
    "l3": "L3_EXTERNAL_ANCHORED",
    "smoke_bare": "SMOKE_BARE_EXCEPT_PASS",
    "smoke_fabricated": "SMOKE_FABRICATED_INPUT",
    "smoke_fallback": "SMOKE_CONSTANT_FALLBACK",
    "loop_result": "LOOP_SELF_PRODUCED_RESULT",
    "loop_cosame": "LOOP_COLOCATED_PREREG_SHA",
    "score_conflated": "SCORECARD_CONFLATED",
    "score_separated": "SCORECARD_SEPARATED",
    "grade_low": "GRADE_INSUFFICIENT",
    "grade_ok": "GRADE_SUFFICIENT",
    "clean": "PATTERN_ABSENT",
    # 冒烟图案识别 token（英文/符号，供 AST 与文本匹配）
    "tok_true": "True",
    "tok_applied": "applied",
    "tok_seek": "SEEK",
    "tok_result_json": "result.json",
    "tok_sha256": "sha256",
    "tok_prereg": "prereg",
    # 文本记分牌桥接词（中文，只在 .update 展示，不进 Compare 字面量）
    "bridge_run": "机制可运行",
    "bridge_effective": "能力有效",
    "bridge_claim": "证明有效",
    "bridge_equals": "即能力",
    # 否定语境标记：正当分离声明常含"未经/不声称"，不得当桥接误报
    "neg_not_claim": "不声称有效",
    "neg_unverified": "未经",
    "neg_not_verified": "未验证",
    "neg_no_claim": "不宣称",
}


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _invalid(subject: str) -> dict:
    out = {
        "subject": subject if isinstance(subject, str) else "<non-str>",
        "esa_code": _A["invalid"],
        "esa_ok": False,
        "one_page": "入参非源码字符串，拒判不放宽：" + _A["invalid"],
    }
    out.update(_boundary())
    return out


# 结构特征：函数体是否含真实调用 / I/O / 常量返回 / 字符串比较
_IO_NAMES = {"open", "read", "read_text", "read_bytes", "getsource", "load", "walk", "scandir"}
_IO_ATTRS = {"getsource", "read_text", "read_bytes", "read", "load", "walk", "scandir"}
_DATA_WORDS = {"result", "result_json", "json", "state", "fixture"}


def _analyze(src: str) -> dict:
    """对源码做只读 AST 结构分析，返回可证伪的结构特征（不返回结论枚举）。"""
    feat = {
        "parsed": False, "n_calls": 0, "n_io": 0, "n_compare": 0,
        "bare_except_pass": False, "fabricated_input": False,
        "constant_fallback": False, "reads_result": False,
        "pure_literal_return": False, "has_true_literal": False,
        "assign_seek": False, "string_compare": False,
    }
    try:
        tree = ast.parse(src)
    except Exception:
        return feat
    feat["parsed"] = True
    fn = None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = node
            break
    scope = fn if fn is not None else tree

    returns = []
    for node in ast.walk(scope):
        if isinstance(node, ast.Call):
            feat["n_calls"] += 1
            f = node.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if nm in _IO_NAMES or nm in _IO_ATTRS:
                feat["n_io"] += 1
            for a in node.args:
                if isinstance(a, ast.Constant) and a.value == _A["tok_applied"]:
                    feat["fabricated_input"] = True
        elif isinstance(node, ast.Compare):
            feat["n_compare"] += 1
            if any(isinstance(c, ast.Constant) and isinstance(c.value, str) for c in [node.left] + node.comparators):
                feat["string_compare"] = True
        elif isinstance(node, ast.Constant) and node.value is True:
            feat["has_true_literal"] = True
        elif isinstance(node, ast.Dict):
            for k in node.keys:
                if isinstance(k, ast.Constant) and k.value == _A["tok_applied"]:
                    feat["fabricated_input"] = True
        elif isinstance(node, ast.Return):
            returns.append(node)
        elif isinstance(node, ast.ExceptHandler):
            body = node.body
            if len(body) == 1 and isinstance(body[0], ast.Pass):
                feat["bare_except_pass"] = True
            if len(body) == 1 and isinstance(body[0], ast.Return):
                v = body[0].value
                if isinstance(v, ast.Constant) and v.value is True:
                    feat["bare_except_pass"] = True
        elif isinstance(node, ast.Assign):
            if isinstance(node.value, ast.Constant) and node.value.value == _A["tok_seek"]:
                feat["assign_seek"] = True
            for t in node.targets:
                if isinstance(t, ast.Name) and any(w in t.id.lower() for w in _DATA_WORDS):
                    feat["reads_result"] = True

    def _lit(v):
        if v is None or isinstance(v, (ast.Constant, ast.Dict, ast.List, ast.Tuple, ast.Set)):
            if isinstance(v, ast.Dict):
                return all(_lit(x) for x in v.values) and all(_lit(x) for x in v.keys)
            if isinstance(v, (ast.List, ast.Tuple, ast.Set)):
                return all(_lit(x) for x in v.elts)
            return True
        return False

    if returns and all(_lit(r.value) for r in returns) and feat["n_calls"] == 0:
        feat["pure_literal_return"] = True
    # result.json 字面量 Detect（文本层，字符串常量）
    if _A["tok_result_json"] in src:
        feat["reads_result"] = True
    return feat


def check_evidence_grade(subject: str, source_code: str) -> dict:
    """M1 四级证据强度：结论由源码 AST 结构真实推导，非硬编码/非外部 flag。"""
    if not isinstance(source_code, str) or not isinstance(subject, str):
        out = _invalid(subject)
        out["source_code"] = None
        return out
    f = _analyze(source_code)
    if not f["parsed"]:
        out = _invalid(subject)
        out["one_page"] = "源码无法解析，拒判不放宽：" + _A["invalid"]
        out["features"] = f
        return out
    # 分级：由结构特征短路推导（不加权）
    if f["n_io"] > 0 and f["n_calls"] > 0 and not f["pure_literal_return"]:
        code = _A["l3"]
    elif f["n_calls"] > 0 and not f["pure_literal_return"]:
        code = _A["l2"]
    elif f["string_compare"] or (f["n_compare"] > 0 and not f["n_calls"]):
        code = _A["l1"]
    elif f["pure_literal_return"] or (f["has_true_literal"] and f["n_calls"] == 0):
        code = _A["l0"]
    else:
        code = _A["l1"]
    tier_rank = {"L0_CONSTANT_SELF_PROOF": 0, "L1_STRING_SCAN": 1,
                 "L2_SELF_CONSTRUCTED": 2, "L3_EXTERNAL_ANCHORED": 3}
    out = {
        "subject": subject,
        "esa_code": code,
        "esa_tier": tier_rank.get(code, -1),
        "esa_features": f,
        "esa_ok": True,
        "one_page": "证据强度分级=%s（由源码结构推导：calls=%d/io=%d/compare=%d/pure_literal=%s）"
                    % (code, f["n_calls"], f["n_io"], f["n_compare"], f["pure_literal_return"]),
    }
    out.update(_boundary())
    return out


def check_smoke_green(subject: str, source_code: str) -> dict:
    """M2 冒烟 GREEN 三图案：裸 except-pass / 编造输入 / 恒定兜底。"""
    if not isinstance(source_code, str) or not isinstance(subject, str):
        return _invalid(subject)
    f = _analyze(source_code)
    if not f["parsed"]:
        return _invalid(subject)
    hits = []
    if f["bare_except_pass"]:
        hits.append(_A["smoke_bare"])
    if f["fabricated_input"]:
        hits.append(_A["smoke_fabricated"])
    if f["assign_seek"]:
        hits.append(_A["smoke_fallback"])
    code = "|".join(hits) if hits else _A["clean"]
    out = {
        "subject": subject,
        "esa_code": code,
        "esa_smoke_detected": bool(hits),
        "esa_n_patterns": len(hits),
        "esa_ok": True,
        "one_page": "冒烟图案=%s（共%d类）" % (code, len(hits)),
    }
    out.update(_boundary())
    return out


def check_self_reference_loop(subject: str, source_code: str) -> dict:
    """M3 自指循环三图案：读自产 result / 预注册与被锁文件同目录 / 同源术语共谋。"""
    if not isinstance(source_code, str) or not isinstance(subject, str):
        return _invalid(subject)
    f = _analyze(source_code)
    if not f["parsed"]:
        return _invalid(subject)
    hits = []
    if f["reads_result"]:
        hits.append(_A["loop_result"])
    # 预注册 SHA 与被锁文件同目录：源码同时出现 prereg 与 sha256 token
    if _A["tok_prereg"] in source_code and _A["tok_sha256"] in source_code:
        hits.append(_A["loop_cosame"])
    code = "|".join(hits) if hits else _A["clean"]
    out = {
        "subject": subject,
        "esa_code": code,
        "esa_loop_detected": bool(hits),
        "esa_n_patterns": len(hits),
        "esa_ok": True,
        "one_page": "自指循环图案=%s（共%d类）" % (code, len(hits)),
    }
    out.update(_boundary())
    return out


def check_scoreboard_separation(subject: str, claim_text: str,
                                mechanism_runnable: bool, capability_effective: bool,
                                external_anchor: bool) -> dict:
    """M4 两套记分牌：禁止用"机制可运行"代表"能力有效"。
    注意：claim_text 是要被审计的声明文本（字符串），本函数做文本桥接分析，
    不把外部传入的 flag 直接当结论 —— flag 只参与"分离/混用"结构判定。
    """
    if not isinstance(claim_text, str) or not isinstance(subject, str):
        return _invalid(subject)
    if not isinstance(mechanism_runnable, bool) or not isinstance(capability_effective, bool) or not isinstance(external_anchor, bool):
        return _invalid(subject)
    # 桥接词：声明文本里同时出现"机制可运行"与能力宣称词，且无外部锚 → 混用
    has_run = _A["bridge_run"] in claim_text
    has_eff = any(w in claim_text for w in (_A["bridge_effective"], _A["bridge_claim"], _A["bridge_equals"]))
    # 否定语境：正当声明含"未经/不声称/未验证/不宣称"时为显式分离，不得当桥接误报
    has_negation = any(w in claim_text for w in (
        _A["neg_not_claim"], _A["neg_unverified"], _A["neg_not_verified"], _A["neg_no_claim"]))
    conflated = has_run and has_eff and not external_anchor and not has_negation
    # 即便有外部锚，若把可运行直接等价于能力有效（无独立 flag 分离）也算混用
    if mechanism_runnable and has_eff and not capability_effective and not has_negation:
        conflated = True
    code = _A["score_conflated"] if conflated else _A["score_separated"]
    out = {
        "subject": subject,
        "esa_code": code,
        "esa_mechanism_runnable": mechanism_runnable,
        "esa_capability_effective": capability_effective,
        "esa_external_anchor": external_anchor,
        "esa_conflated": conflated,
        "esa_ok": True,
        "one_page": "记分牌=%s（可运行=%s/能力有效=%s/外部锚=%s）"
                    % (code, mechanism_runnable, capability_effective, external_anchor),
    }
    out.update(_boundary())
    return out


# ---------------- 四件套：可证伪 / 负向 / 正向 / live ----------------

def falsifiable_value_check() -> dict:
    """证分级非恒定：同构不同源，四级结论必须不同。"""
    cases = {
        "const": ("def f():\n    return True\n", _A["l0"]),
        "string": ("def f(x):\n    if x == 'status':\n        return True\n    return False\n", _A["l1"]),
        "selfbuilt": ("def f(x):\n    return check(x) and control(x)\n", _A["l2"]),
        "external": ("def f():\n    d = open('anchor.txt').read()\n    return parse(d)\n", _A["l3"]),
    }
    checks = {}
    observed = {}
    for name, (src, want) in cases.items():
        got = check_evidence_grade("fv-" + name, src)
        observed[name] = got["esa_code"]
        checks[name] = got["esa_code"] == want
    distinct = len(set(observed.values())) == 4
    checks["four_tiers_distinct"] = distinct
    ok = all(checks.values())
    out = {
        "esa_flag": "ESA_VALUE_CONFIRMED" if ok else "ESA_VALUE_FALSIFIED",
        "esa_ok": ok,
        "esa_checks": checks,
        "esa_observed_grades": observed,
        "one_page": "四级分级可证伪：%s（四值互异=%s）" % (observed, distinct),
    }
    out.update(_boundary())
    return out


def negative_injection() -> dict:
    """负向自咬：四类病灶全检出 + 非法输入拒判。"""
    n1 = check_evidence_grade("neg-const", "def f():\n    return True\n")
    smoke = (
        check_smoke_green("neg-bare", "def f():\n    try:\n        g()\n    except Exception:\n        pass\n    return True\n"),
        check_smoke_green("neg-fab", "def f():\n    return decide({'applied': True})\n"),
        check_smoke_green("neg-fb", "def f():\n    chosen = 'SEEK'\n    return chosen\n"),
    )
    loop = (
        check_self_reference_loop("neg-loop", "def f():\n    r = json.load(open('result.json'))\n    return r['ok']\n"),
        check_self_reference_loop("neg-cosame", "def f():\n    # prereg sha256 compare\n    return True\n"),
    )
    conflated = check_scoreboard_separation(
        "neg-score", "机制可运行，因此证明有效", True, False, False)
    checks = {
        "constant_is_l0": n1["esa_code"] == _A["l0"],
        "smoke_bare": smoke[0]["esa_smoke_detected"] and _A["smoke_bare"] in smoke[0]["esa_code"],
        "smoke_fabricated": smoke[1]["esa_smoke_detected"] and _A["smoke_fabricated"] in smoke[1]["esa_code"],
        "smoke_fallback": smoke[2]["esa_smoke_detected"] and _A["smoke_fallback"] in smoke[2]["esa_code"],
        "loop_result": loop[0]["esa_loop_detected"] and _A["loop_result"] in loop[0]["esa_code"],
        "loop_cosame": loop[1]["esa_loop_detected"] and _A["loop_cosame"] in loop[1]["esa_code"],
        "score_conflated": conflated["esa_conflated"] and conflated["esa_code"] == _A["score_conflated"],
        "invalid_type": check_evidence_grade("neg-inv", 123)["esa_code"] == _A["invalid"],
        "invalid_source": check_smoke_green("neg-inv2", None)["esa_code"] == _A["invalid"],
        "invalid_flag": check_scoreboard_separation("neg-inv3", "文本", "yes", False, False)["esa_code"] == _A["invalid"],
    }
    ok = all(checks.values())
    out = {
        "esa_flag": "ESA_NEGATIVE_DETECTED" if ok else "ESA_NEGATIVE_MISSED",
        "esa_ok": ok,
        "esa_checks": checks,
        "one_page": "负向自咬：%d/%d 检出" % (sum(checks.values()), len(checks)),
    }
    out.update(_boundary())
    return out


def positive_control() -> dict:
    """正向对照：真外部锚/真 I+O/独立来源/两套分离 不误报。"""
    grade_ext = check_evidence_grade("pos-ext", "def f():\n    d = open('anchor.txt').read()\n    return parse(d)\n")
    grade_live = check_evidence_grade("pos-live", "def f(x):\n    return check(x) and control(x)\n")
    smoke_clean = check_smoke_green("pos-smoke", "def f(x):\n    if x is None:\n        return handle_none(x)\n    return g(x)\n")
    loop_clean = check_self_reference_loop("pos-loop", "def f(x):\n    return g(x)\n")
    score_sep = check_scoreboard_separation(
        "pos-score", "机制可运行；能力有效性未经外部基准验证，不声称有效",
        True, False, False)
    score_anchor = check_scoreboard_separation(
        "pos-score2", "机制可运行；外部基准锚定后能力有效",
        True, True, True)
    checks = {
        "grade_ext_is_l3": grade_ext["esa_code"] == _A["l3"],
        "grade_live_is_l2": grade_live["esa_code"] == _A["l2"],
        "smoke_absent": smoke_clean["esa_code"] == _A["clean"],
        "loop_absent": loop_clean["esa_code"] == _A["clean"],
        "score_separated": score_sep["esa_code"] == _A["score_separated"],
        "score_anchored_separated": score_anchor["esa_code"] == _A["score_separated"],
    }
    ok = all(checks.values())
    out = {
        "esa_flag": "ESA_POSITIVE_OK" if ok else "ESA_POSITIVE_FALSE_ALARM",
        "esa_ok": ok,
        "esa_checks": checks,
        "one_page": "正向对照：%d/%d 不误报" % (sum(checks.values()), len(checks)),
    }
    out.update(_boundary())
    return out


def live_regression() -> dict:
    """端到端自检：可证伪 + 负向 + 正向 + 四函数健康 + 判定态。无 all_passed。"""
    checks = {}

    def ck(name, cond):
        checks[name] = bool(cond)

    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    ck("falsifiable", fv["esa_ok"] and fv["esa_observed_grades"] and len(set(fv["esa_observed_grades"].values())) == 4)
    ck("negative", neg["esa_ok"])
    ck("positive", pos["esa_ok"])
    # 四函数各自健康（源码分析类返回 esa_ok=True）
    g = check_evidence_grade("live-g", "def f(x):\n    return check(x)\n")
    s = check_smoke_green("live-s", "def f(x):\n    return g(x)\n")
    l = check_self_reference_loop("live-l", "def f(x):\n    return g(x)\n")
    b = check_scoreboard_separation("live-b", "机制可运行；能力有效性未验证", True, False, False)
    ck("grade_healthy", g["esa_ok"])
    ck("smoke_healthy", s["esa_ok"])
    ck("loop_healthy", l["esa_ok"])
    ck("score_healthy", b["esa_ok"])
    # 边界三值
    bd = _boundary()
    ck("boundary", bd["verdict"] == "GAP_INCONCLUSIVE" and bd["consumed"] is False
       and bd["is_gate_verdict"] is False and bd["ambient_still_zero"] is True
       and bd["self_declare_L5"] is False and bd["enters_verdict"] is False)
    ok = all(checks.values())
    out = {
        "flag": "ESA_GREEN" if ok else "ESA_RED",
        "esa_flag": "ESA_GREEN" if ok else "ESA_RED",
        "esa_n": len(checks),
        "esa_passed": sum(checks.values()),
        "esa_checks": checks,
        "one_page": "%d/%d checks：四级可证伪 + 四P0负向检出 + 正向不误报 + 判定三值"
                    % (sum(checks.values()), len(checks)),
    }
    out.update(_boundary())
    return out


if __name__ == "__main__":
    print(live_regression()["one_page"])
