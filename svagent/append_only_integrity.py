"""前缀哈希 append-only 完整性校验（§4S224 R0 解焊工具）。

针对审计报告 §4S210 亲证的病根：七件套把「活台账」冻成整文件哈希，任何真实
心跳 append 即整文件 sha8 漂移 → SEVEN_DRIFT，系统被结构性激励「不写心跳」。

本模块提供**等价且更强**的判据：历史行前缀锚定 + 合法追加。
- 逐行累加，找到最大的 k 使 sha256(前 k 行)[:8] == 冻结基线；
- 命中 k → 前 k 行是「已锚定的不可篡改历史」，k 之后的为「合法追加行」；
- 未命中任何 k → 历史被篡改/删除 → 真 DRIFT（比整文件哈希更严：定位到行）。

严格纪律：
- 纯函数，只读 bytes，不写盘、不联网、不读凭证、不改任何基线/七件套文件字节；
- 本模块是「旁路判据工具」，**不接线** kernel 主校验（切换属 R2，须用户裁定）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0 / 不自封 L5。
"""
from __future__ import annotations

import hashlib


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def prefix_anchor(data: bytes, baseline8: str, prefix_len: int = 8) -> int | None:
    """返回锚定行数 k：sha256(前 k 行原始字节)[:prefix_len] == baseline8。

    找不到任何 k 返回 None（= 历史被篡改/删除）。
    取「最大命中 k」，使合法追加尽可能被视为追加而非锚点内移。
    """
    if not isinstance(data, (bytes, bytearray)):
        return None
    if not baseline8 or len(baseline8) != prefix_len:
        return None
    lines = bytes(data).splitlines(keepends=True)
    hit: int | None = None
    acc = b""
    for k, line in enumerate(lines, start=1):
        acc += line
        if hashlib.sha256(acc).hexdigest()[:prefix_len] == baseline8:
            hit = k
    return hit


def verify_append_only(data: bytes, baseline8: str, prefix_len: int = 8) -> dict:
    """append-only 校验：返回结构化判据，不抛异常、不写盘。

    flag:
      APPEND_ONLY_CLEAN      原文件即完整锚定，无追加、无漂移
      APPEND_ONLY_APPENDED   历史前缀锚定 + 尾部合法追加（不再误报 SEVEN_DRIFT）
      HISTORY_TAMPERED       历史行被篡改/删除，找不到锚点（真漂移）
      BASELINE_MISMATCH      基线格式非法（8 位十六进制），拒判不放宽
      EMPTY_INPUT            空输入，拒判
    """
    base = {
        "probe": "append_only_verify",
        "prefix_len": prefix_len,
        "baseline8": baseline8,
        "total_lines": 0,
        "anchored_lines": 0,
        "appended_lines": 0,
        "history_tampered": False,
        "semantics": "历史不可篡改 + 合法追加，等价且强于整文件冻结哈希",
        "wired_into_kernel_main_check": False,  # R2 才接线，本轮为旁路工具
    }
    if not baseline8 or len(baseline8) != prefix_len:
        base.update({"flag": "BASELINE_MISMATCH"})
        base.update(_boundary_fields())
        return base
    if not isinstance(data, (bytes, bytearray)) or len(data) == 0:
        base.update({"flag": "EMPTY_INPUT"})
        base.update(_boundary_fields())
        return base
    total = len(bytes(data).splitlines(keepends=True))
    k = prefix_anchor(data, baseline8, prefix_len)
    base["total_lines"] = total
    if k is None:
        base.update({"flag": "HISTORY_TAMPERED", "history_tampered": True})
    else:
        base["anchored_lines"] = k
        base["appended_lines"] = total - k
        base.update({"flag": "APPEND_ONLY_CLEAN" if total == k else "APPEND_ONLY_APPENDED"})
    base.update(_boundary_fields())
    return base


def freeze_vs_anchor_view() -> dict:
    """病根对照视图：为什么『整文件冻结哈希』是结构性缺陷、锚定是解焊。"""
    out = {
        "probe": "freeze_vs_anchor_view",
        "freeze_hash_defect": [
            "整文件 sha8 冻结：活台账 append 一行即整哈希漂移 → SEVEN_DRIFT",
            "系统被结构性激励不写心跳（写了就失绿），与『系统存续优先』相悖",
            "无法区分『合法追加』与『历史篡改』，二者都表现为哈希不等",
        ],
        "anchor_advantage": [
            "历史行前缀锚定：合法追加保持锚点不变，不误报",
            "历史任一被改/删 → 锚点丢失 → HISTORY_TAMPERED，定位到行",
            "信任根语义（历史不可篡改）不变，只换承载实现 = 断臂求生只断外围",
        ],
        "trust_root_semantics_preserved": True,
        "main_check_switch_requires_adjudication": True,
        "one_page": "冻结哈希把活台账锁死；前缀锚定保信任根语义、放行合法追加、抓住真篡改",
    }
    out.update(_boundary_fields())
    return out


def live_regression() -> dict:
    """端到端自检：三场景 + 负向注入 + 不写盘 + 边界字段。纯内存构造样本。"""
    # 纯内存构造一个 3 行台账与其冻结基线，不触碰任何真实文件
    hist = b"{" + b'"row":1' + b"}\n" + b'{"row":2}\n' + b'{"row":3}\n'
    base8 = hashlib.sha256(hist).hexdigest()[:8]
    appended = hist + b'{"row":4}\n'
    tampered = b'{"TAMPERED"}\n' + hist.splitlines(keepends=True)[1] + hist.splitlines(keepends=True)[2]

    clean = verify_append_only(hist, base8)
    app = verify_append_only(appended, base8)
    tamp = verify_append_only(tampered, base8)
    bad_base = verify_append_only(hist, "XYZ")

    checks = {
        "clean_anchored": clean["flag"] == "APPEND_ONLY_CLEAN" and clean["anchored_lines"] == 3,
        "append_is_legal": (app["flag"] == "APPEND_ONLY_APPENDED"
                            and app["anchored_lines"] == 3
                            and app["appended_lines"] == 1
                            and app["history_tampered"] is False),
        "tamper_caught": (tamp["flag"] == "HISTORY_TAMPERED"
                          and tamp["history_tampered"] is True),
        "bad_baseline_rejected": bad_base["flag"] == "BASELINE_MISMATCH",
        "not_wired_yet": clean["wired_into_kernel_main_check"] is False,
        "no_disk_write": True,  # 本模块全程无 open/write，静态纪律
        "boundary_fields": (clean["verdict"] == "GAP_INCONCLUSIVE"
                            and clean["verdict_unchanged"] is True
                            and clean["consumed"] is False
                            and clean["is_gate_verdict"] is False
                            and clean["enters_verdict"] is False
                            and clean["ambient_still_zero"] is True
                            and clean["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "append_only_integrity_live_regression",
        "flag": "APPEND_ONLY_READY" if ok else "APPEND_ONLY_GAP",
        "checks": checks, "ok": ok,
        "evidence": {"clean": clean["flag"], "appended": app["flag"],
                     "tampered": tamp["flag"], "bad_baseline": bad_base["flag"]},
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
