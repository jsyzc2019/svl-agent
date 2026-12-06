#!/usr/bin/env python3
"""生成本次存档的结构化清单（append-only 的一手取证清单）。"""
import hashlib, json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
DL = BASE / "downloads"

# 分级：primary=作者本人一手；translation=忠实全译（准一手）；secondary=二手解读/核验
SOURCES = [
    dict(id="S01", file=None, url="https://x.com/gregisenberg/status/2103927365977928019",
         title="$5T opportunity: AI Roll Ups — X 原帖", tier="primary",
         acquisition="curl + WebFetch 均失败（X 需登录 / fetch failed）", http="000/ERR",
         summary="Greg Isenberg 2026-09-26/27 原始长帖，近 200 万浏览；直连不可达，正文由 S02 忠实全译承载",
         note="一手原文 URL 已定位并记入清单，但未取到字节级原文；不谎称已存 X 原文"),
    dict(id="S02", file="S02_hubwiz_full_zh.md", url="https://www.hubwiz.com/blog/ai-roll-ups-5-trillion-opportunity/",
         title="5 万亿美元的机会：AI 整合并购（hubwiz 忠实全译）", tier="translation",
         acquisition="curl 403；WebFetch 取正文后落盘 md", http="403",
         summary="全文中文忠实翻译，含 8 张配图说明 + 6 段提示词 + 原文全部数字 + TL;DR；文末三件事为译者整理",
         note="hubwiz 的 S02 html 仅 564 字节错误页，不作为正文存档；正文以 md 为准"),
    dict(id="S03", file="S03_spokenmd_transcript.html", url="https://spoken.md/episode/%245t-opportunity-ai-roll-ups-1000792070198",
         title="$5T opportunity: AI Roll Ups — Startup Ideas Podcast 逐字稿", tier="primary",
         acquisition="curl 200 全文落盘", http="200",
         summary="作者本人播客独白逐字稿（2026-09-28），讲述为何是现在、Thrive/GC 做法、单人 holdco 打法、最强反方论点",
         note="spoken.md 页面只公开部分逐字稿（约 6.8KB），忠实存档页面实际呈现内容"),
    dict(id="S04", file="S04_podwave_notes.html", url="https://pod.wave.co/podcast/the-startup-ideas-podcast-419dd166-eb67-4971-ab0f-a963c1d70d97/5t-opportunity-ai-roll-ups",
         title="Wave AI 播客笔记（含时间戳）", tier="secondary",
         acquisition="curl 200", http="200",
         summary="按 [00:00]/[04:30]/[08:00]/[10:30] 时间戳结构化整理的一集笔记",
         note="AI 生成笔记，非逐字稿"),
    dict(id="S05", file="S05_explainx.html", url="https://explainx.ai/blog/ai-roll-ups-agent-back-office-services-firms-2026",
         title="AI Roll-Ups: How a Services Back Office Runs on Agents", tier="secondary",
         acquisition="curl 200", http="200",
         summary="builder 视角拆解：shadow mode + preparer/reviewer 分离 + corrections log 转测试；对自报数字持保留",
         note="第三方解读，含少量自我标注未核验项"),
    dict(id="S06", file="S06_53ai_zh.html", url="https://www.53ai.com/news/AISaaS/2026120601943.html",
         title="别只盯 AI SaaS 了，AI Roll-up 正在跑通另一种变现模式", tier="secondary",
         acquisition="curl 200", http="200",
         summary="中文二次解读，强调 Agent 工程嵌入老业务流程与口径挤水",
         note="二手中文解读"),
    dict(id="S07", file="S07_yeyulingfeng_audit.html", url="https://www.yeyulingfeng.com/a/1088961.html",
         title="买下老公司让 AI 干活，利润真能翻三倍吗", tier="secondary",
         acquisition="curl 200", http="200",
         summary="逐笔核对原文引用的一手信源与示例账，结论『方向认同，账要重算』",
         note="含对原文数字的独立核验"),
    dict(id="S08", file="S08_yeyulingfeng_pushback.html", url="https://www.yeyulingfeng.com/a/1091860.html",
         title="AI买下老公司利润翻3倍？真买过的人泼了冷水", tier="secondary",
         acquisition="curl 200", http="200",
         summary="记录 Jon Matzner（实际买卖过此类公司）对 Greg 论点的反驳及 X 争论",
         note="含反方一手观点转述"),
    dict(id="S09", file="S09_teahose_critique.html", url="https://www.teahose.com/newsletter/The%20AI%20Corner/Inside%20the%20%245%20Trillion%20AI%20Roll-Up%20Boom_%20Hype%20vs.%20Reality",
         title="Inside the $5 Trillion AI Roll-Up Boom: Hype vs. Reality", tier="secondary",
         acquisition="curl 200", http="200",
         summary="五主题批判：$5T 是上限非预测、倍数套利才是引擎、_margin 证据薄且自报、执行/监管/融资风险",
         note="对原文数字的独立审视"),
    dict(id="S10", file="S10_joaoqueiros.html", url="https://www.ai.joaoqueiros.com/blog/ai-roll-ups-small-business-succession-one-person-holdco",
         title="AI Roll-Ups: The $5T Succession Wave and a Small Holdco Playbook", tier="secondary",
         acquisition="curl 200", http="200",
         summary="逐项对照 Thrive/GC 一手披露与播客说法，标出未被一手证实的数字（$100M EBITDA 等）",
         note="含对原文引用的一手信源核对表"),
    dict(id="S11", file="S11_frontiermodels.html", url="https://frontiermodels.cc/?p=15384",
         title="$5T opportunity: AI Roll Ups — Frontier Models 摘要", tier="secondary",
         acquisition="curl 200", http="200",
         summary="一句话摘要 + 来源归属（Greg Isenberg · 2026-09-28 · Podcast）",
         note="页面正文较短，忠实存档"),
]

def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

entries = []
for s in SOURCES:
    e = dict(s)
    if s.get("file") and (DL / s["file"]).exists():
        p = DL / s["file"]
        e["local_files"] = [{
            "name": s["file"],
            "bytes": p.stat().st_size,
            "sha256": sha256(p),
        }]
    else:
        e["local_files"] = []
    e.pop("file", None)
    entries.append(e)

manifest = {
    "archive_id": "AI_ROLLUPS_ISENBERG_20261207",
    "subject": "$5T opportunity: AI Roll Ups — Greg Isenberg, 2026-09-26/27",
    "purpose": "检索、下载、存档（不做精研借鉴、不新增探针、不碰判定/权威态）",
    "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "tier_definition": {
        "primary": "作者本人产出（X 原帖 / 播客逐字稿）",
        "translation": "第三方的忠实全文翻译（准一手，承载原帖正文）",
        "secondary": "二手解读、核验、批判与摘要",
    },
    "sources": entries,
    "integrity": {
        "n_sources": len(entries),
        "n_with_bytes": sum(1 for e in entries if e["local_files"]),
        "n_primary_obtained": sum(1 for e in entries if e["tier"] == "primary" and e["local_files"]),
        "n_primary_url_only": sum(1 for e in entries if e["tier"] == "primary" and not e["local_files"]),
    },
}
out = BASE / "manifest.json"
out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out)
print(json.dumps(manifest["integrity"], ensure_ascii=False, indent=2))
