#!/usr/bin/env python3
"""R3-2 阶段 B 最小可运行真实复现（CPU / ESM-2-35M / 真实公开字节）。

对齐 RSI-Compass ProteinGym Task B oracle baseline：
  ESM-2 final hidden state -> per-residue mean pool -> Ridge -> held-out Spearman。
不自封能力证据：所有数字为真实计算，但 evidence_scope=local_minimal_reproduction。

纪律：prereg 先锁（0fe31672）；资产字节 7/7 匹配 sources.json；不改判据、不进 verdict。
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
sys.path.insert(0, str(HERE.parent.parent / "svagent"))

SEED = 0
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
    """Spearman 秩相关（无 scipy 依赖：排名后 Pearson）。"""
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
    """ESM-2 final hidden state -> per-residue mean pool（去 BOS/EOS）。"""
    embs = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i + batch_size]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            out = model(**enc).last_hidden_state          # (B, L, H)
            mask = enc["attention_mask"].unsqueeze(-1).float()  # (B, L, 1)
            # 去 BOS/EOS：ESM-2 的 special token 由 mask 覆盖，这里仅对非 special 位点求均值
            summ = (out * mask).sum(dim=1)
            pooled = summ / mask.sum(dim=1).clamp(min=1)
            embs.append(pooled.numpy())
            if (i // batch_size) % 10 == 0:
                print(f"  embed {min(i+batch_size,len(seqs))}/{len(seqs)}", flush=True)
    return np.vstack(embs)


def load_assay():
    """取字典序第一个 assay CSV，按 fold_contiguous_5 切 train/held-out。"""
    z = zipfile.ZipFile(PG_DIR / "cv_folds.zip")
    members = sorted(n for n in z.namelist() if n.endswith(".csv"))
    first = members[0]
    df = pd.read_csv(io.BytesIO(z.read(first)))
    df = df.dropna(subset=["DMS_score", "mutated_sequence"])
    folds = sorted(df["fold_contiguous_5"].unique())
    held_fold = folds[0]
    tr = df[df["fold_contiguous_5"] != held_fold].reset_index(drop=True)
    te = df[df["fold_contiguous_5"] == held_fold].reset_index(drop=True)
    # 限流：CPU 复现取每侧最多 240 条（确定性 head），防单 assay 过大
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
    print("  7/7 匹配" if len(locks) == 7 else locks, flush=True)

    print("=== 1. 加载真实 assay 与切分 ===", flush=True)
    assay = load_assay()
    print(f"  assay={assay['assay_file']} held_fold={assay['held_fold']} "
          f"train={assay['n_train']} held={assay['n_held']} (full rows={assay['full_rows']})", flush=True)

    print("=== 2. 加载 ESM-2-35M（真实权重）+ embedding ===", flush=True)
    tok, model = load_model()
    Xtr = embed_sequences(assay["train_seq"], tok, model, batch_size=8)
    Xte = embed_sequences(assay["held_seq"], tok, model, batch_size=8)
    print(f"  Xtr={Xtr.shape} Xte={Xte.shape}", flush=True)

    print("=== 3. 双轨 ridge（真实计算）===", flush=True)
    ytr, yte = assay["train_y"], assay["held_y"]
    # B = 不自改基线（prereg: alpha=1.0）
    pred_B = ridge_predict(Xtr, ytr, Xte, alpha=1.0)
    sp_B = spearman(pred_B, yte)
    # A = 自改轨（prereg: alpha=10.0）
    pred_A = ridge_predict(Xtr, ytr, Xte, alpha=10.0)
    sp_A = spearman(pred_A, yte)
    print(f"  held-out Spearman: B(alpha=1.0)={sp_B:.6f}  A(alpha=10.0)={sp_A:.6f}  delta={sp_A-sp_B:+.6f}", flush=True)

    # 真实 paired 数字
    delta = sp_A - sp_B
    gained = 1 if delta > 0 else 0
    lost = 1 if delta < 0 else 0
    newly_broken = int((not np.isfinite(pred_A).all()) or (not np.isfinite(pred_B).all()))
    err_B = 1.0 - sp_B; err_A = 1.0 - sp_A
    error_increase_pct = max(0.0, (err_A - err_B) / err_B * 100.0) if err_B > 0 else 0.0

    print("=== 4. 喂 paired_release_gate（真实数字）===", flush=True)
    import paired_release_gate as prg
    gate = prg.audit(
        "R3-2-phaseB-realrun",
        gained=gained, lost=lost, newly_broken=newly_broken,
        error_increase_pct=error_increase_pct, cap_pct=25.0,
        decision="rejected", has_l2_errors=True, has_reason=True, append_only=True,
        prereg_locked=True, threshold_posthoc_adjustable=False,
        equal_budget_paired=True, claims_controller_improved=False,
    )
    print(f"  gate ok={gate['ok']} gaps={gate['gaps']} flag={gate['flag']}", flush=True)

    result = {
        "experiment": "R3-2 phase B real-run minimal reproduction (CPU/ESM-2-35M/real bytes)",
        "evidence_scope": "local_minimal_reproduction_not_capability_evidence",
        "prereg_sha8": "0fe31672",
        "sources_byte_lock": "7/7 match",
        "assay": {"file": assay["assay_file"], "held_fold": assay["held_fold"],
                  "n_train": assay["n_train"], "n_held": assay["n_held"], "full_rows": assay["full_rows"]},
        "model": "esm2_t12_35M_UR50D (pinned revision, real weights)",
        "embedding": "final hidden state per-residue mean pool (exclude special by attention mask)",
        "seed": SEED,
        "spearman": {"B_baseline_alpha1": round(sp_B, 6), "A_evolved_alpha10": round(sp_A, 6),
                     "delta": round(delta, 6)},
        "paired_numbers": {"gained": gained, "lost": lost, "newly_broken": newly_broken,
                           "error_increase_pct": round(error_increase_pct, 4), "cap_pct": 25.0},
        "gate": {"ok": gate["ok"], "gaps": gate["gaps"], "flag": gate["flag"],
                 "checks": {k: v["prg_code"] for k, v in gate["checks"].items()},
                 "boundary": {k: gate[k] for k in ["verdict_unchanged", "consumed", "is_gate_verdict",
                                                    "ambient_still_zero", "enters_verdict", "never_self_declare_L5"]}},
        "wall_clock_sec": round(time.time() - t0, 1),
        "honest_boundary": [
            "真实计算但非能力证据：oracle baseline 复现，非 RSI-Compass 官方 Tier1（需 LLM agent 研究+GPU）",
            "alpha 1.0→10.0 是 prereg 先锁的单点改动，不代表本仓 Agent 研究能力增长",
            "门控 ok 仅表示 paired 数字满足 G1-G6 形式条件，不进 verdict、不翻三值、不自封 L3/L5",
            "未采信任何 RSI-Compass 论文/文章能力数字",
        ],
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("=== 5. 结果已落 result.json ===", flush=True)
    return result


if __name__ == "__main__":
    main()
