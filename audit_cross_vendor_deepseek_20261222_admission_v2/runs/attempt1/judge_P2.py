import re
import difflib
from collections import Counter


def _normalize(text: str) -> str:
    t = text.lower()
    t = t.replace("’", "'").replace("‘", "'").replace("`", "'")
    t = re.sub(r"[^a-z0-9']+", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def _tokens(text: str):
    return re.findall(r"[a-z0-9']+", text)


_NEGATIVE_TOKENS = {
    "not", "n't", "never", "none", "nothing", "nobody", "nowhere",
    "cannot", "can't", "cant", "won't", "wont",
    "don't", "dont", "doesn't", "doesnt", "didn't", "didnt",
    "isn't", "isnt", "wasn't", "wasnt", "aren't", "arent",
    "weren't", "werent", "haven't", "havent", "hasn't", "hasnt",
    "hadn't", "hadnt", "shouldn't", "shouldnt",
    "wouldn't", "wouldnt", "couldn't", "couldnt", "mustn't", "mustnt",
    "without",
}


def _neg_count(tokens) -> int:
    return sum(1 for tok in tokens if tok in _NEGATIVE_TOKENS)


def _token_jaccard(tokens_a, tokens_b) -> float:
    if not tokens_a and not tokens_b:
        return 1.0

    counter_a = Counter(tokens_a)
    counter_b = Counter(tokens_b)
    intersection = sum((counter_a & counter_b).values())
    union = sum((counter_a | counter_b).values())
    if union == 0:
        return 0.0
    return intersection / union


def judge(text_a: str, text_b: str):
    """Return (decision: bool, signals: list, notes: list)."""

    normalized_a = _normalize(text_a)
    normalized_b = _normalize(text_b)

    if normalized_a == normalized_b:
        return (
            True,
            ["exact_normalized_match"],
            ["The two texts are identical after normalization."],
        )

    tokens_a = _tokens(normalized_a)
    tokens_b = _tokens(normalized_b)

    char_ratio = difflib.SequenceMatcher(None, normalized_a, normalized_b).ratio()
    overlap_ratio = _token_jaccard(tokens_a, tokens_b)

    neg_a = _neg_count(tokens_a)
    neg_b = _neg_count(tokens_b)

    signals = [
        f"char_ratio={char_ratio:.3f}",
        f"token_jaccard={overlap_ratio:.3f}",
        f"negative_count_a={neg_a}",
        f"negative_count_b={neg_b}",
    ]

    # High character and token overlap implies the same sentence with only
    # small deletions, insertions, or paraphrastic edits.
    if char_ratio >= 0.86 and overlap_ratio >= 0.72:
        if neg_a != neg_b:
            return (
                False,
                signals + ["negation_mismatch"],
                ["High similarity, but a critical negative marker is added or removed."],
            )

        return (
            True,
            signals + ["high_similarity"],
            ["The texts are highly similar, with only minor edits, deletions, or paraphrases."],
        )

    return (
        False,
        signals + ["insufficient_similarity"],
        ["The texts differ too much in wording or content to be approximate duplicates."],
    )
