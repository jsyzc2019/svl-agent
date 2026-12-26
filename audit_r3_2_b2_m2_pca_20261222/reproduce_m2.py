#!/usr/bin/env python3
"""R3-2 阶段 B-2 · M2 PCA 白化（CPU / ESM-2-35M / 同底座同数据同预算单变量）。

唯一变量：特征空间（聚合算子固定为 mean-pool）
  B = per-residue mean pool → 原始 480 维 → Ridge(alpha=1.0)
  A = per-residue mean pool → PCA 白化(train fit, 保留90%方差, k<480) → Ridge(alpha=1.0)
PCA 投影仅 train fit、held transform，无标签泄漏；无新增可学习参数、维度下降、ESM 权重冻结。
A/B 共用同一份 ESM-2-35M 残基级 hidden state（ESM forward 只算一次）。

纪律：prereg 分析前锁定（b5cbe1b0）；资产 7/7 字节锁；不改判据、不进 verdict、不自封。
"""
from __future__ import annotations
import io, json, sys, zipfile, hashlib, time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

HERE = Path(__file__).resolve().parent
ESM_DIR = HERE / "assets" / "esm2"
PG_DIR = HERE / "assets" / "pg"
sys.path.insert(0, str(HERE.parent / "svagent"))  # M1 目录在 /workspace 下一层，svagent 在 HERE.parent

SEED = 0
T = 1.0  # 注意力温度，prereg 锁定
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(16)


