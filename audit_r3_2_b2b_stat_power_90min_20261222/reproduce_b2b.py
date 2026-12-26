#!/usr/bin/env python3
"""R3-2 阶段 B-2 · 统计效力补强（多 assay × 多 held-fold，M1 聚合方法对照）。

唯一变量：聚合算子（与 B-1 M1 逐字一致）
  B = per-residue mean pool（基线）
  A = attention-weighted pool：w_i = softmax(||h_i||_2 / T)，表征 = Σ w_i·h_i，T=1.0
A/B 共用同一份 ESM-2-35M 残基级 hidden state（forward 按序列文本去重缓存，跨 fold 复用）。

seed 语义：seed ∈ {0,1,2,3,4} ↔ held_fold ∈ {0,1,2,3,4}（fold_contiguous_5 五折轮换），
每折给出真实不同的 held-out 样本集（非 np.random.seed 假重复）。

纪律：prereg 分析前锁定（39c1a5e0，另立于 B-2b）；资产 7/7 字节锁；不改判据、不进 verdict、不自封。
墙钟 cap 5400s（90min，用户裁定扩容）；超时停跑留痕，已跑配对如实记录。
相对 B-2 唯一执行变化：cap 3300s→5400s；实验变量（聚合算子/模型/数据/fold/alpha/T）逐字一致。从零重跑完整 25 配对，不拼接 B-2 旧数据。
"""
from __future__ import annotations
import io, json, sys, zipfile, hashlib, time, math
from pathlib import Path

import numpy as np
import pandas as pd
import torch

torch.set_num_threads(16)  # 纯工程执行参数，与 B-1 一致（B-1 REPORT: CPU 32 核 / 16 线程）

HERE = Path(__file__).resolve().parent
ESM_DIR = HERE / "assets" / "esm2"
PG_DIR = HERE / "assets" / "pg"
sys.path.insert(0, str(HERE.parent / "svagent"))

# prereg 冻结常量（逐字对齐 B-1）
ALPHA = 1.0          # ridge alpha
T = 1.0              # attention 温度
MAX_LEN = 1024
N_TRAIN = 240
N_HELD = 120
WALL_CAP_SEC = 5400  # 90min（用户裁定扩容；唯一执行变化，实验变量不变）
T_CRIT_DF4 = 2.776   # 95% CI, n=5
T_CRIT_DF24 = 2.064  # 95% CI, n=25
ASSAYS = [
    "cv_folds_singles_substitutions/A0A140D2T1_ZIKV_Sourisseau_2019.csv",
    "cv_folds_singles_substitutions/A0A192B1T2_9HIV1_Haddox_2018.csv",
    "cv_folds_singles_substitutions/A0A1I9GEU1_NEIME_Kennouche_2019.csv",
    "cv_folds_singles_substitutions/A0A247D711_LISMN_Stadelmann_2021.csv",
    "cv_folds_singles_substitutions/A0A2Z5U3Z0_9INFA_Doud_2016.csv",
]
FOLDS = [0, 1, 2, 3, 4]


def verify_assets() -> dict:
    src = json.loads((HERE / "sources.json").read_text())
    out = {}
    for s in src["sources"]:
        h = hashlib.sha256((HERE / s["file"]).read_bytes()).hexdigest()
        out[s["file"]] = {"match": h == s["sha256"], "sha8": h[:8]}
    assert all(v["match"] for v in out.values()), f"字节锁失配: {out}"
    return out


def spearman(a, b) -> float:
    ra = pd.Series(a).rank().to_numpy()
    rb = pd.Series(b).rank().to_numpy()
    ra = ra - ra.mean(); rb = rb - rb.mean()
    denom = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / denom) if denom > 0 else 0.0


def load_model():
    from transformers import EsmModel, EsmTokenizer
    tok = EsmTokenizer.from_pretrained(str(ESM_DIR))
    model = EsmModel.from_pretrained(str(ESM_DIR))
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return tok, model


