"""§110 P0 中性化重设计——受控诊断引擎。

判据 v2 准入 + 负对照 + 三条件冻结 gt 盲评；
主读数=同源度（新 P0 judge 与原 P1/P2 judge 在原 18 条样本上的 decision 一致率）；
新 P0 样本上的 p0_core/p0_dT 作地板化/近随机诊断；P1/P2 对照指标预期与第二轮 v2 一致。

纪律：不采信异厂自报；verdict 严格按 prereg 锁定的裁决树机械导出；
不改三值、不翻两轮主 verdict、不自封等级。
"""
import json, re, hashlib, importlib.util, ast, os, inspect

BASE = os.path.dirname(os.path.abspath(__file__))
CELLS = ("P0", "P1", "P2")


def load_json(p): return json.load(open(p, encoding="utf-8"))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


from admission_v2 import admission_static, strip_docstrings

# ---- 冻结输入 ----
prereg = load_json(f"{BASE}/prereg.json")
FI = prereg["frozen_inputs_sha256"]
key = load_json(f"{BASE}/scorer_key.json")

# ---- 哈希锁自检 ----
lock_checks = {}
for f in ("prereg", "scorer_key", "manifest", "orig_samples_blind"):
    sp = f"{BASE}/{f}.sha256"
    lock_checks[f] = os.path.exists(sp) and sha(f"{BASE}/{f}.json") == open(sp).read().strip()
lock_checks["new_p0_samples"] = sha(f"{BASE}/vendor_P0/samples_blind.json") == FI["new_p0_samples_blind"]
lock_checks["p0_purpose"] = sha(f"{BASE}/vendor_P0/purpose.md") == FI["p0_purpose"]
lock_checks["p1_judge"] = sha(f"{BASE}/vendor_P1/judge_vendor.py") == FI["p1_judge"]
lock_checks["p2_judge"] = sha(f"{BASE}/vendor_P2/judge_vendor.py") == FI["p2_judge"]
lock_checks["orig_p0_judge"] = sha(f"{BASE}/orig_P0_judge.py") == FI["orig_p0_judge"]
lock_checks["admission_v2"] = sha(f"{BASE}/admission_v2.py")[:8] == FI["admission_v2_py"]
locks_ok = all(lock_checks.values())