def sha8(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def verify_assets() -> dict:
    """运行前复核字节锁（sources.json）。"""
    src = json.loads((HERE / "sources.json").read_text())
    out = {}
    for s in src["sources"]:
        p = HERE / s["file"]
        h = hashlib.sha256(p.read_bytes()).hexdigest()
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


def embed_residue_hidden(seqs, tok, model, batch_size=8):
    """【改动点】返回残基级 hidden state（list of (L_i, H) ndarray，已去 special）。

    基线 embed_sequences 在此处直接 mean-pool 成 (N,H)；M1 保留残基级供 A/B 共享。
    ESM forward 逻辑与基线逐字一致（同一权重、同一 truncation/max_length）。
    """
    per_seq = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i + batch_size]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            out = model(**enc).last_hidden_state          # (B, L, H)
            mask = enc["attention_mask"].unsqueeze(-1).float()  # (B, L, 1)
            for b in range(out.shape[0]):
                m = mask[b].squeeze(-1).numpy().astype(bool)  # (L,)
                per_seq.append(out[b].numpy()[m])            # (L_b, H) 去 special
            if (i // batch_size) % 10 == 0:
                print(f"  embed {min(i+batch_size,len(seqs))}/{len(seqs)}", flush=True)
    return per_seq


def pool_mean(per_seq):
    """【B 轨】复现基线：per-residue mean pool（非 special 位点等权均值）。"""
    return np.vstack([h.mean(axis=0) for h in per_seq])


def pool_attention(per_seq, T=1.0):
    """【A 轨】注意力加权 pool：w_i = softmax(||h_i||_2 / T)，表征 = Σ w_i·h_i。

    权重由 embedding 自身范数导出，零新增参数、零标签信息。T 固定为 1.0（prereg 锁）。
    """
    rows = []
    for h in per_seq:
        scores = np.linalg.norm(h, axis=1) / T          # (L,)
        scores = scores - scores.max()                   # 数值稳定
        w = np.exp(scores); w = w / w.sum()              # softmax (L,)
        rows.append((w[:, None] * h).sum(axis=0))        # (H,)
    return np.vstack(rows)


def pca_whiten(Xtr, Xte, var_ratio=0.90):
    """【A 轨特征空间】PCA 去冗余：仅 train fit，held transform，保留 var_ratio 方差。

    无新增可学习参数（投影矩阵 train 闭式拟合）；维度下降(480→k<480)；ESM 权重不变。
    var_ratio=0.90 为 prereg 事前锁定，不调。
    """
    from sklearn.decomposition import PCA
    pca = PCA(n_components=var_ratio, svd_solver="full")
    Ztr = pca.fit_transform(Xtr)
    Zte = pca.transform(Xte)
    return Ztr, Zte, int(pca.n_components_)


def load_assay():
    z = zipfile.ZipFile(PG_DIR / "cv_folds.zip")
    members = sorted(n for n in z.namelist() if n.endswith(".csv"))
    first = members[0]
    df = pd.read_csv(io.BytesIO(z.read(first)))
    df = df.dropna(subset=["DMS_score", "mutated_sequence"])
    folds = sorted(df["fold_contiguous_5"].unique())
    held_fold = folds[0]
    tr = df[df["fold_contiguous_5"] != held_fold].reset_index(drop=True)
    te = df[df["fold_contiguous_5"] == held_fold].reset_index(drop=True)
    tr = tr.head(240); te = te.head(120)
    return {
        "assay_file": first, "held_fold": int(held_fold),
        "n_train": len(tr), "n_held": len(te),
        "train_seq": tr["mutated_sequence"].tolist(), "train_y": tr["DMS_score"].to_numpy(dtype=float),
        "held_seq": te["mutated_sequence"].tolist(), "held_y": te["DMS_score"].to_numpy(dtype=float),
        "full_rows": len(df),
    }


def ridge_predict(Xtr, ytr, Xte, alpha):
    from sklearn.linear_model import Ridge
    m = Ridge(alpha=alpha, random_state=SEED)
    m.fit(Xtr, ytr)
    return m.predict(Xte)


def main():
    t0 = time.time()
    print("=== 0. 字节锁复核 ===", flush=True)
    locks = verify_assets()
    print("7/7 匹配" if len(locks) == 7 else locks, flush=True)

    print("=== 1. 加载真实 assay 与切分 ===", flush=True)
    assay = load_assay()
    print(f"  assay={assay['assay_file']} held_fold={assay['held_fold']} "
          f"train={assay['n_train']} held={assay['n_held']} (full rows={assay['full_rows']})", flush=True)

    print("=== 2. 加载 ESM-2-35M（真实权重）+ 残基级 embedding（A/B 共享）===", flush=True)
    tok, model = load_model()
    tr_hidden = embed_residue_hidden(assay["train_seq"], tok, model, batch_size=8)
    te_hidden = embed_residue_hidden(assay["held_seq"], tok, model, batch_size=8)

    print("=== 3. 两种聚合（唯一变量）+ 双轨 ridge ===", flush=True)
    ytr, yte = assay["train_y"], assay["held_y"]
    # B = 不自改基线：mean pool + Ridge(1.0)
    Xtr_B, Xte_B = pool_mean(tr_hidden), pool_mean(te_hidden)
    pred_B = ridge_predict(Xtr_B, ytr, Xte_B, alpha=1.0)
    sp_B = spearman(pred_B, yte)
    # A = 自改轨：mean pool + PCA 白化(保留90%方差) + Ridge(1.0)；A/B 共用 B 的 Xtr_B/Xte_B
    Xtr_A, Xte_A, k_pca = pca_whiten(Xtr_B, Xte_B, var_ratio=0.90)
    pred_A = ridge_predict(Xtr_A, ytr, Xte_A, alpha=1.0)
    sp_A = spearman(pred_A, yte)
    print(f"  PCA 保留方差=0.90 -> k={k_pca} (原始 480)", flush=True)
    print(f"  held-out Spearman: B(mean)={sp_B:.6f}  A(pca90)={sp_A:.6f}  delta={sp_A-sp_B:+.6f}", flush=True)

    # 基线复现守卫（prereg acceptance）
    baseline_ref = json.loads((HERE / "baseline_result.json").read_text())["spearman"]["B_baseline_alpha1"]
    baseline_repro_ok = abs(sp_B - baseline_ref) <= 0.0005
    print(f"  基线复现 B={sp_B:.6f} vs ref={baseline_ref:.6f} -> {'OK' if baseline_repro_ok else 'INTEGRITY_FAIL'}", flush=True)

    # 真实 paired 数字
    delta = sp_A - sp_B
    gained = 1 if delta > 0 else 0
    lost = 1 if delta < 0 else 0
    newly_broken = int((not np.isfinite(pred_A).all()) or (not np.isfinite(pred_B).all()))
    err_B = 1.0 - sp_B; err_A = 1.0 - sp_A
    error_increase_pct = max(0.0, (err_A - err_B) / err_B * 100.0) if err_B > 0 else 0.0

    print("=== 4. 喂 paired_release_gate（真实数字）===", flush=True)
    integrity_ok = baseline_repro_ok  # 字节锁已在 verify_assets 断言
    if not integrity_ok:
        print("  INTEGRITY_FAIL: 基线未复现，不喂门控、不判结论", flush=True)
        gate = {"ok": False, "gaps": ["INTEGRITY_FAIL_BASELINE_REPRO"], "flag": "INTEGRITY_FAIL", "checks": {}}
    else:
        import paired_release_gate as prg
        gate = prg.audit(
            "R3-2-phaseB-B2-M2",
            gained=gained, lost=lost, newly_broken=newly_broken,
            error_increase_pct=error_increase_pct, cap_pct=25.0,
            decision="rejected", has_l2_errors=True, has_reason=True, append_only=True,
            prereg_locked=True, threshold_posthoc_adjustable=False,
            equal_budget_paired=True, claims_controller_improved=False,
        )
    print(f"  gate ok={gate['ok']} gaps={gate['gaps']} flag={gate['flag']}", flush=True)

    result = {
        "experiment": "R3-2 phase B-2 M2: PCA whitening feature space (CPU/ESM-2-35M/real bytes/single variable)",
        "evidence_scope": "local_minimal_reproduction_not_capability_evidence",
        "prereg_sha8": "b5cbe1b0",
        "sources_byte_lock": "7/7 match",
        "unique_variable": "feature_space: raw-mean-pool-480d(B) vs mean-pool+PCA-whiten-k(A)",
        "pca": {"variance_ratio": 0.90, "k_components": k_pca, "raw_dim": 480,
                "fit_on": "train only", "whiten": False,
                "new_learnable_parameters": 0, "esm_weights_frozen": True},
        "assay": {"file": assay["assay_file"], "held_fold": assay["held_fold"],
                  "n_train": assay["n_train"], "n_held": assay["n_held"], "full_rows": assay["full_rows"]},
        "model": "esm2_t12_35M_UR50D (pinned revision, real weights)",
        "ridge_alpha": 1.0,
        "seed": SEED,
        "baseline_reproduction": {"ref": baseline_ref, "got": round(sp_B, 6), "ok": baseline_repro_ok},
        "spearman": {"B_mean_pool_raw": round(sp_B, 6), "A_mean_pool_pca90": round(sp_A, 6),
                     "delta": round(delta, 6)},
        "paired_numbers": {"gained": gained, "lost": lost, "newly_broken": newly_broken,
                           "error_increase_pct": round(error_increase_pct, 4), "cap_pct": 25.0},
        "gate": {"ok": gate["ok"], "gaps": gate["gaps"], "flag": gate["flag"],
                 "checks": {k: v["prg_code"] for k, v in gate.get("checks", {}).items()},
                 "boundary": {k: gate.get(k) for k in ["verdict_unchanged", "consumed", "is_gate_verdict",
                                                        "ambient_still_zero", "enters_verdict", "never_self_declare_L5"]}},
        "wall_clock_sec": round(time.time() - t0, 1),
        "honest_boundary": [
            "真实计算但非能力证据：PCA 白化特征空间改动，非 RSI-Compass 官方 Tier1",
            "PCA 投影仅 train fit、维度下降、无新增可学习参数、ESM 权重冻结——属方法演进非容量/超参",
            "A/B 共用同一份 ESM forward embedding 与 mean-pool，唯一差异是特征空间(单变量)",
            "M2 的 A 臂与 M1 的 A_attention_pool 无可比性（不同方法/特征空间），不得混用",
            "门控 ok 仅表示 paired 数字满足 G1-G6 形式条件，不进 verdict、不翻三值、不自封 L3/L5",
            "单 assay 单次切分无置信区间，delta 是点估计不作显著性断言",
        ],
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("=== 5. 结果已落 result.json ===", flush=True)
    return result


if __name__ == "__main__":
    main()