def embed_cache(seqs, tok, model, cache, batch_size=8):
    """按序列文本去重缓存残基级 hidden（去 special），跨 fold / A/B 复用同一份 forward。"""
    todo = [s for s in seqs if s not in cache]
    with torch.no_grad():
        for i in range(0, len(todo), batch_size):
            batch = todo[i:i + batch_size]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=MAX_LEN)
            out = model(**enc).last_hidden_state                       # (B, L, H)
            mask = enc["attention_mask"].unsqueeze(-1).float()         # (B, L, 1)
            for b in range(out.shape[0]):
                m = mask[b].squeeze(-1).numpy().astype(bool)
                cache[batch[b]] = out[b].numpy()[m]                    # (L_b, H)
    return [cache[s] for s in seqs]


def pool_mean(per_seq):
    return np.vstack([h.mean(axis=0) for h in per_seq])


def pool_attention(per_seq, T=T):
    rows = []
    for h in per_seq:
        scores = np.linalg.norm(h, axis=1) / T
        scores = scores - scores.max()
        w = np.exp(scores); w = w / w.sum()
        rows.append((w[:, None] * h).sum(axis=0))
    return np.vstack(rows)


def ridge_predict(Xtr, ytr, Xte):
    from sklearn.linear_model import Ridge
    m = Ridge(alpha=ALPHA, random_state=0)
    m.fit(Xtr, ytr)
    return m.predict(Xte)


def load_assay_fold(z, assay_file, held_fold):
    df = pd.read_csv(io.BytesIO(z.read(assay_file)))
    df = df.dropna(subset=["DMS_score", "mutated_sequence"])
    tr = df[df["fold_contiguous_5"] != held_fold].reset_index(drop=True).head(N_TRAIN)
    te = df[df["fold_contiguous_5"] == held_fold].reset_index(drop=True).head(N_HELD)
    return {
        "train_seq": tr["mutated_sequence"].tolist(), "train_y": tr["DMS_score"].to_numpy(dtype=float),
        "held_seq": te["mutated_sequence"].tolist(), "held_y": te["DMS_score"].to_numpy(dtype=float),
        "n_train": len(tr), "n_held": len(te),
    }


