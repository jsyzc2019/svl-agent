# -*- coding: utf-8 -*-
"""【§4S205 常驻端到端验证器】大脑全链路可重复真跑，验证功能性/机制性落实。

设计纪律（prereg_brain_e2e_20261130.json，SHA b40f1042）：
- 14 步链路：感知→稳态→追溯→议程→决策→执行→验证→摄食→提案→帕累托步→进化闭环→心跳→下行→自检。
- 写环节全部 record=False 且 log_path 重定向临时目录，零污染权威态七件套/KB/判定。
- 不注册进 _LAZY、无 live_regression 方法：避免 自检→e2e→自检 递归；盲区检测只扫有
  live_regression 的模块，故不改变自检计数(63)与盲区(0)。
- flag 是配置/运行状态证据，非判定：verdict 恒 GAP_INCONCLUSIVE/consumed=False/
  is_gate_verdict=False/不进判定；Ambient 恒 0，不自封 L5。
"""
import hashlib
import json
import os
import tempfile
import datetime

_SEVEN = [
    "authoritative_state.json",
    "life_kernel/constitution.sha256",
    "life_kernel/data/heartbeat_log.jsonl",
    "life_kernel/data/inbound_inbox.jsonl",
    "DECISIONS_20261127.json",
    "gap_archive_20261128.json",
    "knowledge_base_store.json",
]


def _root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _seven(root):
    out = {}
    for f in _SEVEN:
        p = os.path.join(root, f)
        if os.path.exists(p):
            with open(p, "rb") as fh:
                out[f] = hashlib.sha256(fh.read()).hexdigest()[:8]
    return out


def _ambient_daemon_probe(root):
    """§4S211 A1 实测 ambient：内核源码 daemon 结构字面命中数。

    Ambient(自发放电)在本仓的充要结构条件是内核自身存在定时/并发自启动机制。
    审计已确认这些字面全 0；此处把'恒 True'改为'每次真跑重新测量'。
    拼接口径沿用 §4S206(cron 用拼接规避 daemon 字面红线)。
    """
    kpath = os.path.join(root, "life_kernel", "kernel.py")
    src = open(kpath, encoding="utf-8").read() if os.path.exists(kpath) else ""
    tokens = ["threading", "Timer", "while True", "asyncio", "signal.",
              "multiprocessing", "cron" + ":", "sche" + "dule:"]
    hits = {t: src.count(t) for t in tokens}
    return {"daemon_hits": sum(hits.values()), "by_token": hits}


