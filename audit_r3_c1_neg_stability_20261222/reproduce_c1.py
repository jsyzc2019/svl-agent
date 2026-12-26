#!/usr/bin/env python3
"""R3 层 C-1 阴性稳定性曲线：M1 注意力池化在 ESM-2-150M 代的 paired 单点。

【重新定性】这不是"跨代进化验证"，而是"阴性稳定性验证"：检验 M1 方法改动
无稳健增益这一阴性结论，在跨模型代际（35M→150M）维度是否稳定成立。
（prereg e4fd84ab 分析前锁定；不得冒充进化验证、不进 verdict、不自封。）

口径：
- 代1(35M) M1 delta 复用 B-1(-0.001632)/B-2b(25 配对 -0.000561)，本脚本不重跑。
- 代2(150M) 本脚本新跑：B=150M mean-pool alpha=1（锚点 0.288694），
  A=150M attention-pool alpha=1，A/B 共用同一份 150M 残基级 forward。
- 唯一变量 = 聚合算子 mean->attention；assay/fold/seed/alpha/数据逐字对齐容量轮。

诚实边界：CPU 最小复现非能力证据；跨代 2 点描述性、非 IID、无 p 值；门控 ok 仅形式条件。
"""
from __future__ import annotations
import io, json, sys, zipfile, hashlib, time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

HERE = Path(__file__).resolve().parent
ESM_DIR = HERE / "assets" / "esm2_150m"
PG_DIR = HERE / "assets" / "pg"
sys.path.insert(0, str(HERE.parent / "svagent"))  # C-1 目录在 /workspace 下一层，svagent 在 HERE.parent

SEED = 0
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(16)

PREREG_SHA8 = "e4fd84ab"
GEN2_B_ANCHOR = 0.288694       # 150M 容量轮 A_150m_alpha1（mean-pool alpha=1）
GEN1_M1_DELTA = -0.001632      # B-1（复用，不重跑）
ANCHOR_TOL = 0.0005
EXPECTED_ASSAY = "cv_folds_singles_substitutions/A0A140D2T1_ZIKV_Sourisseau_2019.csv"
EXPECTED_HELD = 0
EXPECTED_NTR, EXPECTED_NTE = 240, 120
T = 1.0
WALL_CAP_SEC = 1500


