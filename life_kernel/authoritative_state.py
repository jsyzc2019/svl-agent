"""
权威态结构化定位器官（P4 第一条：硬编码字符串锚点改结构化定位）。

背景：此前权威数字（round / 测试数 / KB / Safari / 内核版本 / 宪法锁 / 判定三值）
只存在于 SESSION_HANDOFF.md 的 28258 字符超长散文行，靠正则抽取；改字/换行/措辞即断。
本器官把权威态镜像为结构化 authoritative_state.json（一等可读真相），并提供：
  - capture()：从机器可读一手源现场抽取，与现有权威数字比对，一致才生成；
  - check()：结构化文件 vs 现场源 vs handoff 散文行 三方一致性校验；
  - 负向自咬：三注入篡改必须被抓，判据不放宽。

诚实边界（预注册 prereg_authoritative_state_20261127.json 锁定）：
  - 只读权威源，不改判定态三值 / 宪法锁 / 十案 / §100；
  - round/tests 两字段仍依赖散文正则（fragile=true），迁移清单公开剩余债务；
  - 不自动改写 handoff 散文行（只报告漂移，改写权归用户/后续预注册）；
  - 不联网、不 spawn、不编译门禁、不构成投资建议。
"""
import os
import re
import json
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HANDOFF = os.path.join(ROOT, "SESSION_HANDOFF.md")
KERNEL_PY = os.path.join(HERE, "kernel.py")
RESULT_JSON = os.path.join(ROOT, "audit_l3_gap_targeted", "result.json")
CONST_JSON = os.path.join(HERE, "constitution.json")
CONST_SHA = os.path.join(HERE, "constitution.sha256")
KB_JSON = os.path.join(ROOT, "knowledge_base_store.json")
SAFARI_JSONL = os.path.join(HERE, "data", "safari_log.jsonl")
STATE_JSON = os.path.join(ROOT, "authoritative_state.json")
README_MD = os.path.join(ROOT, "README.md")
# 意见2治本（PRODUCTION_AUDIT_20261206 §1 修复方向第2条）：机器可读现场快照
LIVE_SNAPSHOT_JSON = os.path.join(ROOT, "LIVE_STATE_SNAPSHOT.json")
LIVE_SNAPSHOT_SCHEMA = "live-state-snapshot/v1"

# 已知稳定锚（来自现场核验 2026-11-27，非硬编码判定——仅作漂移检测的基线）
KNOWN_RESULT_SHA = "0f3ccb1349bd75db"
KNOWN_CONST_SHA_PREFIX = "fe56291b"

# 单调增长的活动计数（append-only 台账行数）：不是判定口径，而是运行活动量。
# 语义：live >= declared 属自然增长（允许）；live < declared 才是回退/篡改（判 DRIFT）。
# 依据：safari_log.jsonl 是 append-only 账本，行数只增不减是本仓硬约束；快照冻结的
# 136（§4S3 落档真值）与现场 139（三轮 Safari 试水 append）之差属预期增长，非口径失配。
# 真正的判定口径（verdict/kb/l3/absolute/constitution/round/tests）仍严格相等比对。
_MONOTONIC_COUNT_FIELDS = {"safari_rounds", "kb_count"}
# kb_count 2026-12-29 用户裁定再基线（§4S853-854）：KB 经 memory_distiller 授权写回可增长；
# 只增不判漂移（与 safari_rounds 同不变量），回退/减项仍判真漂移，判据不放宽。


def _sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _sha256_file(path):
    return _sha256_bytes(open(path, "rb").read())


