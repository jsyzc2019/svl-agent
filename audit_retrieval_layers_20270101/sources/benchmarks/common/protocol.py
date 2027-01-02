"""Generation settings and read-temperature validation for benchmarks."""

import math

GEN = dict(temperature=0.6, top_p=0.95, top_k=20, max_tokens=4096)


def temperature(value):
    t = float(value)
    if not math.isfinite(t) or t <= 0:
        raise ValueError("Invalid read temperature")
    return t
