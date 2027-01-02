"""Export a trusted reader checkpoint, optionally merging the final RL adapter."""

import argparse
import json
from pathlib import Path


def export(root, adapter):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if adapter:
        from peft import PeftModel

        if json.loads((adapter / "committed.json").read_text())["step"] != 300:
            raise ValueError("Expected step 300")
        cfg = json.loads((adapter / "adapter_config.json").read_text())
        if set(cfg["target_modules"]) != {f"{p}_proj" for p in ("q", "k", "v", "o", "gate", "up", "down")}:
            raise ValueError("Expected attention and MLP adapters")
        base = root / "export_100000"
        model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16)
        tok = AutoTokenizer.from_pretrained(base)
        model = PeftModel.from_pretrained(model, adapter).merge_and_unload(safe_merge=True)
        out = root / "export_rl300"
    else:
        state = torch.load(root / "sft/step100000.pt", map_location="cpu", weights_only=False, mmap=True)
        cfg = state["config"]
        if state["step"] != 100000 or cfg["smoke"]:
            raise ValueError("Expected a full SFT run")
        tok = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
        model = AutoModelForCausalLM.from_pretrained(
            cfg["model"], revision=cfg["revision"], dtype=torch.bfloat16
        )
        model.load_state_dict({k.removeprefix("model."): v for k, v in state["model"].items()}, strict=True)
        out = root / "export_100000"
    out.mkdir(exist_ok=False)
    model.save_pretrained(out)
    tok.save_pretrained(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--adapter", type=Path)
    args = p.parse_args()
    export(args.root, args.adapter)