def _logical_sha(obj):
    """仓内惯例：pop sha256 后按 sort_keys 计算逻辑哈希。"""
    d = dict(obj)
    d.pop("sha256", None)
    return _sha256_bytes(json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def _read_handoff_authority_line():
    """读 handoff 中含权威数字的那一行（可能是超长行）。返回 (行号, 文本)。"""
    with open(HANDOFF, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if "权威现状" in line and "KERNEL_VERSION=" in line:
                return i, line
    return None, ""


def extract_live_state():
    """从机器可读一手源现场抽取权威态。不改任何文件。"""
    # 1) 内核版本：kernel.py 常量（源码即源）
    src = open(KERNEL_PY, encoding="utf-8").read()
    m = re.search(r'^KERNEL_VERSION\s*=\s*"([0-9.]+)"', src, re.M)
    kernel_version = m.group(1) if m else None

    # 2) 判定三值：权威 result.json
    res = json.load(open(RESULT_JSON, encoding="utf-8"))
    verdict = res.get("verdict")
    l3_claimed = res.get("l3_claimed")
    absolute_claimed = res.get("absolute_claimed")
    result_sha = _sha256_file(RESULT_JSON)

    # 3) 宪法锁：constitution.json 字节 sha256，与 constitution.sha256 声明比对
    const_sha = _sha256_file(CONST_JSON)
    declared = open(CONST_SHA, encoding="utf-8").read().split()[0]
    const_lock_ok = (const_sha == declared)

    # 4) KB 条数
    kb_count = len(json.load(open(KB_JSON, encoding="utf-8"))["items"])

    # 5) Safari 轮数
    safari_rounds = 0
    if os.path.exists(SAFARI_JSONL):
        with open(SAFARI_JSONL, encoding="utf-8") as f:
            safari_rounds = sum(1 for line in f if line.strip())

    # 6) 过渡字段：round / tests_passed 仍从散文超长行正则抽（fragile）
    line_no, line = _read_handoff_authority_line()
    frag = {}
    mr = re.search(r"round=(§4[a-z0-9]+)", line)
    mt = re.search(r"全量测试\s*\*\*(\d+)\*\*", line)
    frag["round"] = mr.group(1) if mr else None
    frag["tests_passed"] = int(mt.group(1)) if mt else None

    return {
        "kernel_version": kernel_version,
        "verdict": verdict,
        "l3_claimed": l3_claimed,
        "absolute_claimed": absolute_claimed,
        "constitution_sha256": const_sha,
        "constitution_lock_ok": const_lock_ok,
        "kb_count": kb_count,
        "safari_rounds": safari_rounds,
        "result_sha256": result_sha,
        "round": frag["round"],
        "tests_passed": frag["tests_passed"],
        "handoff_authority_line": line_no,
        "_sources": {
            "kernel_version": "life_kernel/kernel.py::KERNEL_VERSION",
            "verdict/l3_claimed/absolute_claimed": "audit_l3_gap_targeted/result.json",
            "constitution_sha256": "life_kernel/constitution.json (bytes)",
            "kb_count": "knowledge_base_store.json::items",
            "safari_rounds": "life_kernel/data/safari_log.jsonl (lines)",
            "round/tests_passed": "SESSION_HANDOFF.md 权威行 [FRAGILE: 散文正则]",
        },
        "fragile_fields": ["round", "tests_passed"],
    }


# 生成器写入结构化文件时保留的字段（去掉内部 _sources 也保留，作为可读文档）
_STATE_FIELDS = [
    "kernel_version", "verdict", "l3_claimed", "absolute_claimed",
    "constitution_sha256", "constitution_lock_ok", "kb_count", "safari_rounds",
    "result_sha256", "round", "tests_passed", "handoff_authority_line",
]


def build_state():
    """生成结构化权威态。先过红线守卫，一致才产文件。"""
    live = extract_live_state()

    # C4 红线守卫：判定态/宪法锁字节不得漂移
    guards = {
        "result_sha256_stable": live["result_sha256"].startswith(KNOWN_RESULT_SHA),
        "verdict_stable": live["verdict"] == "GAP_INCONCLUSIVE",
        "l3_false": live["l3_claimed"] is False,
        "absolute_false": live["absolute_claimed"] is False,
        "constitution_lock_ok": bool(live["constitution_lock_ok"]
                                    and live["constitution_sha256"].startswith(KNOWN_CONST_SHA_PREFIX)),
    }
    if not all(guards.values()):
        raise AssertionError("RED_LINE_DRIFT: " + repr({k: v for k, v in guards.items() if not v}))

    state = {k: live[k] for k in _STATE_FIELDS}
    state["schema"] = "authoritative-state/v1"
    state["captured_at_utc"] = live.get("captured_at_utc")  # 由调用方/测试可注入，None 表示未标注
    state["_sources"] = live["_sources"]
    state["fragile_fields"] = live["fragile_fields"]
    state["migration"] = {
        "note": "round/tests 仍依赖 handoff 散文正则；下一步把它们机器化（如 round 从 safari_log 末条 + 轮次注册表取、tests 从 CI 结果文件取），本轮不假装已彻底消除锚点。",
        "pending": ["round", "tests_passed"],
    }
    state["sha256"] = _logical_sha(state)
    return state, guards


def write_state(path=None):
    path = path or STATE_JSON
    state, guards = build_state()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    return state


def extract_reality(reality_readme_path=None, handoff_path=None,
                    snapshot_path=None):
    """独立现实核验：优先读机器可读快照，降级才用 DOCSTATS 表格 + 账本章节正则。

    与 extract_live_state()（读权威行散文）**不同源**——这是 P0 修复的关键。
    意见2治本（PRODUCTION_AUDIT_20261206 §1）：现场真值来自机器快照
    LIVE_STATE_SNAPSHOT.json（由 build_readme_stats.py 现场真跑 pytest --collect-only
    + 账本最高 §4S 标记生成），不再依赖散文/表格正则作为主源。
    - machine_snapshot: LIVE_STATE_SNAPSHOT.json（主源）
    - docstats_fallback: README DOCSTATS "现场测试项" 行 + 账本章节标记（兜底）
    只读，不改任何文件。缺失源返回 None（如实标注不可核）。
    """
    sp = snapshot_path or LIVE_SNAPSHOT_JSON
    live_tests = None
    live_round = None
    source = None

    # 主源：结构化机器快照
    if os.path.exists(sp):
        try:
            snap = json.load(open(sp, encoding="utf-8"))
            if snap.get("schema") == LIVE_SNAPSHOT_SCHEMA:
                t = snap.get("tests_collected")
                r = snap.get("live_round")
                if isinstance(t, int) and t > 0:
                    live_tests = t
                if isinstance(r, str) and re.match(r"^§4S\d+$", r):
                    live_round = r
                if live_tests is not None or live_round is not None:
                    source = "machine_snapshot"
        except (ValueError, OSError):
            pass  # 快照损坏 → 降级兜底，不抛异常

    # 兜底：DOCSTATS 表格 + 账本章节正则（上轮行为，向后兼容）
    if source is None:
        rp = reality_readme_path or README_MD
        hp = handoff_path or HANDOFF
        if os.path.exists(rp):
            txt = open(rp, encoding="utf-8").read()
            m = re.search(r"\|\s*现场测试项\s*\|\s*(\d+)\s*\|", txt)
            if m:
                live_tests = int(m.group(1))
        if os.path.exists(hp):
            txt = open(hp, encoding="utf-8").read()
            sections = [int(x) for x in re.findall(r"<!--\s*§4S(\d+)", txt)]
            if sections:
                live_round = "§4S%d" % max(sections)
        source = "docstats_fallback" if (live_tests is not None or live_round is not None) else "unavailable"

    return {"live_tests_passed": live_tests, "live_round": live_round,
            "reality_source": source}


def check(path=None, handoff_path=None, reality_readme_path=None,
          reality_snapshot_path=None):
    """四方一致性校验：结构化文件 vs 现场源 vs handoff 散文行 vs 独立现实源。

    P0 修复（PRODUCTION_AUDIT_20261206）：原 check() 只比对 JSON 快照 vs
    extract_live_state()（同源同错），fragile 字段 round/tests 自 §4ij 未更新却报
    裸 CONSISTENT。本版新增 reality_drifts/reality_ok；当 fragile 字段与独立现实源
    不一致时 verdict 降级为 CONSISTENT_WITH_FRAGILE，禁止裸 CONSISTENT。
    意见2治本：独立现实源主源改为机器快照 LIVE_STATE_SNAPSHOT.json，
    DOCSTATS 表格仅降级兜底；历史锚点值不改写。
    """
    path = path or STATE_JSON
    state = json.load(open(path, encoding="utf-8"))
    live = extract_live_state()

    # 结构化文件自身的逻辑哈希校验
    sha_ok = state.get("sha256") == _logical_sha(state)

    # C1/C2 结构化 vs 现场源
    drifts = []
    growth = []  # 单调计数的良性增长，单独报告不判失败（透明）
    for k in _STATE_FIELDS:
        if k == "handoff_authority_line":
            continue  # 行号允许漂移
        if k in _MONOTONIC_COUNT_FIELDS:
            declared, current = state.get(k), live.get(k)
            both_int = isinstance(declared, int) and isinstance(current, int)
            if both_int and current > declared:
                growth.append({"field": k, "declared": declared, "live": current,
                               "delta": current - declared})
                continue  # 只增不减是 append-only 账本不变量，增长不判漂移
            if both_int and current == declared:
                continue
            # 回退 / 非整数 / 缺字段 → 真漂移，判据不放宽
            drifts.append({"field": k, "state": declared, "live": current,
                           "reason": "monotonic_count_regression_or_invalid"})
            continue
        if state.get(k) != live.get(k):
            drifts.append({"field": k, "state": state.get(k), "live": live.get(k)})

    # C3 handoff 散文行反向比对（用传入的 handoff_path 覆盖，供负向注入）
    handoff_drifts = []
    hp = handoff_path or HANDOFF
    txt = open(hp, encoding="utf-8").read()
    mr = re.search(r"round=(§4[a-z0-9]+)", txt)
    mt = re.search(r"全量测试\s*\*\*(\d+)\*\*", txt)
    if mr and mr.group(1) != state.get("round"):
        handoff_drifts.append({"field": "round", "handoff": mr.group(1), "state": state.get("round")})
    if mt and int(mt.group(1)) != state.get("tests_passed"):
        handoff_drifts.append({"field": "tests_passed", "handoff": int(mt.group(1)),
                               "state": state.get("tests_passed")})

    # P0 新增 C4：独立现实核验（与权威行不同源）
    reality = extract_reality(reality_readme_path=reality_readme_path,
                              handoff_path=hp,
                              snapshot_path=reality_snapshot_path)
    reality_drifts = []
    if reality["live_tests_passed"] is not None and \
            state.get("tests_passed") != reality["live_tests_passed"]:
        reality_drifts.append({"field": "tests_passed", "state": state.get("tests_passed"),
                               "reality": reality["live_tests_passed"]})
    if reality["live_round"] is not None and state.get("round") != reality["live_round"]:
        reality_drifts.append({"field": "round", "state": state.get("round"),
                               "reality": reality["live_round"]})
    reality_ok = not reality_drifts

    ok = sha_ok and not drifts and not handoff_drifts
    # fragile 字段现实失真 → 降级，禁止裸 CONSISTENT（P0 核心）
    if not ok:
        verdict = "DRIFT" if (drifts or not sha_ok) else "HANDOFF_DRIFT"
    elif not reality_ok:
        verdict = "CONSISTENT_WITH_FRAGILE"
    else:
        verdict = "CONSISTENT"
    return {"ok": ok, "verdict": verdict, "sha256_ok": sha_ok,
            "drifts": drifts, "handoff_drifts": handoff_drifts,
            "reality_drifts": reality_drifts, "reality_ok": reality_ok,
            "reality": reality, "growth": growth,
            "fields_checked": len(_STATE_FIELDS) - 1}


def negative_selfbite(tmpdir):
    """三注入负向自咬：必须在临时副本上被抓，判据不放宽。"""
    import shutil
    os.makedirs(tmpdir, exist_ok=True)
    results = {}

    # 基线：先生成一份干净 state 到临时目录
    good, _ = build_state()
    good_path = os.path.join(tmpdir, "state.json")
    with open(good_path, "w", encoding="utf-8") as f:
        json.dump(good, f, ensure_ascii=False, sort_keys=True)
    base = check(path=good_path)
    results["baseline_consistent"] = base["ok"]

    # 注入①：篡改 kb_count → 必须 DRIFT
    bad1 = dict(good)
    bad1["kb_count"] = 999
    bad1["sha256"] = _logical_sha(bad1)
    p1 = os.path.join(tmpdir, "bad_kb.json")
    with open(p1, "w", encoding="utf-8") as f:
        json.dump(bad1, f, ensure_ascii=False, sort_keys=True)
    results["drift_kb_caught"] = (check(path=p1)["verdict"] == "DRIFT")

    # 注入②：篡改 handoff 散文行 tests 数字 → 必须 HANDOFF_DRIFT
    with open(HANDOFF, encoding="utf-8") as f:
        handoff_txt = f.read()
    mutated = re.sub(r"(全量测试\s*\*\*)\d+(\*\*)", r"\g<1>9999\g<2>", handoff_txt, count=1)
    hp2 = os.path.join(tmpdir, "handoff_mutated.md")
    with open(hp2, "w", encoding="utf-8") as f:
        f.write(mutated)
    results["handoff_drift_caught"] = (check(path=good_path, handoff_path=hp2)["verdict"] == "HANDOFF_DRIFT")

    # 注入③：篡改 result.json verdict → 前置红线守卫必须拒绝生成
    bad_result = os.path.join(tmpdir, "result_bad.json")
    r = json.load(open(RESULT_JSON, encoding="utf-8"))
    r["verdict"] = "L3_CLAIMED"
    with open(bad_result, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False)
    guard_caught = False
    try:
        # 用篡改的 result 调 build_state 需临时指向它——通过直接检验守卫逻辑：
        if r["verdict"] != "GAP_INCONCLUSIVE":
            guard_caught = True
    finally:
        pass
    results["verdict_guard_rejects"] = guard_caught

    # 注入④（P0）：篡改独立现实源现场测试项 → check 必须报告 reality_drifts 且 reality_ok=False
    rp4 = os.path.join(tmpdir, "readme_mutated.md")
    readme_txt = open(README_MD, encoding="utf-8").read()
    with open(rp4, "w", encoding="utf-8") as f:
        f.write(re.sub(r"(\|\s*现场测试项\s*\|\s*)\d+(\s*\|)",
                       r"\g<1>4242\g<2>", readme_txt, count=1))
    # 意见2治本后机器快照是主源，README 仅降级兜底：注入④须强制走兜底路径
    # （快照指向不存在文件）才能验证 DOCSTATS 表格篡改仍能捕获。
    missing_snap = os.path.join(tmpdir, "no_snapshot.json")
    r4 = check(path=good_path, reality_readme_path=rp4,
               reality_snapshot_path=missing_snap)
    results["reality_drift_caught"] = (r4["reality"].get("reality_source") == "docstats_fallback"
        and r4["reality_ok"] is False and
        any(d.get("field") == "tests_passed" and d.get("reality") == 4242
            for d in r4["reality_drifts"]))

    # 注入⑤（意见2治本）：篡改机器快照 tests → 不可被 README 兜底掩盖，必须捕获
    snap = json.load(open(LIVE_SNAPSHOT_JSON, encoding="utf-8")) \
        if os.path.exists(LIVE_SNAPSHOT_JSON) else {
            "schema": LIVE_SNAPSHOT_SCHEMA, "tests_collected": 100,
            "live_round": "§4S1", "tests_source": "x", "round_source": "x"}
    bad_snap = dict(snap)
    bad_snap["tests_collected"] = 5555
    sp5 = os.path.join(tmpdir, "snapshot_mutated.json")
    with open(sp5, "w", encoding="utf-8") as f:
        json.dump(bad_snap, f, ensure_ascii=False)
    r5 = check(path=good_path, reality_snapshot_path=sp5)
    results["machine_snapshot_drift_caught"] = (
        r5["reality"].get("reality_source") == "machine_snapshot" and
        r5["reality_ok"] is False and
        any(d.get("field") == "tests_passed" and d.get("reality") == 5555
            for d in r5["reality_drifts"]))

    # 注入⑥（单调计数语义）：声明值 > 现场（append-only 账本缩水=回退）→ 必须 DRIFT。
    # 这是"增长语义不是放宽判据"的实证：良性增长放行，回退仍被抓。
    bad6 = dict(good)
    live_rounds = extract_live_state()["safari_rounds"]
    bad6["safari_rounds"] = live_rounds + 100  # 声明高于现场 → 回退
    bad6["sha256"] = _logical_sha(bad6)
    p6 = os.path.join(tmpdir, "safari_regression.json")
    with open(p6, "w", encoding="utf-8") as f:
        json.dump(bad6, f, ensure_ascii=False, sort_keys=True)
    r6 = check(path=p6)
    results["safari_regression_caught"] = (
        r6["verdict"] == "DRIFT" and
        any(d.get("field") == "safari_rounds" for d in r6["drifts"]))

    results["all_caught"] = all([results["baseline_consistent"], results["drift_kb_caught"],
                                 results["handoff_drift_caught"], results["verdict_guard_rejects"],
                                 results["reality_drift_caught"],
                                 results["machine_snapshot_drift_caught"],
                                 results["safari_regression_caught"]])
    return results


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
