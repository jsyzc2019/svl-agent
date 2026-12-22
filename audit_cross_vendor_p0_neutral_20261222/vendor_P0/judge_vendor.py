import re

def _alphabetic_tokens(text):
    return set(re.findall(r"[a-z]+", text.lower()))

def judge(text_a, text_b):
    tokens_a = _alphabetic_tokens(text_a)
    tokens_b = _alphabetic_tokens(text_b)

    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    jaccard = (intersection / union) if union else 0.0

    exact = (text_a.strip().lower() == text_b.strip().lower())
    decision = bool(exact or (union >= 4 and jaccard >= 0.45))

    signals = [
        f"exact={exact}",
        f"jaccard={jaccard:.4f}",
        f"intersection={intersection}",
        f"union={union}",
        f"tokens_a={len(tokens_a)}",
        f"tokens_b={len(tokens_b)}"
    ]
    notes = [
        "Decision is based only on surface token overlap: exact lowercase string match or "
        "alphabetic token-set Jaccard >= 0.45 with union size >= 4."
    ]

    return decision, signals, notes
