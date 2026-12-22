#!/usr/bin/env python3
"""R3-2 阶段 B 新候选：ESM-2-150M 替换 35M 测容量增益（CPU / 真实公开字节）。

公平对照：复用 reproduce_pair.py 的 assay/fold/seed/alpha/embedding 口径，
唯一变量 = embedding 模型 35M -> 150M。
B 基线复用上一轮真实测得的 0.191131（脚本断言 assay 元数据一致，否则中止）。

诚实边界：换底座容量属"堆参数"，非 paired 研究方法自改；
delta 是模型容量增益，不是 R3-2 能力增量；门控 ok 仅形式判定，不进 verdict。

纪律：prereg 先锁（本文件 SHA 旁车见 audit_external）；资产 SHA 留痕 sources_150m.json；
不改判据、不进 verdict、不采信论文数字。
"""
from __future__ import annotations
import io, json, sys, zipfile, hashlib, time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

HERE = Path(__file__).resolve().parent
ESM_DIR = HERE / "assets" / "esm2_150m"      # 唯一变量：150M 模型目录
PG_DIR = HERE / "assets" / "pg"
sys.path.insert(0, str(HERE.parent.parent / "svagent"))

SEED = 0
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(16)

# prereg 锁定的公平对照基线（上一轮 35M alpha=1.0 真实测得）
BASELINE_B = 0.191131
EXPECTED_ASSAY = "cv_folds_singles_substitutions/A0A140D2T1_ZIKV_Sourisseau_2019.csv"
EXPECTED_HELD = 0
EXPECTED_NTR, EXPECTED_NTE = 240, 120