def verify_assets() -> dict:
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
    print("=== 0. 字节锁复核（150M 5/5）===", flush=True)
    locks = verify_assets()
    print(f"  {len(locks)}/{len(locks)} 匹配", flush=True)

    print("=== 1. 加载 assay 与切分（对齐容量轮断言）===", flush=True)
    assay = load_assay()
    assert assay["assay_file"] == EXPECTED_ASSAY, f"assay 漂移: {assay['assay_file']}"
    assert assay["held_fold"] == EXPECTED_HELD, f"held_fold 漂移: {assay['held_fold']}"
    assert assay["n_train"] == EXPECTED_NTR and assay["n_held"] == EXPECTED_NTE, "样本数漂移"
    print(f"  assay={assay['assay_file']} held_fold={assay['held_fold']} "
          f"train={assay['n_train']} held={assay['n_held']}", flush=True)

    print("=== 2. 加载 ESM-2-150M（真实权重）+ 残基级 forward（A/B 共用）===", flush=True)
    tok, model = load_model()
    nparam = sum(p.numel() for p in model.parameters())
    print(f"  model params={nparam:,} (expect ~150M)", flush=True)
    tr_hidden = embed_residue_hidden(assay["train_seq"], tok, model)
    te_hidden = embed_residue_hidden(assay["held_seq"], tok, model)
    print(f"  hidden seqs: train={len(tr_hidden)} held={len(te_hidden)}", flush=True)

    if time.time() - t0 > WALL_CAP_SEC:
        print(f"TIMEOUT: embedding 阶段已超 cap {WALL_CAP_SEC}s，停跑留痕", flush=True)
        write_result(t0, locks, assay, nparam, None, None, None, None,
                     "case_C_integrity_fail", fail_gate("TIMEOUT_IN_EMBED"), timeout=True)
        return

    print("=== 3. 双轨 ridge（唯一变量=聚合算子）===", flush=True)
    ytr, yte = assay["train_y"], assay["held_y"]
    Xtr_B, Xte_B = pool_mean(tr_hidden), pool_mean(te_hidden)
    Xtr_A, Xte_A = pool_attention(tr_hidden, T), pool_attention(te_hidden, T)
    pred_B = ridge_predict(Xtr_B, ytr, Xte_B, alpha=1.0)
    pred_A = ridge_predict(Xtr_A, ytr, Xte_A, alpha=1.0)
    sp_B = spearman(pred_B, yte)
    sp_A = spearman(pred_A, yte)
    delta = sp_A - sp_B
    print(f"  held-out Spearman: B(150M mean)={sp_B:.6f}  A(150M attention)={sp_A:.6f}  delta={delta:+.6f}", flush=True)

    anchor_ok = abs(sp_B - GEN2_B_ANCHOR) <= ANCHOR_TOL
    print(f"  代2锚点 B={sp_B:.6f} vs ref={GEN2_B_ANCHOR:.6f} -> {'OK' if anchor_ok else 'INTEGRITY_FAIL'}", flush=True)
    if not anchor_ok:
        print("INTEGRITY_FAIL: 代2 B 锚点不达标，停跑留痕，不拼凑", flush=True)
        write_result(t0, locks, assay, nparam, sp_B, sp_A, delta, None,
                     "case_C_integrity_fail", fail_gate("ANCHOR_MISMATCH"))
        return

    gained = 1 if delta > 0 else 0
    lost = 1 if delta < 0 else 0
    newly_broken = int((not np.isfinite(pred_A).all()) or (not np.isfinite(pred_B).all()))
    err_B = 1.0 - sp_B; err_A = 1.0 - sp_A
    error_increase_pct = max(0.0, (err_A - err_B) / err_B * 100.0) if err_B > 0 else 0.0

    print("=== 4. 喂 paired_release_gate（真实数字）===", flush=True)
    import paired_release_gate as prg
    gate = prg.audit(
        "R3-C1-neg-stability-gen2-150m",
        gained=gained, lost=lost, newly_broken=newly_broken,
        error_increase_pct=error_increase_pct, cap_pct=25.0,
        decision="rejected", has_l2_errors=True, has_reason=True, append_only=True,
        prereg_locked=True, threshold_posthoc_adjustable=False,
        equal_budget_paired=True, claims_controller_improved=False,
    )
    print(f"  gate ok={gate['ok']} gaps={gate['gaps']} flag={gate['flag']}", flush=True)

    # 裁决树：gen2 单点无 CI；gen1 25 配对 CI 跨 0。跨代两点均 delta<=0 → 阴性稳定。
    gen1_stable = GEN1_M1_DELTA <= 0  # B-1 单点；B-2b 25 配对 CI 跨 0 亦支持阴性
    gen2_stable = delta <= 0
    if gen1_stable and gen2_stable and not gate["ok"]:
        branch = "case_A_negative_stable"
    elif (delta > 0 and gate["ok"]):
        branch = "case_B_positive_in_one_gen"
    else:
        branch = "case_C_integrity_fail"
    print(f"  跨代裁决: gen1_delta={GEN1_M1_DELTA:+.6f} gen2_delta={delta:+.6f} -> {branch}", flush=True)

    write_result(t0, locks, assay, nparam, sp_B, sp_A, delta,
                 {"gained": gained, "lost": lost, "newly_broken": newly_broken,
                  "error_increase_pct": round(error_increase_pct, 4), "cap_pct": 25.0},
                 branch, gate)


