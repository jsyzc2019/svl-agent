"""Compare exported Torch bank encoding to the JAX reference before QA evaluation."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    from inference.serving.validation import digest

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export", type=Path, required=True)
    p.add_argument("--out", type=Path, help="Write the report outside the export directory")
    a = p.parse_args()
    meta = json.loads((a.export / "meta.json").read_text())
    all_linear = meta.get("lora_all_linear", False)
    assert meta["encoder_lora_rank"] == 64
    assert meta["encoder_lora_merged"] == (196 if all_linear else 84)
    if all_linear:
        assert meta["lora_merged"] == 252
    import numpy as np
    from inference.serving.bank_builder import TrainedBankEncoder

    ref = np.load(a.export / "reference/bank.npz")
    enc = TrainedBankEncoder(a.export, docs_per_batch=len(ref["tok_ids"]), compile=False)
    k, v = enc.encode_docs(ref["tok_ids"], ref["tok_masks"])
    report = {}
    for name, got, expected in [("keys", k, ref["norm_k"]), ("values", v, ref["raw_v"])]:
        x, y = got.float().numpy().reshape(-1), expected.astype(np.float32).reshape(-1)
        relative = float(np.linalg.norm(x - y) / np.linalg.norm(y))
        cosine = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y)))
        report[name] = dict(relative_l2=relative, cosine=cosine)
        assert np.isfinite(x).all() and relative < 0.05 and cosine > 0.99, report
    report.update(
        passed=True,
        encoder_sha256=digest(a.export / "encoder.safetensors"),
    )
    report_path = a.out or a.export / "encoder_parity.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    enc.close()


if __name__ == "__main__":
    main()