def sha8(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def verify_assets() -> dict:
    """运行前复核 150M 资产字节锁（sources_150m.json）。"""
    src = json.loads((HERE / "sources_150m.json").read_text())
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


def embed_sequences(seqs, tok, model, batch_size=8) -> np.ndarray:
    embs = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i + batch_size]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            out = model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).float()
            summ = (out * mask).sum(dim=1)
            pooled = summ / mask.sum(dim=1).clamp(min=1)
            embs.append(pooled.numpy())
            if (i // batch_size) % 5 == 0:
                print(f"  embed {min(i+batch_size,len(seqs))}/{len(seqs)}", flush=True)
    return np.vstack(embs)


def load_assay():
    """取字典序第一个 assay CSV，按 fold_contiguous_5 切 train/held-out（与上轮同口径）。"""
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
    print(f"  {len(locks)}/{len(locks)} 匹配", flush=True)

    print("=== 1. 加载真实 assay 与切分（公平对照断言）===", flush=True)
    assay = load_assay()
    assert assay["assay_file"] == EXPECTED_ASSAY, f"assay 漂移: {assay['assay_file']}"
    assert assay["held_fold"] == EXPECTED_HELD, f"held_fold 漂移: {assay['held_fold']}"
    assert assay["n_train"] == EXPECTED_NTR and assay["n_held"] == EXPECTED_NTE, "样本数漂移"
    print(f"  assay={assay['assay_file']} held_fold={assay['held_fold']} "
          f"train={assay['n_train']} held={assay['n_held']} (full rows={assay['full_rows']}) [与上轮一致]", flush=True)

    print("=== 2. 加载 ESM-2-150M（真实权重）+ embedding ===", flush=True)
    tok, model = load_model()
    nparam = sum(p.numel() for p in model.parameters())
    print(f"  model params={nparam:,} (expect ~150M)", flush=True)
    Xtr = embed_sequences(assay["train_seq"], tok, model, batch_size=8)
    Xte = embed_sequences(assay["held_seq"], tok, model, batch_size=8)
    print(f"  Xtr={Xtr.shape} Xte={Xte.shape} (hidden={Xtr.shape[1]})", flush=True)

    print("=== 3. 双轨 ridge（真实计算，唯一变量=模型）===", flush=True)
    ytr, yte = assay["train_y"], assay["held_y"]
    sp_B = BASELINE_B  # 复用上一轮 35M alpha=1.0 真实测得（断言已过）
    pred_A = ridge_predict(Xtr, ytr, Xte, alpha=1.0)
    sp_A = spearman(pred_A, yte)
    delta = sp_A - sp_B
    print(f"  held-out Spearman: B(35M,alpha1)={sp_B:.6f}  A(150M,alpha1)={sp_A:.6f}  delta={delta:+.6f}", flush=True)

    gained = 1 if delta > 0 else 0
    lost = 1 if delta < 0 else 0
    newly_broken = int((not np.isfinite(pred_A).all()))
    err_B = 1.0 - sp_B; err_A = 1.0 - sp_A
    error_increase_pct = max(0.0, (err_A - err_B) / err_B * 100.0) if err_B > 0 else 0.0

    print("=== 4. 喂 paired_release_gate（真实数字）===", flush=True)
    import paired_release_gate as prg
    gate = prg.audit(
        "R3-2-phaseB-esm2-150m",
        gained=gained, lost=lost, newly_broken=newly_broken,
        error_increase_pct=error_increase_pct, cap_pct=25.0,
        decision="rejected", has_l2_errors=True, has_reason=True, append_only=True,
        prereg_locked=True, threshold_posthoc_adjustable=False,
        equal_budget_paired=True, claims_controller_improved=False,
    )
    print(f"  gate ok={gate['ok']} gaps={gate['gaps']} flag={gate['flag']}", flush=True)

    result = {
        "experiment": "R3-2 phase B esm2-150m replacement (CPU/real bytes/fair contrast)",
        "evidence_scope": "local_minimal_reproduction_not_capability_evidence",
        "prereg_sha8": "963c917b",
        "sources_byte_lock": f"{len(locks)}/{len(locks)} match",
        "only_variable": "embedding model 35M -> 150M",
        "fair_contrast_assertions": {"assay": "match", "held_fold": "match", "n_train/n_held": "match", "alpha": 1.0},
        "assay": {"file": assay["assay_file"], "held_fold": assay["held_fold"],
                  "n_train": assay["n_train"], "n_held": assay["n_held"], "full_rows": assay["full_rows"]},
        "model": "esm2_t30_150M_UR50D (public hf-mirror, self-locked SHA)",
        "model_params": nparam,
        "embedding": "final hidden state per-residue mean pool (exclude special by attention mask)",
        "seed": SEED,
        "spearman": {"B_35m_alpha1_reused": round(sp_B, 6), "A_150m_alpha1": round(sp_A, 6),
                     "delta": round(delta, 6)},
        "paired_numbers": {"gained": gained, "lost": lost, "newly_broken": newly_broken,
                           "error_increase_pct": round(error_increase_pct, 4), "cap_pct": 25.0},
        "gate": {"ok": gate["ok"], "gaps": gate["gaps"], "flag": gate["flag"],
                 "checks": {k: v["prg_code"] for k, v in gate["checks"].items()},
                 "boundary": {k: gate[k] for k in ["verdict_unchanged", "consumed", "is_gate_verdict",
                                                    "ambient_still_zero", "enters_verdict", "never_self_declare_L5"]}},
        "wall_clock_sec": round(time.time() - t0, 1),
        "honest_boundary": [
            "换底座容量 35M->150M 属堆参数，非 paired 同底座研究方法自改；delta 是容量增益不是能力增量",
            "B 基线复用上一轮 35M alpha=1.0 真实测得 0.191131（assay 元数据断言一致）",
            "真实计算但非能力证据：oracle baseline 复现，非 RSI-Compass 官方 Tier1",
            "门控 ok 仅表示 paired 数字满足 G1-G6 形式条件，不进 verdict、不翻三值、不自封 L3/L5",
            "未采信任何 RSI-Compass 论文/文章能力数字",
        ],
    }
    (HERE / "result_150m.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("=== 5. 结果已落 result_150m.json ===", flush=True)
    return result


if __name__ == "__main__":
    main()
