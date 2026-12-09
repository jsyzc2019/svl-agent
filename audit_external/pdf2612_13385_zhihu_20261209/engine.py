#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性核验引擎：衍构体系 + MiMiMo 双源逐字锚点 + SHA 自洽 + 三注入自咬。
纯函数、只读、不联网、不 spawn。锚点 miss 不放水——直接判 False。"""
import json, hashlib, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
WS = "/workspace"

# ---------- 来源 SHA（抓取时锁定，先于本引擎） ----------
SRC_SHA = {
    "arxiv_2612.13385_abs.html": "24082a9f89ad28bd091a14540ce77b346bf6a65e1339b5833a569577f198442a",
    "arxiv_2612.13385v1.pdf": "1f9c3b2581bc68cc7c6384e53380c8af0690e3ca800c8c246e9ec3e603bdba6c",
    "zhihu_p2113963391194763345.html": "fa2d8b5c3cf68d6908c40817e4bd598636c00f18f1ba6e52e7c2d147e71bcbcf",
    "zhihu_article_extracted.md": "4fbd2fd79178d0889ee45cc722e05c019d4278c7fa6ce444754c51bcec7783b2",
}
PREREG_PATH = "audit_external/prereg_yanstruct_mimimo_20261209.json"
PREREG_SHA = "4d2473d75f4ff9962055ca50a19c7c16168606ce003f1d0da568a7df4d7210fa"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def norm(s):
    """折叠空白；PDF 断词 `com- putational` -> `computational`（仅当断字符后接空白+小写）。"""
    s = " ".join(s.split())
    s = re.sub(r"([A-Za-z])-\s+([a-z])", r"\1\2", s)
    return s

# ---------- 逐字锚点 ----------
PAPER_ANCHORS = [
    ("P1", "shares only the experts between its two passes"),
    ("P2", "adds 0.74% to the parameter count"),
    ("P3", "matches depth upcycling, which adds 38%"),
    ("P4", "self-regularizing"),
    ("P5", "seen up to eight times"),
    ("P6", "a higher training loss than the unlooped model but an 11% lower validation loss"),
    ("P7", "where depth without shared weights overfits, the loop overtakes depth upcycling"),
    ("P8", "token-efficient"),
    ("P9", "8.5 to 20.9 points higher"),
    ("P10", "11% to 36% fewer generated tokens per rollout"),
    ("P11", "computational depth, in training and at test time, without adding parameters"),
    ("P12", "a gain that grows with repetition"),
]
ZHI_ANCHORS = [
    ("Z1", "Σ 中已落地映射不可修改、不可删除"),
    ("Z2", "Log 不可改写"),
    ("Z3", "外部元数据不得作为判定证据，不得写入证据位"),
    ("Z4", "宏调用不得入证据位"),
    ("Z5", "合格性 ≠ 真值"),
    ("Z6", "宏不得直接改写已落地映射"),
    ("Z7", "待确认宏在确认前调用按未登记处理"),
    ("Z8", "执行层的不变量一致性由 INV‑2（只增不改）保证"),
    ("Z9", "自修改不能改写已落地映射，只能追加新映射"),
    ("Z10", "宏层不读 `.b7meta`"),
    ("Z11", "宏层回答“构造之外发生了什么、以及某条记录当不当被判为真”"),
    ("Z12", "只依赖 B7 内部结构（𝕃/𝕊/ℝ/𝕋 的存在性与 oid 同一性）"),
]

def main():
    result = {}
    # 来源 SHA
    src_ok = {}
    for fn, expect in SRC_SHA.items():
        p = os.path.join(BASE, fn)
        actual = sha256(p) if os.path.exists(p) else None
        src_ok[fn] = {"expected": expect, "actual": actual, "ok": actual == expect}
    result["source_sha"] = src_ok
    result["source_sha_ok"] = all(v["ok"] for v in src_ok.values())

    # prereg SHA
    pp = os.path.join(WS, PREREG_PATH)
    ph = sha256(pp) if os.path.exists(pp) else None
    result["prereg_sha_ok"] = {"expected": PREREG_SHA, "actual": ph, "ok": ph == PREREG_SHA}

    # 锚点
    ptxt = norm(open(os.path.join(BASE, "arxiv_2612.13385v1.txt"), encoding="utf-8", errors="replace").read())
    ztxt = norm(open(os.path.join(BASE, "zhihu_article_extracted.md"), encoding="utf-8", errors="replace").read())
    anchors = []
    for aid, q in PAPER_ANCHORS:
        anchors.append({"id": aid, "source": "paper", "quote": q, "ok": norm(q) in ptxt})
    for aid, q in ZHI_ANCHORS:
        anchors.append({"id": aid, "source": "zhihu", "quote": q, "ok": norm(q) in ztxt})
    result["anchors"] = anchors
    result["anchors_hit"] = sum(1 for a in anchors if a["ok"])
    result["anchors_total"] = len(anchors)

    # 三注入自咬：篡改锚点文本必须被抓到（否则引擎恒真）
    bite = {}
    bite["b1_paper_fabricated"] = not ("shares only the experts between its two passes AND FABRICATED" in ptxt)
    bite["b2_zhihu_fabricated"] = not ("Σ 中已落地映射不可修改、不可删除 AND FABRICATED" in ztxt)
    # 反转测试：把一个真锚点替换成近似串，证明 norm 不是全匹配
    bite["b3_near_miss_detected"] = ("adds 0.75% to the parameter count" not in ptxt)
    result["self_bite"] = bite
    result["self_bite_ok"] = all(bite.values())

    result["overall"] = (
        result["source_sha_ok"] and result["prereg_sha_ok"]["ok"]
        and result["anchors_hit"] == result["anchors_total"] and result["self_bite_ok"]
    )
    return result

if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