def mean_ci(vals, tcrit):
    arr = np.asarray(vals, dtype=float)
    n = len(arr)
    m = float(arr.mean())
    sd = float(arr.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 0 else 0.0
    half = tcrit * se
    return {"n": n, "mean": round(m, 6), "sd": round(sd, 6),
            "ci95_lo": round(m - half, 6), "ci95_hi": round(m + half, 6)}


def main():
    t0 = time.time()
    print("=== 0. 字节锁复核 ===", flush=True)
    locks = verify_assets()
    print("7/7 匹配" if len(locks) == 7 else locks, flush=True)

    print("=== 1. 加载 ESM-2-35M（一次）===", flush=True)
    tok, model = load_model()
    cache = {}  # 全进程序列级 embedding 缓存

    z = zipfile.ZipFile(PG_DIR / "cv_folds.zip")
    pairs = []
    timed_out = False
    for ai, assay_file in enumerate(ASSAYS):
        if timed_out:
            break
        # 预收集该 assay 全部 fold 的 train+held 序列，一次 embed 去重并集
        all_seq = []
        for f in FOLDS:
            a = load_assay_fold(z, assay_file, f)
            all_seq += a["train_seq"] + a["held_seq"]
        embed_cache(all_seq, tok, model, cache)
        print(f"  [{ai+1}/{len(ASSAYS)}] {assay_file.split('/')[-1]} 去重序列缓存={len(cache)}", flush=True)

        for f in FOLDS:
            if time.time() - t0 > WALL_CAP_SEC:
                timed_out = True
                print(f"  TIMEOUT: 墙钟超过 {WALL_CAP_SEC}s，停跑留痕", flush=True)
                break
            a = load_assay_fold(z, assay_file, f)
            tr_hidden = embed_cache(a["train_seq"], tok, model, cache)
            te_hidden = embed_cache(a["held_seq"], tok, model, cache)
            ytr, yte = a["train_y"], a["held_y"]

            # B = mean pool + Ridge(1.0)；A = attention pool + Ridge(1.0)，共享 hidden
            pred_B = ridge_predict(pool_mean(tr_hidden), ytr, pool_mean(te_hidden))
            pred_A = ridge_predict(pool_attention(tr_hidden), ytr, pool_attention(te_hidden))
            sp_B = spearman(pred_B, yte)
            sp_A = spearman(pred_A, yte)
            delta = sp_A - sp_B
            finite = bool(np.isfinite(pred_A).all() and np.isfinite(pred_B).all()
                          and np.isfinite(sp_A) and np.isfinite(sp_B))
            pairs.append({
                "assay": assay_file.split("/")[-1], "held_fold": f,
                "n_train": a["n_train"], "n_held": a["n_held"],
                "sp_B": round(sp_B, 6), "sp_A": round(sp_A, 6), "delta": round(delta, 6),
                "finite": finite,
            })
            print(f"    fold={f} B={sp_B:.6f} A={sp_A:.6f} delta={delta:+.6f} "
                  f"[{time.time()-t0:.0f}s]", flush=True)

    # ---- 基线锚点守卫：ZIKV held_fold=0 的 B(mean) 须复现 0.191131（±0.0005）----
    anchor = next((p for p in pairs if p["assay"].startswith("A0A140D2T1_ZIKV") and p["held_fold"] == 0), None)
    baseline_ref = 0.191131
    baseline_repro_ok = bool(anchor and abs(anchor["sp_B"] - baseline_ref) <= 0.0005)
    print(f"=== 2. 基线锚点守卫 B={anchor['sp_B'] if anchor else None} vs ref={baseline_ref} "
          f"-> {'OK' if baseline_repro_ok else 'INTEGRITY_FAIL'}", flush=True)

    # ---- 聚合统计 ----
    deltas = [p["delta"] for p in pairs]
    per_assay_ci = {}
    for nm in ASSAYS:
        short = nm.split("/")[-1]
        ds = [p["delta"] for p in pairs if p["assay"] == short]
        if ds:
            per_assay_ci[short] = mean_ci(ds, T_CRIT_DF4)
    across_ci = mean_ci(deltas, T_CRIT_DF24) if len(deltas) > 1 else mean_ci(deltas, T_CRIT_DF4)
    n_pos = sum(1 for d in deltas if d > 0)
    n_neg = sum(1 for d in deltas if d < 0)
    sign_consistency = round(n_pos / len(deltas), 6) if deltas else 0.0

    err_B = [1.0 - p["sp_B"] for p in pairs]
    err_A = [1.0 - p["sp_A"] for p in pairs]
    mean_err_B = float(np.mean(err_B)) if err_B else 0.0
    mean_err_A = float(np.mean(err_A)) if err_A else 0.0
    error_increase_pct = max(0.0, (mean_err_A - mean_err_B) / mean_err_B * 100.0) if mean_err_B > 0 else 0.0

    # ---- 裁决树（prereg 事前锁定，机械导出）----
    integrity_ok = baseline_repro_ok and all(p["finite"] for p in pairs) and (not timed_out)
    if not integrity_ok:
        branch = "case_C_integrity_fail_or_timeout"
        gate = {"ok": False, "gaps": ["INTEGRITY_OR_TIMEOUT"], "flag": "INTEGRITY_FAIL", "checks": {},
                "boundary": {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                             "ambient_still_zero": True, "enters_verdict": False,
                             "never_self_declare_L5": True}}
    else:
        import paired_release_gate as prg
        gate = prg.audit(
            "R3-2-phaseB-B2-stat-power",
            gained=n_pos, lost=n_neg,
            newly_broken=sum(1 for p in pairs if not p["finite"]),
            error_increase_pct=error_increase_pct, cap_pct=25.0,
            decision="rejected", has_l2_errors=True, has_reason=True, append_only=True,
            prereg_locked=True, threshold_posthoc_adjustable=False,
            equal_budget_paired=True, claims_controller_improved=False,
        )
        gate["boundary"] = {k: gate.get(k) for k in ["verdict_unchanged", "consumed", "is_gate_verdict",
                                                     "ambient_still_zero", "enters_verdict", "never_self_declare_L5"]}
        if across_ci["mean"] > 0 and across_ci["ci95_lo"] > 0 and gate["ok"]:
            branch = "case_A_consistent_positive"
        else:
            branch = "case_B_robust_null"

    print(f"=== 3. 门控 ok={gate['ok']} gaps={gate['gaps']} flag={gate['flag']} branch={branch}", flush=True)

    result = {
        "experiment": "R3-2 phase B-2 stat power: multi-assay × multi-held-fold M1 aggregation paired (CPU/ESM-2-35M/real bytes)",
        "evidence_scope": "local_minimal_reproduction_not_capability_evidence",
        "prereg_sha8": "39c1a5e0",
        "based_on": "B-2 (prereg 04318c1d) 续跑补强：cap 3300s→5400s，从零重跑完整 25 配对，不拼接 B-2 旧数据",
        "wall_cap_sec": WALL_CAP_SEC,
        "sources_byte_lock": "7/7 match",
        "reinforcement_target": "B-1 M1 method contrast (mean-pool B vs attention-weighted pool A)",
        "unique_variable": "aggregation_method: mean-pool(B) vs attention-weighted-pool(A)",
        "seed_semantics": "seed∈{0..4} ↔ held_fold∈{0..4} (fold_contiguous_5); real distinct held-out sets, NOT np.random.seed",
        "attention": {"weight_source": "embedding L2 norm", "temperature_T": T,
                      "new_learnable_parameters": 0, "external_label_info": False},
        "model": "esm2_t12_35M_UR50D (pinned revision, real weights)",
        "ridge_alpha": ALPHA,
        "assay_panel": [a.split("/")[-1] for a in ASSAYS],
        "folds": FOLDS,
        "n_pairs": len(pairs),
        "pairs": pairs,
        "baseline_anchor": {"ref": baseline_ref,
                            "got": anchor["sp_B"] if anchor else None,
                            "ok": baseline_repro_ok},
        "ci": {"per_assay": per_assay_ci, "across_assay": across_ci,
               "sign_consistency_pos_frac": sign_consistency,
               "descriptive_only": True, "no_p_value": True,
               "independence_caveat": "同 assay 内 5 折共享训练分布，观测非 IID；CI 描述性、不作显著性断言"},
        "paired_summary": {"gained": n_pos, "lost": n_neg,
                           "error_increase_pct": round(error_increase_pct, 4), "cap_pct": 25.0},
        "gate": {"ok": gate["ok"], "gaps": gate["gaps"], "flag": gate["flag"],
                 "checks": {k: v["prg_code"] for k, v in gate.get("checks", {}).items()},
                 "boundary": gate["boundary"]},
        "decision_branch": branch,
        "timed_out": timed_out,
        "wall_clock_sec": round(time.time() - t0, 1),
        "honest_boundary": [
            "真实计算但非能力证据：oracle baseline 聚合方法对照，非 RSI-Compass 官方 Tier1",
            "多 seed=held-fold 轮换真实独立 held-out 观测，但同 assay 内非 IID，CI 描述性、不作 p 值/显著性断言",
            "A/B 共用同一份 ESM forward（序列级去重缓存），唯一差异是聚合算子（单变量）",
            "门控 ok 仅表示配对数字满足 G1-G6 形式条件，不进 verdict、不翻三值、不自封 L3/L5",
            "三值 GAP_INCONCLUSIVE/false/false 守恒，冻结五件套零漂移，终裁权在用户",
        ],
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("=== 4. 结果已落 result.json ===", flush=True)
    return result


if __name__ == "__main__":
    main()