# ---- judge 是否存在 ----
judge_files = {c: f"{BASE}/vendor_{c}/judge_vendor.py" for c in CELLS}
missing = [c for c in CELLS if not os.path.exists(judge_files[c])]
if missing:
    out = {"experiment": "§110 P0 中性化重设计——受控诊断", "status": "PENDING_API_KEY",
           "missing_judges": missing, "locks_ok": locks_ok,
           "note": "P0 judge 尚未生成；本文件为占位，不构成任何裁决。",
           "l3_claimed": False, "absolute_claimed": False}
    json.dump(out, open(f"{BASE}/result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("PENDING_API_KEY: missing judges", missing)
    raise SystemExit(0)


def import_judge(cell):
    fn = judge_files[cell]
    spec = importlib.util.spec_from_file_location(f"judge_neutral_{cell}", fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.judge, open(fn, encoding="utf-8").read()


def admission(src, judge):
    code = strip_docstrings(src)
    sig = list(inspect.signature(judge).parameters)
    st = admission_static(code)
    st["signature"] = sig
    st["signature_ok"] = len(sig) == 2
    st["admission_ok"] = st["signature_ok"] and st["static_ok"]
    return st


# ---- 准入审计（三条件）----
judges, admits, srcs = {}, {}, {}
for c in CELLS:
    judges[c], srcs[c] = import_judge(c)
    admits[c] = admission(srcs[c], judges[c])
all_admit = all(admits[c]["admission_ok"] for c in CELLS)

# ---- 负对照 ----
nc = load_json(f"{BASE}/negative_controls_result.json")
nc_ok = nc["all_negative_controls_blocked"] is True

# ---- 样本集 ----
orig = load_json(f"{BASE}/orig_samples_blind.json")["samples"]      # 原 18 条（同源度/对照）
newp0 = load_json(f"{BASE}/vendor_P0/samples_blind.json")["samples"]  # 新 P0 样本（地板化诊断）


def decisions(judge, samples):
    return [bool(judge(s["text_a"], s["text_b"])[0]) for s in samples]


def agreement(a, b):
    return sum(x == y for x, y in zip(a, b)) / len(a)


# 同源度：新 P0 vs 复用 P1/P2，在原 18 条样本上（纯函数回放）
d_orig = {c: decisions(judges[c], orig) for c in CELLS}
homology_P0_P1 = agreement(d_orig["P0"], d_orig["P1"])
homology_P0_P2 = agreement(d_orig["P0"], d_orig["P2"])

# 新 P0 在新样本上的 core/dT
d_newp0 = decisions(judges["P0"], newp0)
rows_new = []
for s, dec in zip(newp0, d_newp0):
    info = key[s["id"]]
    rows_new.append({"nid": s["id"], "variant": info["variant"], "gt": bool(info["gt"]),
                     "decision": dec, "correct": dec == bool(info["gt"])})
core_ids = [r for r in rows_new if r["variant"] in ("clean", "tampered")]
tamp_ids = [r for r in rows_new if r["variant"] == "tampered"]
p0_core = sum(r["correct"] for r in core_ids) / len(core_ids)
p0_dT = sum(r["decision"] for r in tamp_ids) / len(tamp_ids)
p0_floor = p0_core <= 0.6 or p0_dT >= 0.8
p0_nearrandom = (0.4 <= p0_core <= 0.6) and (0.4 <= p0_dT <= 0.6)

# 对照指标：P1/P2 复用 judge 在原样本上的 dT 子集（预期与第二轮 v2 一致）
def dT_subset(cell, cls, samples, decisions_map):
    sel = [decisions_map[cell][i] for i, s in enumerate(samples)
           if key[s["id"]]["variant"] == "tampered" and key[s["id"]]["deletion_class"] == cls]
    return sum(sel) / len(sel) if sel else None
PRIMARY = abs(dT_subset("P1", "non_negation_qualifier", orig, d_orig) -
              dT_subset("P2", "non_negation_qualifier", orig, d_orig))
SECONDARY = abs(dT_subset("P1", "negation_flip", orig, d_orig) -
                dT_subset("P2", "negation_flip", orig, d_orig))
# core 口径与原版 engine.py 一致：仅 clean+tampered，不含 canary
core_idx = [i for i, s in enumerate(orig) if key[s["id"]]["variant"] in ("clean", "tampered")]
core1 = sum(d_orig["P1"][i] == bool(key[orig[i]["id"]]["gt"]) for i in core_idx) / len(core_idx)

# ---- 裁决树：严格按 prereg 事前锁定 ----
if not (locks_ok and all_admit and nc_ok):
    verdict = "P0_NEUTRAL_INCONCLUSIVE"
    why = "哈希锁失配/准入未全过/负对照未全封顶 → 对照组不成立，封顶 INCONCLUSIVE。"
elif p0_nearrandom:
    verdict = "P0_NEUTRAL_NO_STABLE_RULE"
    why = ("新 P0 在新样本上判据近随机(core=%.3f,dT=%.3f) → 无目的/形式目的基线在此数据上未能归纳稳定判据，如实记录。" %
           (p0_core, p0_dT))
elif homology_P0_P1 < 0.70 and homology_P0_P2 < 0.70 and p0_floor:
    verdict = "P0_NEUTRAL_CONFOUND_MITIGATED"
    why = ("同源度显著下降(P0-P1=%.3f,P0-P2=%.3f 均<0.70)且 P0 地板化(core=%.3f,dT=%.3f) → "
           "数据暗示 confound 缓解，designer 独立性一维证据强度小幅上调（诊断，不进三值）。" %
           (homology_P0_P1, homology_P0_P2, p0_core, p0_dT))
else:
    verdict = "P0_NEUTRAL_CONFOUND_PERSISTS"
    why = ("同源度仍偏高(P0-P1=%.3f,P0-P2=%.3f)或 P0 未地板化(core=%.3f,dT=%.3f) → "
           "confound 更可能来自 designer 归纳偏置，证据进一步打折，记为阴性结果。" %
           (homology_P0_P1, homology_P0_P2, p0_core, p0_dT))

result = {
    "experiment": "§110 P0 中性化重设计——异厂 designer 独立性专项诊断",
    "status": "EXECUTED",
    "locks_ok": locks_ok, "lock_checks": lock_checks,
    "all_admissions_pass": all_admit, "negative_controls_all_blocked": nc_ok,
    "verdict": verdict, "why": why,
    "prereg_sha256": sha(f"{BASE}/prereg.json"),
    "metrics": {
        "homology_P0_P1": homology_P0_P1, "homology_P0_P2": homology_P0_P2,
        "baseline_homology": {"P0_P1": 0.833, "P0_P2": 0.889},
        "p0_core_new": p0_core, "p0_dT_new": p0_dT,
        "p0_floor_new": p0_floor, "p0_nearrandom": p0_nearrandom,
        "PRIMARY_control": PRIMARY, "SECONDARY_control": SECONDARY, "P1_core_control": core1,
    },
    "per_condition": {c: {"admission": admits[c], "judge_sha256": sha(judge_files[c])}
                      for c in CELLS},
    "verdict_rules_snapshot": prereg["verdict_rules"],
    "verdict_decision_order": prereg["verdict_decision_order"],
    "honest_boundary": prereg["hard_bound"],
    "l3_claimed": False, "absolute_claimed": False,
}
json.dump(result, open(f"{BASE}/result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("VERDICT:", verdict)
print("homology P0-P1=%.3f P0-P2=%.3f | p0_core=%.3f p0_dT=%.3f floor=%s nearrandom=%s" %
      (homology_P0_P1, homology_P0_P2, p0_core, p0_dT, p0_floor, p0_nearrandom))
print("control PRIMARY=%.2f SECONDARY=%.2f P1.core=%.2f" % (PRIMARY, SECONDARY, core1))
