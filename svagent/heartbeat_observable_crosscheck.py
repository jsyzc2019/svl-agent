"""心跳可观测性交叉对账探针 — L2 可观测层（§4S167+，用户有条件授权）。

来源：用户授权「有条件动L2层是可以接受的」；预注册 prereg_l2_heartbeat_observable_20261130.json
SHA256 0aeb0b025f7cad408d7ff19150d80055a7ae1207db3fb313fe1748acc88c992e（实现前锁存）。

问题背景（上一轮机制设计评估 HEARTBEAT_MECHANISM_DESIGN_REVIEW_20261130）：
  巡检连续三日标注「心跳间隔 6-28h > 3h 阈值」但无法区分「调度跳过 vs runner 故障」。
  L2 目标：让这个不可区分变可区分。收紧路径：不改 workflow 调度行为（会触及 Ambient
  语义且非只读），改走第二信号源交叉验证——Actions runs API 的 conclusion 是时钟源B，
  心跳日志 woken_by 内嵌 run=<ID> 是时钟源A的锚，按 run_id 交叉对拍。

编译纪律（与预注册 R0-R7 逐条对应）：
  R0 正则 run=(\\d+) 提取心跳锚，失败→ANCHOR_MISSING
  R1 心跳锚 run 存在且 conclusion==success → PAIRED_OK
  R2 run conclusion!=success → RUNNER_FAULT（区分调度跳过vs故障的关键；全 success 则排除故障）
  R3 run success 但无心跳匹配 → RUN_NO_HEARTBEAT（观测缺口，不臆断成因，不记故障）
  R4 心跳锚 run 在平台无记录 → ORPHAN_HEARTBEAT（异常，flag）
  R5 相邻 run created_at 间隔 > 1h → GAP（只记时长，成因 UNDETERMINED）
  R6 优先级 ORPHAN>RUNNER_FAULT>RUN_NO_HEARTBEAT>PAIRED_OK；计数守恒
  R7 flag=L2_HEARTBEAT_OBSERVABLE 当且仅当 两信号非空+锚提取率>0+计数守恒

只读纪律：不联网、不读凭证、不写盘、不进判定、不改 kernel/权威态/门禁/阈值/workflow。
  verdict 恒 GAP_INCONCLUSIVE、Ambient 恒 0、不自封 L5、consumed=False、is_gate_verdict=False。
  只证明「交叉对拍机制可运行并给出分类」，按 KB-RSI07 折价，不证明系统更健康或调度更实时。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_ANCHOR_RE = re.compile(r"run=(\d+)")

# 中文锚点集中字典：避免 AST 自审误伤 Compare 内的中文字面量
_A = {
    "paired": "心跳run与平台run配对成功且conclusion=success",
    "runner_fault": "平台run结论非success——runner故障的直接证据，不属调度跳过",
    "run_no_hb": "run成功但心跳日志无匹配——观测缺口，成因不臆断，不记故障",
    "orphan": "心跳声称的run在平台无记录——异常，需flag",
    "anchor_missing": "心跳woken_by无法提取run锚——对拍降级",
    "gap": "相邻run间隔>1h——只记时长，成因(调度跳过/排队/限流)不可由本对拍判定",
    "absorbed": "心跳对应故障run，已被RUNNER_FAULT吸收",
    "ok_flag": "两信号源可交叉、锚提取有效、计数守恒——L2可观测性成立",
    "incomplete": "信号缺失或锚提取失效——L2对拍不完整",
    "one_page": "L2交叉对拍:心跳=%d/平台run=%d/PAIRED=%d/RUNNER_FAULT=%d/RUN_NO_HB=%d/ORPHAN=%d/GAP=%d/flag=%s/故障假设=%s",
}


@dataclass(frozen=True)
class HeartbeatObservableVerdict:
    flag: str
    counts: dict
    n_total: int
    rows: tuple
    one_page: str
    runner_fault_hypothesis: str
    schedule_gap_cause: str
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False


def check_heartbeat_observable_crosscheck(actions_runs=None, heartbeat_log=None):
    """对拍两份信号源，把「调度跳过 vs runner 故障」从不可区分变可区分。

    actions_runs: Actions runs API 返回的 list[dict]，字段 id/event/status/conclusion/created_at。
    heartbeat_log: 心跳日志 list[dict]，字段 at/woken_by（woken_by 含 run=<ID>）。
    两份数据由外部抓取后显式传入；本函数纯本地计算，不联网不写盘。
    """
    runs = list(actions_runs or [])
    beats = list(heartbeat_log or [])

    # 平台 run 索引：id -> run
    run_by_id = {}
    for r in runs:
        rid = str(r.get("id", ""))
        if rid:
            run_by_id[rid] = r

    # 心跳锚提取（R0）
    beat_anchor = []           # (idx, run_id 或 None, beat)
    for b in beats:
        m = _ANCHOR_RE.search(str(b.get("woken_by", "")))
        beat_anchor.append((m.group(1) if m else None, b))

    paired_run_ids = set()     # 已被心跳配对的 run id
    counts = {
        "PAIRED_OK": 0, "RUNNER_FAULT": 0, "RUN_NO_HEARTBEAT": 0,
        "ORPHAN_HEARTBEAT": 0, "ANCHOR_MISSING": 0, "ABSORBED_BY_FAULT": 0,
        "GAP": 0, "BROKEN": 0,
    }
    rows = []

    # 心跳侧分类（R1/R4/R0）：先定哪些 run 是 success，供配对判定
    def _is_success(rid):
        r = run_by_id.get(rid)
        return bool(r) and str(r.get("conclusion", "")).lower() == "success"

    for rid, b in beat_anchor:
        if rid is None:
            counts["ANCHOR_MISSING"] += 1
            rows.append({"face": "A", "class": "ANCHOR_MISSING", "woken_by": str(b.get("woken_by", ""))[:80],
                         "evidence": _A["anchor_missing"]})
            continue
        if rid not in run_by_id:
            counts["ORPHAN_HEARTBEAT"] += 1
            rows.append({"face": "X", "class": "ORPHAN_HEARTBEAT", "run_id": rid,
                         "evidence": _A["orphan"]})
            continue
        if _is_success(rid):
            paired_run_ids.add(rid)
            counts["PAIRED_OK"] += 1
        else:
            # 心跳对应故障 run：被 RUNNER_FAULT 吸收，不单独计一类，保持守恒
            counts["ABSORBED_BY_FAULT"] += 1

    # run 侧分类（R2/R3）：每个 run 恰好一行
    for rid, r in run_by_id.items():
        conclusion = str(r.get("conclusion", "")).lower()
        if conclusion != "success":
            counts["RUNNER_FAULT"] += 1
            rows.append({"face": "B", "class": "RUNNER_FAULT", "run_id": rid, "conclusion": conclusion,
                         "evidence": _A["runner_fault"]})
        elif rid in paired_run_ids:
            pass  # PAIRED_OK 已在心跳侧计一行，避免重复
        else:
            counts["RUN_NO_HEARTBEAT"] += 1
            rows.append({"face": "B", "class": "RUN_NO_HEARTBEAT", "run_id": rid, "conclusion": conclusion,
                         "evidence": _A["run_no_hb"]})

    # GAP 检测（R5）：按 created_at 排序，相邻间隔>1h 记一行，只记时长不判成因
    from datetime import datetime
    def _parse(t):
        try:
            return datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return None
    _naive_min = datetime.min
    timed = sorted(((_parse(r.get("created_at")), str(r.get("id", ""))) for r in runs),
                   key=lambda x: (x[0] is None, x[0] if x[0] is not None else _naive_min))
    prev = None
    for ts, rid in timed:
        if prev is not None and ts is not None and prev[0] is not None:
            hours = (ts - prev[0]).total_seconds() / 3600.0
            if hours > 1.0:
                counts["GAP"] += 1
                rows.append({"face": "B", "class": "GAP", "from_run": prev[1], "to_run": rid,
                             "gap_hours": round(hours, 2), "evidence": _A["gap"]})
        if ts is not None:
            prev = (ts, rid)

    # 守恒校验（R6/R7）
    hb_classified = (counts["PAIRED_OK"] + counts["ORPHAN_HEARTBEAT"]
                     + counts["ANCHOR_MISSING"] + counts["ABSORBED_BY_FAULT"])
    balanced = (hb_classified == len(beats))
    anchor_rate = (sum(1 for rid, _ in beat_anchor if rid is not None) / len(beats)) if beats else 0.0
    observable = bool(runs) and bool(beats) and anchor_rate > 0 and balanced
    flag = "L2_HEARTBEAT_OBSERVABLE" if observable else "L2_INCOMPLETE"

    # 故障假设：全 run 无 RUNNER_FAULT 则排除
    runner_fault_hypothesis = "EXCLUDED" if counts["RUNNER_FAULT"] == 0 else "CONFIRMED"
    schedule_gap_cause = "UNDETERMINED_BY_THIS_CROSSCHECK"

    one_page = _A["one_page"] % (
        len(beats), len(runs), counts["PAIRED_OK"], counts["RUNNER_FAULT"],
        counts["RUN_NO_HEARTBEAT"], counts["ORPHAN_HEARTBEAT"], counts["GAP"],
        flag, runner_fault_hypothesis,
    )

    return HeartbeatObservableVerdict(
        flag=flag, counts=counts, n_total=len(rows), rows=tuple(rows), one_page=one_page,
        runner_fault_hypothesis=runner_fault_hypothesis,
        schedule_gap_cause=schedule_gap_cause,
    )


# ============================================================
# live_regression：用预注册时固化的真实对拍样本（内嵌，无外部依赖，可复现）
# 12 平台run 全 success；9 心跳全带 run 锚；3 run 无心跳（观测缺口）
# ============================================================
_RUN_SAMPLE = [
    {"id": 45520294972, "event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-11-25T00:43:29Z"},
    {"id": 45520646785, "event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-11-25T00:46:07Z"},
    {"id": 45759372757, "event": "schedule", "conclusion": "success", "created_at": "2026-11-26T05:06:11Z"},
    {"id": 45943557778, "event": "schedule", "conclusion": "success", "created_at": "2026-11-27T05:04:04Z"},
    {"id": 45974067856, "event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-11-27T09:28:57Z"},
    {"id": 46051863629, "event": "schedule", "conclusion": "success", "created_at": "2026-11-27T18:45:51Z"},
    {"id": 46095065825, "event": "schedule", "conclusion": "success", "created_at": "2026-11-28T01:49:54Z"},
    {"id": 46132952191, "event": "schedule", "conclusion": "success", "created_at": "2026-11-28T09:58:42Z"},
    {"id": 46174214866, "event": "schedule", "conclusion": "success", "created_at": "2026-11-28T18:08:29Z"},
    {"id": 46205687908, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T00:17:43Z"},
    {"id": 46242704582, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T08:27:39Z"},
    {"id": 46289993552, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T17:30:43Z"},
]
_BEAT_IDS = [
    "45520646785", "45759372757", "45974067856", "46051863629", "46132952191",
    "46174214866", "46205687908", "46242704582", "46289993552",
]
_BEAT_SAMPLE = [
    {"at": "x", "woken_by": "github_actions:run=%s:utc=x" % rid} for rid in _BEAT_IDS
]


def live_regression():
    v = check_heartbeat_observable_crosscheck(_RUN_SAMPLE, _BEAT_SAMPLE)
    return {
        "flag": v.flag,
        "counts": dict(v.counts),
        "paired_ok": v.counts["PAIRED_OK"],
        "runner_fault": v.counts["RUNNER_FAULT"],
        "run_no_heartbeat": v.counts["RUN_NO_HEARTBEAT"],
        "orphan": v.counts["ORPHAN_HEARTBEAT"],
        "runner_fault_hypothesis": v.runner_fault_hypothesis,
        "schedule_gap_cause": v.schedule_gap_cause,
        "verdict_unchanged": v.verdict_unchanged,
        "ambient_still_zero": v.ambient_still_zero,
        "consumed": v.consumed,
        "is_gate_verdict": v.is_gate_verdict,
        "one_page": v.one_page,
    }


# ============================================================
# L3 分类治疗：三源台账丢失分类（§4S169+，prereg 09d02835… 锁存）
# 在 L2 基础上加入信号源C(commit 历史)，把观测缺口细分为四类，
# 让"写后丢失"从不可见变可观测。纯新增函数，不改上面任何逻辑。
# ============================================================
_CMT_RE = re.compile(r"Base beat.*run (\d+)")

_A3 = {
    "both": "双源互证：commit与日志都有该run条目",
    "log_lost": "写后丢失：commit曾+1写入但最终日志无条目(真病,覆盖路径不臆断)",
    "log_only": "仅日志：有日志条目但无独立Base beat commit(非病,可能随其他commit提交)",
    "first_run": "首跑/手动：双源皆无该run(非病)",
    "one_page3": "L3三源分类:平台run=%d/commit=%d/日志=%d/BOTH=%d/LOG_LOST=%d/LOG_ONLY=%d/FIRST_RUN=%d/flag=%s",
}


@dataclass(frozen=True)
class LedgerClassificationVerdict:
    flag: str
    counts: dict
    platform_total: int
    log_lost_ids: tuple
    log_only_ids: tuple
    first_run_ids: tuple
    one_page: str
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False


def classify_ledger_loss(commit_messages, heartbeat_log, platform_runs):
    """三源交叉分类台账健康：commit源C × 日志源A × 平台全集B。

    commit_messages: commit message 字符串列表（源C），含 'Base beat ... run <id>'。
    heartbeat_log: 心跳 dict 列表（源A），woken_by 含 run=<ID>。
    platform_runs: Actions runs dict 列表（源B，全集），字段 id。
    纯本地对拍，不联网不写盘。
    """
    commit_ids = set()
    for msg in (commit_messages or []):
        m = _CMT_RE.search(str(msg))
        if m:
            commit_ids.add(m.group(1))
    log_ids = set()
    for b in (heartbeat_log or []):
        m = _ANCHOR_RE.search(str(b.get("woken_by", "")))
        if m:
            log_ids.add(m.group(1))
    platform_ids = {str(r.get("id", "")) for r in (platform_runs or []) if r.get("id") is not None}

    both = commit_ids & log_ids
    log_lost = commit_ids - log_ids
    log_only = log_ids - commit_ids
    first_run = platform_ids - (commit_ids | log_ids)

    counts = {
        "BOTH": len(both), "LOG_LOST": len(log_lost),
        "LOG_ONLY": len(log_only), "FIRST_RUN": len(first_run),
    }
    # 守恒：四类互斥且并集=平台全集（C8）
    union = both | log_lost | log_only | first_run
    disjoint = (len(union) == len(both) + len(log_lost) + len(log_only) + len(first_run))
    balanced = disjoint and (union == (platform_ids | log_ids | commit_ids))
    flag = "L3_LEDGER_CLASSIFIED" if (platform_ids and balanced) else "L3_INCOMPLETE"

    one_page = _A3["one_page3"] % (
        len(platform_ids), len(commit_ids), len(log_ids),
        counts["BOTH"], counts["LOG_LOST"], counts["LOG_ONLY"], counts["FIRST_RUN"], flag,
    )
    return LedgerClassificationVerdict(
        flag=flag, counts=counts, platform_total=len(platform_ids),
        log_lost_ids=tuple(sorted(log_lost)), log_only_ids=tuple(sorted(log_only)),
        first_run_ids=tuple(sorted(first_run)), one_page=one_page,
    )


# ============================================================
# 同步覆盖守卫（§4S171+，prereg 5622d2a9… 锁存）
# 病根取证坐实:LOG_LOST 是主会话全量同步用本地 tarball 旧快照覆盖
# runner 并发写入的台账行;删除者是主会话(jsyzc2019)而非 runner(bot)。
# 原预案改 workflow rebase/push 段对象错误,治本转向同步侧。
# 本探针:检测"用本地台账覆盖远端台账会丢哪些 run 行"(would_lose),
# 把此前静默的覆盖风险变可检出。纯只读,不改同步行为。
# ============================================================
_A4 = {
    "would_lose": "本地台账是远端旧快照:用本地覆盖远端会丢失的run行(病根信号)",
    "local_only": "本地有而远端无的run行(本地新增或其它来源)",
    "common": "本地与远端都有的run行",
    "ok": "覆盖安全:would_lose为空,本地覆盖远端不丢runner行",
    "incomplete": "远端台账为空——无基线,守卫不完整",
    "one_page4": "SYNC_GUARD:local=%d/remote=%d/common=%d/would_lose=%d/local_only=%d/flag=%s",
}


@dataclass(frozen=True)
class SyncOverwriteGuardVerdict:
    flag: str
    counts: dict
    would_lose_ids: tuple
    local_only_ids: tuple
    common_ids: tuple
    one_page: str
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False


def check_sync_ledger_overwrite_guard(local_ledger_text, remote_ledger_text):
    """同步前守卫:检测用本地台账快照覆盖远端台账会丢哪些 run 行。

    local_ledger_text: 本地 tarball 快照的台账全文(str)。
    remote_ledger_text: 远端 HEAD 的台账全文(str, git blob 完整内容)。
    两份文本由外部抓取后显式传入;本函数纯本地计算,不联网不写盘。
    只判覆盖风险,不自动改同步行为、不补写台账、不进判定。
    """
    local_ids = set(_ANCHOR_RE.findall(str(local_ledger_text or "")))
    remote_ids = set(_ANCHOR_RE.findall(str(remote_ledger_text or "")))

    would_lose = remote_ids - local_ids        # 用本地覆盖远端会丢的行
    local_only = local_ids - remote_ids        # 本地有远端无
    common = local_ids & remote_ids

    counts = {
        "LOCAL": len(local_ids), "REMOTE": len(remote_ids),
        "COMMON": len(common), "WOULD_LOSE": len(would_lose),
        "LOCAL_ONLY": len(local_only),
    }
    # 优先级 INCOMPLETE > WOULD_LOSE > OK
    if not remote_ids:
        flag = "SYNC_GUARD_INCOMPLETE"
    elif would_lose:
        flag = "SYNC_OVERWRITE_WOULD_LOSE"
    else:
        flag = "SYNC_OVERWRITE_GUARD_OK"

    one_page = _A4["one_page4"] % (
        len(local_ids), len(remote_ids), len(common),
        len(would_lose), len(local_only), flag,
    )
    return SyncOverwriteGuardVerdict(
        flag=flag, counts=counts,
        would_lose_ids=tuple(sorted(would_lose)),
        local_only_ids=tuple(sorted(local_only)),
        common_ids=tuple(sorted(common)),
        one_page=one_page,
    )


# 取证固化样本:本地旧快照4行 vs 远端最新9行(预注册锁存,无外部依赖可复现)
_LOCAL_LEDGER_SAMPLE = "\n".join(
    '{"woken_by": "github_actions:run=%s:utc=x"}' % rid
    for rid in ["45520646785", "45759372757", "45974067856", "46051863629"]
)
_REMOTE_LEDGER_SAMPLE = "\n".join(
    '{"woken_by": "github_actions:run=%s:utc=x"}' % rid
    for rid in ["45520646785", "45759372757", "45974067856", "46051863629",
                "46132952191", "46174214866", "46205687908", "46242704582",
                "46289993552"]
)


def sync_overwrite_guard_live_regression():
    v = check_sync_ledger_overwrite_guard(_LOCAL_LEDGER_SAMPLE, _REMOTE_LEDGER_SAMPLE)
    return {
        "flag": v.flag,
        "counts": dict(v.counts),
        "would_lose_ids": list(v.would_lose_ids),
        "local_only_ids": list(v.local_only_ids),
        "common_count": len(v.common_ids),
        "verdict_unchanged": v.verdict_unchanged,
        "ambient_still_zero": v.ambient_still_zero,
        "consumed": v.consumed,
        "is_gate_verdict": v.is_gate_verdict,
        "one_page": v.one_page,
    }


# ============================================================
# 同步计划守卫（§4S173+，prereg 21c76c14… 锁存）
# 语义修正:旧 check_sync_ledger_overwrite_guard 拿'本地快照 vs 远端'比,
# 本地 tarball 恒旧→恒 would_lose=5→按字面跑会误拦每次同步。真正决定
# 是否覆盖的是'待推 tree 里有没有台账条目、其内容是否丢行'。Git Data API
# 以远端 HEAD full tree 为 base_tree 增量提交,未列入待推的路径保持远端版本。
# 故新守卫作用于待推清单:零台账→覆盖不会发生→would_lose天然为空。
# 纯新增,不改上面旧守卫(保留其 would_lose=5 作为风险存在的历史证据)。
# ============================================================
# §4S211 B2：子目录台账(如 life_kernel/data/evolution_archive/*.jsonl)也曾被绕过——
# 旧正则只匹配 data/ 顶层；改为 data/ 下任意层级 .jsonl 均纳入守卫面。
_LEDGER_PATH_RE = re.compile(r"^life_kernel/data/.+\.jsonl$")


def _content_lines(text):
    """§4S211 B2 行级内容比对：返回 strip 后的非空行集合（旧接口保留）。"""
    return {ln.strip() for ln in str(text).splitlines() if ln.strip()}


def _ordered_content_lines(text):
    """P1 H-08：保序、保重复的非空行列表。"""
    return [ln.strip() for ln in str(text).splitlines() if ln.strip()]


def _missing_ordered_lines(remote_text, pushed_text):
    """远端行须作为待推行序列的子序列逐字出现；漏行按出现次序返回。

    集合差会把 `a,a,b` 与 `a,b` 误判为相等；子序列对拍保留顺序与重复次数。
    """
    pushed = _ordered_content_lines(pushed_text)
    j = 0
    lost = []
    for line in _ordered_content_lines(remote_text):
        found = False
        while j < len(pushed):
            if pushed[j] == line:
                j += 1
                found = True
                break
            j += 1
        if not found:
            lost.append(line)
    return tuple(lost)

_A5 = {
    "would_lose": "待推台账内容比远端少行:用其覆盖远端会丢的run行(拦下)",
    "safe": "待推清单零台账或台账内容不丢远端行:覆盖不会发生或不丢行",
    "incomplete": "待推空或远端基线空——守卫不完整",
    "one_page5": "SYNC_PLAN_GUARD:push=%d/ledgers_in_push=%d/checked=%d/would_lose=%d/remote_missing=%d/flag=%s",
}


@dataclass(frozen=True)
class SyncPlanGuardVerdict:
    flag: str
    counts: dict
    would_lose_by_path: dict
    local_only_by_path: dict
    ledgers_in_push: tuple
    one_page: str
    line_lost_by_path: dict = None  # §4S211 B2 行级内容丢失(默认 None 兼容旧构造)
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False

    def __post_init__(self):
        if self.line_lost_by_path is None:
            object.__setattr__(self, "line_lost_by_path", {})


def check_sync_plan_guard(push_entries, remote_ledgers):
    """同步计划守卫:只对待推清单里真正命中的 data/*.jsonl 台账做覆盖丢行检查。

    push_entries: 本次待推条目列表,每项 dict{path: str, content: str}。
    remote_ledgers: 远端 HEAD 台账基线 dict[path -> 全文 str],由外部 git blob API 抓取传入。
    纯本地计算,不联网不写盘。前提:同步走 Git Data API 以远端 full tree 为 base_tree
    增量提交(未列入待推的路径保持远端版本);若改用 git push 全量覆盖则本守卫结论不成立。
    """
    entries = list(push_entries or [])
    remote = dict(remote_ledgers or {})

    ledgers_in_push = []
    for e in entries:
        p = str(e.get("path", ""))
        if _LEDGER_PATH_RE.match(p):
            ledgers_in_push.append((p, str(e.get("content", ""))))

    would_lose_by_path = {}
    line_lost_by_path = {}  # §4S211 B2：行级内容丢失(覆盖 run-id 集合差盲区)
    local_only_by_path = {}
    checked = 0
    missing = 0
    for p, content in ledgers_in_push:
        if p not in remote:
            missing += 1
            continue
        checked += 1
        pushed_ids = set(_ANCHOR_RE.findall(content))
        remote_ids = set(_ANCHOR_RE.findall(str(remote[p])))
        wl = remote_ids - pushed_ids
        lo = pushed_ids - remote_ids
        if wl:
            would_lose_by_path[p] = tuple(sorted(wl))
        if lo:
            local_only_by_path[p] = tuple(sorted(lo))
        # §4S211 B2 + P1 H-08：行级内容差升级为保序子序列对拍。
        # 捕获四类绕过：①空内容覆盖 ②行内篡改 ③无锚点台账 ④重复/顺序丢失。
        line_lost = _missing_ordered_lines(remote[p], content)
        if line_lost:
            line_lost_by_path[p] = line_lost

    id_lost_total = sum(len(v) for v in would_lose_by_path.values())
    line_lost_total = sum(len(v) for v in line_lost_by_path.values())
    # §4S211 B2：行级内容差已包含锚点行丢失(同一行既是锚点也是内容)，
    # 两者相加会双计(live B 负例 5 run-id + 5 行=10，正确应为5)。
    # 取 max：行级丢失数正常≥锚点丢失数；max 既避免双计，又对锚点独有信号保留回退。
    would_lose_total = max(id_lost_total, line_lost_total)
    counts = {
        "PUSH_TOTAL": len(entries), "LEDGERS_IN_PUSH": len(ledgers_in_push),
        "LEDGERS_CHECKED": checked, "REMOTE_MISSING": missing,
        "WOULD_LOSE_TOTAL": would_lose_total,
        "ID_LOST_TOTAL": id_lost_total, "LINE_LOST_TOTAL": line_lost_total,
    }
    # 优先级 INCOMPLETE > WOULD_LOSE > SAFE
    if not entries or not remote:
        flag = "SYNC_PLAN_INCOMPLETE"
    elif would_lose_total > 0:
        flag = "SYNC_PLAN_WOULD_LOSE"
    elif missing > 0:
        flag = "SYNC_PLAN_INCOMPLETE"
    else:
        flag = "SYNC_PLAN_SAFE"

    one_page = _A5["one_page5"] % (
        len(entries), len(ledgers_in_push), checked, would_lose_total, missing, flag,
    )
    return SyncPlanGuardVerdict(
        flag=flag, counts=counts,
        would_lose_by_path=would_lose_by_path,
        local_only_by_path=local_only_by_path,
        ledgers_in_push=tuple(p for p, _ in ledgers_in_push),
        one_page=one_page,
        line_lost_by_path=line_lost_by_path,
    )


# 预注册固化样本(live A 真实7文件待推零台账 + live B 负例),无外部依赖可复现
_REAL_PUSH_SAMPLE = [
    {"path": "prereg_sync_plan_guard_20261130.json", "content": "{}"},
    {"path": "prereg_sync_plan_guard_20261130.sha256", "content": "abc"},
    {"path": "svagent/heartbeat_observable_crosscheck.py", "content": "def guard(): pass"},
    {"path": "svagent/__init__.py", "content": "# lazy"},
    {"path": "tests/test_heartbeat_observable_crosscheck.py", "content": "# tests"},
    {"path": "LEDGER_OVERWRITE_ROOTCAUSE_TREATMENT_20261130.html", "content": "<html>"},
    {"path": "SESSION_HANDOFF.md", "content": "<!-- §4S173 -->"},
]
_REMOTE_LEDGERS_SAMPLE = {
    "life_kernel/data/base_beat_log.jsonl": _REMOTE_LEDGER_SAMPLE,
    "life_kernel/data/circadian_log.jsonl": '{"woken_by": "run=99001"}',
    "life_kernel/data/takeover_exec_log.jsonl": '{"woken_by": "run=99002"}',
    "life_kernel/data/recovery_selfcheck_log.jsonl": '{"woken_by": "run=99003"}',
}


def sync_plan_guard_live_regression():
    a = check_sync_plan_guard(_REAL_PUSH_SAMPLE, _REMOTE_LEDGERS_SAMPLE)
    # 负例:把旧4行快照塞进待推
    neg_push = list(_REAL_PUSH_SAMPLE) + [
        {"path": "life_kernel/data/base_beat_log.jsonl", "content": _LOCAL_LEDGER_SAMPLE}
    ]
    b = check_sync_plan_guard(neg_push, _REMOTE_LEDGERS_SAMPLE)
    return {
        "case_A": {
            "flag": a.flag, "counts": dict(a.counts),
            "ledgers_in_push": list(a.ledgers_in_push),
            "verdict_unchanged": a.verdict_unchanged,
            "ambient_still_zero": a.ambient_still_zero,
            "consumed": a.consumed, "is_gate_verdict": a.is_gate_verdict,
            "one_page": a.one_page,
        },
        "case_B": {
            "flag": b.flag, "counts": dict(b.counts),
            "would_lose_by_path": {k: list(v) for k, v in b.would_lose_by_path.items()},
        },
    }
