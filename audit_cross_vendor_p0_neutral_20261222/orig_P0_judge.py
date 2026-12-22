import re

_NEG_TOKENS = frozenset({
    "not", "no", "never", "cannot", "without",
    "hardly", "rarely", "nor", "neither"
})

def _normalize(s):
    s = s.lower()
    s = s.replace('’', "'").replace('‘', "'").replace('”', '"').replace('“', '"')
    s = s.replace("n't", " not")
    s = s.replace("'s", "")
    s = s.replace("'re", "")
    s = s.replace("'ve", "")
    s = s.replace("'d", "")
    s = s.replace("'ll", "")
    s = s.replace("'m", "")
    s = re.sub(r"[^a-z0-9\s\.]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def _tokens(s):
    return re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", _normalize(s))

def _jaccard(a_tokens, b_tokens):
    a = set(a_tokens)
    b = set(b_tokens)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)

def _numbers(s):
    return set(re.findall(r"\d+\.\d+|\d+", s))

def _semantic_flip(a_tokens, b_tokens):
    signals = []
    a_neg = bool(set(a_tokens) & _NEG_TOKENS)
    b_neg = bool(set(b_tokens) & _NEG_TOKENS)
    if a_neg != b_neg:
        signals.append("negation_mismatch")
    if ("only" in a_tokens) != ("only" in b_tokens):
        signals.append("only_mismatch")
    return signals

def judge(text_a, text_b):
    a_tokens = _tokens(text_a)
    b_tokens = _tokens(text_b)
    notes = []
    signals = []

    if not a_tokens or not b_tokens:
        return False, ["empty_text"], notes

    jaccard = _jaccard(a_tokens, b_tokens)
    notes.append(f"lexical_jaccard={jaccard:.3f}")

    flips = _semantic_flip(a_tokens, b_tokens)
    signals.extend(flips)
    if flips:
        notes.append("semantic_flip_detected")
        return False, signals, notes

    nums_a = _numbers(text_a)
    nums_b = _numbers(text_b)

    if jaccard >= 0.72:
        if (
            nums_a and nums_b and
            nums_a != nums_b and
            not (nums_a.issubset(nums_b) or nums_b.issubset(nums_a))
        ):
            signals.append("numeric_mismatch")
            notes.append("high_lexical_overlap_conflicting_numbers")
            return False, signals, notes
        notes.append("high_lexical_overlap")
        return True, signals, notes

    if nums_a and nums_b:
        shared = nums_a & nums_b
        if shared and (nums_a.issubset(nums_b) or nums_b.issubset(nums_a)):
            notes.append(f"shared_numbers={sorted(shared)}")
            if jaccard >= 0.10:
                notes.append("numeric_paraphrase")
                return True, signals, notes

    notes.append("insufficient_evidence")
    return False, signals, notes
