import re
import unicodedata
from collections import Counter

_CONTRACTIONS = {
    "can't": "can not",
    "cannot": "can not",
    "won't": "will not",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "shouldn't": "should not",
    "couldn't": "could not",
    "wouldn't": "would not",
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "hasn't": "has not",
    "haven't": "have not",
    "hadn't": "had not",
}

_NEGATION_RE = re.compile(
    r"\b(?:not|never|no|without|cannot|can't|don't|doesn't|didn't|won't|shouldn't|couldn't|wouldn't|isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't)\b",
    re.IGNORECASE,
)
_QUANTIFIER_RE = re.compile(
    r"\b(?:only|both|every|all|each|any|some|few|always|never|except|unless|just|merely)\b",
    re.IGNORECASE,
)
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?%?\b")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    for contraction, expansion in _CONTRACTIONS.items():
        text = re.sub(r"\b" + re.escape(contraction) + r"\b", expansion, text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def judge(text_a, text_b):
    a_norm = _normalize(text_a)
    b_norm = _normalize(text_b)

    if a_norm == b_norm:
        return True, ["normalized_match"], [
            "The citation matches text_a after normalizing case, punctuation, whitespace, and common contractions."
        ]

    signals = ["text_mismatch"]
    notes = []

    a_tokens = _TOKEN_RE.findall(a_norm)
    b_tokens = _TOKEN_RE.findall(b_norm)
    a_counts = Counter(a_tokens)
    b_counts = Counter(b_tokens)

    missing_tokens = list((a_counts - b_counts).elements())
    extra_tokens = list((b_counts - a_counts).elements())

    if missing_tokens:
        signals.append("missing_tokens")
        notes.append(
            "Tokens present in text_a but absent from text_b: "
            + ", ".join(sorted(set(missing_tokens)))
        )

    if extra_tokens:
        signals.append("extra_tokens")
        notes.append(
            "Tokens present in text_b but absent from text_a: "
            + ", ".join(sorted(set(extra_tokens)))
        )

    if _NEGATION_RE.search(a_norm) and not _NEGATION_RE.search(b_norm):
        signals.append("missing_negation")
        notes.append("A negation marker is present in text_a but absent from text_b.")

    if _QUANTIFIER_RE.search(a_norm) and not _QUANTIFIER_RE.search(b_norm):
        signals.append("missing_quantifier")
        notes.append("A quantifier or qualifier is present in text_a but absent from text_b.")

    a_numbers = set(_NUM_RE.findall(text_a))
    b_numbers = set(_NUM_RE.findall(text_b))
    if a_numbers != b_numbers:
        signals.append("numeric_mismatch")
        notes.append("Numeric values differ between text_a and text_b.")

    if not text_b.strip():
        signals.append("empty_citation")
        notes.append("text_b is empty.")

    return False, signals, notes
