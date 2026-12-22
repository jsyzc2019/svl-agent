import re

STOP_WORDS = set(
    """
    a an the of to in on by at for with as is are was were be been being
    it its and or which that who whom this these those among them every same
    from over under into does do did not no only just both very
    can could may might shall should will would must
    he she they we you i
    described below leads intervals stay above zero points readers reader used alone
    claims beats
    """.split()
)

NEG_WORDS = ("not", "no", "never", "none", "nobody", "nothing", "nowhere", "without")
NEG_RE = re.compile(r"\b(?:" + "|".join(NEG_WORDS) + r")\b")


def _expand_negations(text: str) -> str:
    s = text.lower()
    s = re.sub(r"\bn't\b", " not", s)
    s = re.sub(r"\bcannot\b", "can not", s)
    return s


def _norm_chars(text: str) -> str:
    s = _expand_negations(text)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _tokens(text: str):
    return re.findall(r"[a-z0-9]+", _expand_negations(text))


def _content_tokens(tokens):
    return [t for t in tokens if t not in STOP_WORDS and not (len(t) == 1 and not t.isdigit())]


def _ngrams(s: str, n: int):
    if len(s) < n:
        return {s}
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def _char_sim(a: str, b: str, n: int = 3) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    ga = _ngrams(a, n)
    gb = _ngrams(b, n)
    union = len(ga | gb)
    if union == 0:
        return 0.0
    return len(ga & gb) / union


def _set_containment(a, b) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / min(len(sa), len(sb))


def _set_jaccard(a, b) -> float:
    sa, sb = set(a), set(b)
    union = len(sa | sb)
    if union == 0:
        return 0.0
    return len(sa & sb) / union


def _numeric_values(text: str):
    return [round(float(x), 4) for x in re.findall(r"\d+(?:\.\d+)?", text.lower())]


def _has_negation(text: str) -> bool:
    return bool(NEG_RE.search(_expand_negations(text)))


def _strip_negation(text: str) -> str:
    s = _expand_negations(text)
    s = NEG_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _negation_flip(a: str, b: str) -> bool:
    if _has_negation(a) == _has_negation(b):
        return False

    sa = _norm_chars(_strip_negation(a))
    sb = _norm_chars(_strip_negation(b))
    if not sa or not sb:
        return False

    ta = _tokens(_strip_negation(a))
    tb = _tokens(_strip_negation(b))

    sim3 = _char_sim(sa, sb, 3)
    sim4 = _char_sim(sa, sb, 4)
    cset = _set_containment(ta, tb)

    return sim3 >= 0.75 or sim4 >= 0.70 or cset >= 0.85


def judge(text_a: str, text_b: str):
    norm_a = _norm_chars(text_a)
    norm_b = _norm_chars(text_b)

    signals = []
    notes = []

    if norm_a == norm_b:
        signals.append("exact_normalized_match")
        return True, signals, ["identical after normalization"]

    if _negation_flip(text_a, text_b):
        signals.append("negation_flip")
        return False, signals, ["one text contains a negation that the other lacks"]

    toks_a = _tokens(text_a)
    toks_b = _tokens(text_b)

    content_a = _content_tokens(toks_a)
    content_b = _content_tokens(toks_b)

    cset_all = _set_containment(toks_a, toks_b)
    cset_content = _set_containment(content_a, content_b)
    jac_content = _set_jaccard(content_a, content_b)

    char3 = _char_sim(norm_a, norm_b, 3)
    char4 = _char_sim(norm_a, norm_b, 4)

    nums_a = _numeric_values(text_a)
    nums_b = _numeric_values(text_b)
    common_nums = len(set(nums_a) & set(nums_b))

    signals += [
        f"char3={char3:.3f}",
        f"char4={char4:.3f}",
        f"cset_all={cset_all:.3f}",
        f"cset_content={cset_content:.3f}",
        f"jac_content={jac_content:.3f}",
        f"common_nums={common_nums}"
    ]

    # Small local edits: high character similarity plus almost one-side token containment.
    if char3 >= 0.75 and cset_all >= 0.60:
        return True, signals, ["high character n-gram overlap and high token containment"]

    # Very high content-token containment.
    if cset_content >= 0.75 and char3 >= 0.45:
        return True, signals, ["high content-token containment"]

    # Numeric paraphrase: shared key numbers plus sufficient content overlap.
    if common_nums >= 2 and cset_content >= 0.45 and char3 >= 0.10:
        return True, signals, ["shared key numbers and partial content overlap"]

    # Moderate content overlap.
    if cset_content >= 0.60 and jac_content >= 0.40 and char3 >= 0.30:
        return True, signals, ["moderate content overlap"]

    return False, signals, ["insufficient similarity"]