def fail_gate(flag):
    return {"ok": False, "gaps": ["INTEGRITY_OR_TIMEOUT"], "flag": flag, "checks": {},
            "boundary": {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                         "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}}


def write_result(t0, locks, assay, nparam, sp_B, sp_A, delta, paired, branch, gate, timeout=False):
    wall = round(time.time() - t0, 1)
    timed_out = timeout
    integrity_ok = gate.get("flag") != "INTEGRITY_FAIL" and "INTEGRITY_OR_TIMEOUT" not in gate.get("gaps", [])
    # 正常路径 gate 来自 prg.audit：规整 checks 为 prg_code 映射 + 六字段
    if "checks" in gate and gate["checks"] and isinstance(list(gate["checks"].values())[0], dict):
        gate = {"ok": gate["ok"], "gaps": gate["gaps"], "flag": gate["flag"],
                "checks": {k: v["prg_code"] for k, v in gate["checks"].items()},
                "boundary": {k: gate[k] for k in ["verdict_unchanged", "consumed", "is_gate_verdict",
                                                   "ambient_still_zero", "enters_verdict", "never_self_declare_L5"]}}

    result = {
        "experiment": "R3 C-1 negative stability curve: M1 attention pooling on ESM-2-150M (CPU/real bytes)",
        "evidence_scope": "local_minimal_reproduction_not_capability_evidence",
        "prereg_sha8": PREREG_SHA8,
        "redesign_declaration": {
            "is_cross_generational_evolution_validation": False,
            "is_negative_stability_validation": True,
            "statement": "阴性稳定性验证，非跨代进化验证；不宣称能力增量或能力缺失定论",
        },
        "sources_byte_lock": f"{len(locks)}/{len(locks)} match",
        "cross_generation": {
            "gen1_35M": {"model": "esm2_t12_35M_UR50D", "m1_delta": GEN1_M1_DELTA,
                         "m1_25pair_delta": -0.000561, "m1_25pair_ci95": [-0.004136, 0.003014],
                         "source": "B-1(3070359b)/B-2b(39c1a5e0) reused"},
            "gen2_150M": {"model": "esm2_t30_150M_UR50D", "m1_delta": round(delta, 6) if delta is not None else None,
                          "source": "this experiment"},
        },
        "unique_variable": "aggregation operator: mean-pool(B) vs attention-pool(A), same 150M forward",
        "attention": {"weight_source": "embedding L2 norm", "temperature_T": T,
                      "new_learnable_parameters": 0, "external_label_info": False, "updates_backbone": False},
        "assay": {"file": assay["assay_file"], "held_fold": assay["held_fold"],
                  "n_train": assay["n_train"], "n_held": assay["n_held"]},
        "model": "esm2_t30_150M_UR50D (public hf-mirror, self-locked SHA)",
        "model_params": nparam,
        "seed": SEED,
        "baseline_reproduction": {"ref": GEN2_B_ANCHOR,
                                  "got": round(sp_B, 6) if sp_B is not None else None,
                                  "ok": integrity_ok and (sp_B is not None) and (abs(sp_B - GEN2_B_ANCHOR) <= ANCHOR_TOL)},
        "spearman": {"B_150m_mean": round(sp_B, 6) if sp_B is not None else None,
                     "A_150m_attention": round(sp_A, 6) if sp_A is not None else None,
                     "delta": round(delta, 6) if delta is not None else None},
        "paired_numbers": paired,
        "gate": gate,
        "decision_branch": branch,
        "timed_out": timed_out,
        "wall_clock_sec": wall,
        "wall_cap_sec": WALL_CAP_SEC,
        "honest_boundary": [
            "阴性稳定性验证，非跨代进化验证；不冒充层 C 原意、不宣称能力增量或能力缺失定论",
            "跨代 2 点描述性、非 IID、无 p 值；代2 单点无 CI",
            "唯一变量=聚合算子；A/B 共用同一份 150M 残基级 forward；零新增参数、零标签、不更新底座",
            "真实 CPU 最小复现非能力证据；门控 ok 仅形式条件，不进 verdict、不翻三值、不自封 L3/L5",
        ],
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("=== 5. 结果已落 result.json ===", flush=True)


if __name__ == "__main__":
    main()
