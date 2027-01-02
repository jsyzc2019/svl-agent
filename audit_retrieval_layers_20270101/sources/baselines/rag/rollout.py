"""Persistent vLLM rollout worker; reload the current reader LoRA each update."""

import argparse
import json
import os
import time
from pathlib import Path


def atomic(p, d):
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(d))
    t.replace(p)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--worker", type=int, required=True)
    p.add_argument("--max-num-seqs", type=int, default=128)
    a = p.parse_args()
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    a.root.mkdir(parents=True, exist_ok=True)
    if a.worker not in range(4) or (a.root / "workers.stop").exists():
        raise ValueError("Check worker ID and run directory")
    reader = str(a.root.parent / "export_100000")
    llm = LLM(
        reader,
        dtype="bfloat16",
        max_model_len=12288,
        gpu_memory_utilization=0.85,
        max_num_seqs=a.max_num_seqs,
        enable_lora=True,
        max_lora_rank=64,
        max_loras=1,
        enable_prefix_caching=True,
        seed=a.worker,
    )
    atomic(a.root / f"worker_{a.worker}.ready", dict(pid=os.getpid()))
    seen = set()
    while not (a.root / "workers.stop").exists():
        for command in sorted(a.root.glob(f"rollout_*_w{a.worker}.request.json")):
            if command.name in seen:
                continue
            req = json.loads(command.read_text())
            result = command.with_name(command.name.replace(".request.json", ".result.json"))
            if result.exists():
                seen.add(command.name)
                continue
            adapter = LoRARequest(f"step{req['step']}", req["step"] + 1, req["adapter"])
            prompts = [{"prompt_token_ids": q["prompt_ids"]} for q in req["questions"]]
            params = SamplingParams(
                n=req["group"],
                temperature=0.7,
                top_p=0.95,
                top_k=20,
                max_tokens=1024,
                seed=req["seed"],
                logprobs=1,
            )
            outputs = llm.generate(prompts, params, lora_request=adapter, use_tqdm=False)
            rows = []
            for q, o in zip(req["questions"], outputs, strict=True):
                for c in o.outputs:
                    rows.append(
                        dict(
                            question=q["question"],
                            answer=q["answer"],
                            prompt_ids=q["prompt_ids"],
                            token_ids=list(c.token_ids),
                            text=c.text,
                            finish_reason=c.finish_reason,
                            logprobs=[lp[t].logprob for t, lp in zip(c.token_ids, c.logprobs, strict=True)],
                        )
                    )
            atomic(result, dict(step=req["step"], rows=rows))
            seen.add(command.name)
            llm.llm_engine.remove_lora(req["step"] + 1)
        time.sleep(0.5)


if __name__ == "__main__":
    main()
