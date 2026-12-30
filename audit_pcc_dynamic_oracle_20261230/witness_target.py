"""Shift-left 红→绿见证目标：动态口径 vs 硬编码快照（自包含，不依赖真实仓库文件）。

供 tools/shift_left.py witness 在隔离临时目录复现：
  without_fix（硬编码快照）在合法仓库增长场景下断言失败；
  with_fix（动态口径）在同一场景下通过。
"""
import json


def _canon(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def compare(challenge, solution):
    """comparator：逐字段严格相等比对。"""
    equiv, drift, missing = [], [], []
    for k, v in challenge.items():
        if k not in solution:
            missing.append(k)
        elif solution[k] == v:
            equiv.append(k)
        else:
            drift.append(k)
    return {
        "flag": "PCC_SOUNDNESS_GAP_DETECTED" if (drift or missing) else "PCC_PROPOSITION_EQUIVALENT",
        "drift": sorted(drift),
        "equivalent": sorted(equiv),
        "missing": sorted(missing),
    }


def independent_partition(challenge, solution):
    """独立口径：规范化字节级对比，不复用 compare 的字段循环。"""
    ck, sk = set(challenge), set(solution)
    return {
        "drift": sorted(k for k in ck & sk if _canon(challenge[k]) != _canon(solution[k])),
        "equivalent": sorted(k for k in ck & sk if _canon(challenge[k]) == _canon(solution[k])),
        "missing": sorted(ck - sk),
    }


def live_regression(challenge, solution):
    # DYNAMIC_ORACLE_BEGIN
    cv = compare(challenge, solution)
    part = independent_partition(challenge, solution)
    ok = (
        cv["drift"] == part["drift"]
        and cv["equivalent"] == part["equivalent"]
        and cv["missing"] == part["missing"]
        and cv["flag"] == "PCC_SOUNDNESS_GAP_DETECTED"
        and bool(part["drift"])
        and not (set(part["drift"]) & set(part["equivalent"]))
        and set(part["drift"]) | set(part["equivalent"]) | set(part["missing"]) == set(challenge)
    )
    # DYNAMIC_ORACLE_END
    return ok, cv, part
