"""Parse generated reasoning and answers across backends."""

import re

_THINK_RE = re.compile(r"<think>(.*?)</think>\s*", re.DOTALL | re.IGNORECASE)
_THINK_OPEN_RE = re.compile(r"<think>\s*", re.IGNORECASE)


def split_thinking(text: str):
    """Keep unfinished reasoning separate from the answer."""
    m = _THINK_RE.match(text)
    if m:
        return m.group(1), text[m.end() :].strip()
    m2 = _THINK_OPEN_RE.match(text)
    if m2:
        return text[m2.end() :], ""
    return "", ""