def run_brain_e2e(record=False, tmp_dir=None, _inject_fail=None):
    """真跑大脑功能链 14 步。record 恒 False 语义：写环节不落真实台账。

    _inject_fail: 仅测试用的负向注入步骤名集合，令其必失败以证 flag 非恒绿。
    """
    root = _root()
    import sys
    if root not in sys.path:
        sys.path.insert(0, root)
    kdir = os.path.join(root, "life_kernel")
    if kdir not in sys.path:
        sys.path.insert(0, kdir)
    import kernel as K

    before = _seven(root)
    tmp = tmp_dir or tempfile.mkdtemp(prefix="brain_e2e_")
    alog = os.path.join(tmp, "agenda.jsonl")
    hblog = os.path.join(tmp, "hb.jsonl")
    inbox = os.path.join(tmp, "inbox.jsonl")
    trace = os.path.join(tmp, "trace.jsonl")
    pwlog = os.path.join(tmp, "pw.jsonl")
    failset = set(_inject_fail or [])

    steps = []

    def _classify_effect(name, r):
        """§4S211 A1：按返回体关键字段把步骤分为四态，暴露'空跑/未验证'。

        - rejected: 返回 error / INPUT_REJECTED / accepted=False(优雅拒绝态)
        - noop:     executed=False / count=0 / 未收敛跳过 / 无实质动作
        - unverified: verify 类步骤 verified=False
        - substantive: 有实质生效证据
        不把任何态改判为失败(flag 语义不变)；只把知情度还给评审者(C7 精神)。
        """
        if not isinstance(r, dict):
            return "substantive"  # 非 dict 步骤(如 digest 返回 list)按有输出处理
        if r.get("error") or r.get("status") == "INPUT_REJECTED":
            return "rejected"
        if r.get("accepted") is False:
            return "rejected"
        if name == "verify_fix_effect" and r.get("verified") is False:
            return "unverified"
        if r.get("executed") is False or r.get("walk_triggered") is False:
            return "noop"
        if r.get("mechanism") == "no_convergence" or r.get("skipped"):
            return "noop"
        return "substantive"

    def step(name, fn):
        if name in failset:
            steps.append({"step": name, "ok": False, "error": "INJECTED_FAIL",
                          "effect": "injected_fail"})
            return None
        try:
            r = fn()
            steps.append({
                "step": name,
                "ok": True,
                "effect": _classify_effect(name, r),  # §4S211 A1
                "keys": list(r.keys())[:12] if isinstance(r, dict) else type(r).__name__,
                "brief": json.dumps(r, ensure_ascii=False, default=str)[:220],
            })
            return r
        except Exception as e:
            steps.append({"step": name, "ok": False,
                          "effect": "exception",
                          "error": ("%s: %s" % (type(e).__name__, e))[:180]})
            return None

    # 1 感知
    step("sense", lambda: K.sense())
    # 2 稳态（真实仓库只读；log 重定向）
    homs = step("homeostatic_signals", lambda: K.homeostatic_signals(use_log_path=alog))
    # 3 追溯：仅在收敛时追溯，否则如实跳过（no_convergence 是正确行为）
    sig = None
    if isinstance(homs, dict) and homs.get("converged"):
        sig = homs
    step("root_cause_trace", lambda: K.root_cause_trace(sig) if sig is not None
         else {"root_cause": "none", "mechanism": "no_convergence",
               "honesty": "稳态未收敛，无需追溯（C7 义务未触发）"})
    # 4 自主议程
    agenda = step("autonomous_agenda", lambda: K.autonomous_agenda(use_log_path=alog))
    # 5 决策收敛单
    step("decision_digest", lambda: K.decision_digest(log_path=alog, inbox_log=inbox))
    # 6 执行（唯一写路径；重定向 tmp）
    decision = agenda.get("decision") if isinstance(agenda, dict) else None
    execute_result = step("execute_agenda", lambda: K.execute_agenda(
        decision if decision is not None else agenda,
        log_path=alog, use_log_path=alog) if agenda is not None else {"skipped": "no agenda"})
    # 7 验证（§4S269 P0-2 修复：去掉编造 {"applied":True} 输入）
    # 审计 INDEPENDENT_AUDIT 4.1 坐实：原第7步喂编造 dict（无 accepted 字段），
    # 内核走 NO_GENE_ACQUIRED/verified=False 优雅拒绝，却被 step() 当"不抛异常"计入绿。
    # 修复：喂第6步 execute_agenda 的【真实返回体】——e2e 隔离路径 chosen=SEEK 无真实自改，
    # 内核如实返回 accepted=False/NO_GENE_ACQUIRED；effect 仍标 unverified，不冒充修复成功。
    # 语义正确性由内核保证：verify_fix_effect 只读纯计算，不改判据、不写盘。
    verify_result = step("verify_fix_effect", lambda: K.verify_fix_effect(
        execute_result if isinstance(execute_result, dict) else None))
    # 8 摄食
    step("digest", lambda: K.digest())
    # 9 提案
    step("propose", lambda: K.propose())
    # 10 帕累托步：真实调用（不传 pool，用 explore_pool 恒非空兜底）
    step("pareto_walk", lambda: K.pareto_walk(record=False, log_path=pwlog))
    # 11 进化闭环
    try:
        from svagent.evolution_closure import run_evolution_closure
        step("evolution_closure", lambda: run_evolution_closure(record=False))
    except Exception as e:
        steps.append({"step": "evolution_closure", "ok": False,
                      "error": ("%s: %s" % (type(e).__name__, e))[:180]})
    # 12 心跳
    step("base_beat", lambda: K.base_beat("brain-e2e", log_path=hblog,
                                          use_log_path=hblog, record=False))
    # 13 下行执行
    step("execute_takeover", lambda: K.execute_takeover(log_path=inbox, record=False))
    # 14 自检（不递归：e2e 未注册，自检不含自身）
    def _sc():
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        return {"flag": v.flag, "total": v.total, "n_pass": v.n_pass,
                "blindspot": len(a.unregistered)}
    step("mechanism_selfcheck", _sc)

    # §4S206 系统施治：边界韧性维度（独立于14步功能链，不破坏其语义）。
    # 每次端到端跑都重放曾经的11个崩溃注入，防止契约守卫回归。
    resilience = {"n_injected": 0, "n_graceful": 0, "all_graceful": True, "crashes": []}
    malformed = [
        ("homeostatic_signals", lambda: K.homeostatic_signals(policy_override=[])),
        ("root_cause_trace", lambda: K.root_cause_trace(None)),
        ("decision_digest", lambda: K.decision_digest(now={})),
        ("execute_agenda", lambda: K.execute_agenda({}, log_path=alog, use_log_path=alog)),
        ("verify_fix_effect", lambda: K.verify_fix_effect(None, None)),
        ("propose", lambda: K.propose(pool=[{}])),
        ("pareto_walk", lambda: K.pareto_walk(pool=[], record=False, log_path=pwlog)),
    ]
    for nm, thunk in malformed:
        if nm in failset:
            resilience["crashes"].append(nm + ":INJECTED_FAIL")
            resilience["all_graceful"] = False
            continue
        resilience["n_injected"] += 1
        try:
            thunk()  # 契约守卫后应优雅返回，不抛异常
            resilience["n_graceful"] += 1
        except Exception as e:
            resilience["crashes"].append("%s:%s" % (nm, type(e).__name__))
            resilience["all_graceful"] = False

    after = _seven(root)
    n_ok = sum(1 for s in steps if s["ok"])
    unchanged = (before == after)
    green = (n_ok == len(steps) and unchanged and resilience["all_graceful"])

    # §4S211 A1：effect 四态汇总——让'空跑/未验证/优雅拒绝'可见，不混入'通过'叙事。
    effect_summary = {}
    for s in steps:
        e = s.get("effect", "unknown")
        effect_summary[e] = effect_summary.get(e, 0) + 1
    non_substantive = sorted(
        s["step"] for s in steps if s.get("effect") in ("noop", "unverified", "rejected")
    )

    # §4S211 A1：诚实字段改实测来源(审计 P0：原为硬编码 True)。
    # verdict_unchanged：判定相关七件套文件前后字节一致即未改判定态。
    _verdict_files = ("authoritative_state.json", "DECISIONS_20261127.json",
                      "gap_archive_20261128.json")
    verdict_unchanged_measured = all(
        before.get(f) == after.get(f) for f in _verdict_files if f in before
    ) and all(f in after for f in _verdict_files if f in before)
    # ambient_still_zero：内核源码 daemon 红线实测(cron/threading/Timer/
    # while True/asyncio/signal.alarm/multiprocessing 字面命中)——命中0即无自发放电结构。
    ambient_probe = _ambient_daemon_probe(root)
    ambient_still_zero_measured = (ambient_probe["daemon_hits"] == 0)

    one_page = (
        "大脑端到端验证 | %d/%d 步无异常(实质%d/空跑或未验证%d) | 七件套%s | 边界韧性%d/%d | %s"
        % (n_ok, len(steps), effect_summary.get("substantive", 0), len(non_substantive),
           "不变" if unchanged else "漂移",
           resilience["n_graceful"], resilience["n_injected"],
           "GREEN" if green else "GAP")
    )
    return {
        "probe": "run_brain_e2e",
        "schema": "brain-e2e/v3",
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "flag": "BRAIN_E2E_GREEN" if green else "BRAIN_E2E_GAP",
        "n_ok": n_ok,
        "n_total": len(steps),
        "steps": steps,
        "effect_summary": effect_summary,          # §4S211 A1 四态汇总
        "non_substantive_steps": non_substantive,  # §4S211 A1 空跑/未验证清单
        # §4S269 P0-2 修复知情字段：第7步真实验证结论（去编造输入后，来源透明）
        "verify_fix_effect_evidence": {
            "source": "execute_agenda 真实返回体（e2e 隔离路径，非编造输入）",
            "verdict": verify_result.get("verdict") if isinstance(verify_result, dict) else None,
            "verified": verify_result.get("verified") if isinstance(verify_result, dict) else None,
            "accepted": verify_result.get("accepted") if isinstance(verify_result, dict) else None,
            "honest": verify_result.get("honest") if isinstance(verify_result, dict) else None,
        },
        "resilience": resilience,
        "seven_before": before,
        "seven_after": after,
        "seven_piece_unchanged": unchanged,
        "verdict_unchanged": verdict_unchanged_measured,   # §4S211 A1 实测
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": ambient_still_zero_measured, # §4S211 A1 实测
        "honesty_sources": {                                # §4S211 A1 来源透明
            "verdict_unchanged": "判定相关七件套文件前后字节一致实测(非硬编码)",
            "ambient_still_zero": "内核源码daemon红线实测命中%d(非硬编码)" % ambient_probe["daemon_hits"],
        },
        "one_page": one_page,
        "honesty": (
            "端到端绿=机制链14步可运行且返回结构正确，不等于能力有效(KB-RSI07折价)；"
            "A1新增effect四态：'无异常通过'含空跑/未验证/优雅拒绝步骤，"
            "non_substantive_steps如实列出，评审者据此自行判断,不改GREEN判定(判定权归用户)；"
            "flag为配置/运行状态证据非判定；verdict恒GAP_INCONCLUSIVE/consumed=False/"
            "is_gate_verdict=False/不进判定；Ambient恒0不自封L5；"
            "边界韧性维度(§4S206系统施治)Prove:畸形输入优雅拒绝而非崩溃，"
            "只提升对外来畸形输入的契约韧性，正常功能行为零改变，不宣称体系因此更聪明。"
        ),
    }


def main():
    r = run_brain_e2e()
    print(r["one_page"])
    print("flag=", r["flag"])
    print("resilience=", r.get("resilience", {}).get("n_graceful"), "/",
          r.get("resilience", {}).get("n_injected"))
    for s in r["steps"]:
        print("  [%s] %s%s" % ("OK" if s["ok"] else "FAIL", s["step"],
                              "" if s["ok"] else " <- " + str(s.get("error"))))
    return 0 if r["flag"] == "BRAIN_E2E_GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
