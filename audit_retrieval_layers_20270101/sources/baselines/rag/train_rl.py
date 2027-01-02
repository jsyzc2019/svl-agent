"""Vanilla RAG DAPO: canonical frozen retrieval, persistent vLLM and synchronous LoRA updates.

Four training GPUs and four rollout GPUs; 32 x 16 rollouts form ONE global update.
A single on-policy update has ratio=1, exactly the historical TRL num_iterations=1
surrogate. Group std uses sample correction=1; truncated rows affect advantages but
are excluded from token loss and its global normalizer. No KL/entropy regularizer.
"""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
from .rewards import advantages, judge_rows, penalty


def atomic(p, d):
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(d))
    t.replace(p)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--attention", choices=("sdpa", "flash_attention_2"), default="sdpa")
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--steps", type=int, default=300)
    p.add_argument("--questions", type=int, default=32)
    p.add_argument("--group", type=int, default=16)
    p.add_argument("--micro-batch-size", type=int, default=4)
    p.add_argument("--resume", type=Path)
    p.add_argument("--smoke", action="store_true")
    p.add_argument(
        "--execute", action="store_true", required=True, help="Authorize paid OpenRouter reward judging"
    )
    a = p.parse_args()
    if not 1 <= a.steps <= 300 or not 4 <= a.questions <= 32 or a.group < 2:
        raise ValueError("Invalid rollout size")
    if not a.smoke and (a.steps, a.questions, a.group) != (300, 32, 16):
        p.error("Use 300 steps and 32 groups of 16 for the full run")
    import torch
    import torch.distributed as dist
    from dotenv import load_dotenv
    from peft import LoraConfig, get_peft_model, set_peft_model_state_dict
    from safetensors.torch import load_file
    from transformers import AutoModelForCausalLM

    load_dotenv(ROOT / ".env")
    out = a.root.resolve()
    out.mkdir(exist_ok=True)
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise ValueError("Missing reward service credentials")
    if (out / "workers.stop").exists() or (not a.resume and (out / "config.json").exists()):
        raise FileExistsError(out)
    prompts = out.parent / "prompts"
    manifest = json.loads((prompts / "manifest.json").read_text())
    rank = int(os.environ["RANK"])
    world = int(os.environ["WORLD_SIZE"])
    local = int(os.environ["LOCAL_RANK"])
    assert world == 4
    torch.cuda.set_device(local)
    dist.init_process_group("nccl", device_id=torch.device("cuda", local))
    torch.manual_seed(0)
    reader = out.parent / "export_100000"
    model = AutoModelForCausalLM.from_pretrained(
        reader, dtype=torch.bfloat16, attn_implementation=a.attention
    ).cuda()
    model = get_peft_model(
        model,
        LoraConfig(
            r=64,
            lora_alpha=32,
            lora_dropout=0,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            bias="none",
            task_type="CAUSAL_LM",
        ),
    )
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    model.config.use_cache = False
    model.eval()
    params = [p for p in model.parameters() if p.requires_grad]
    assert all(p.dtype == torch.float32 for p in params)
    opt = torch.optim.AdamW(params, lr=3e-5, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
    first = 1
    if a.resume:
        set_peft_model_state_dict(model, load_file(str(a.resume / "adapter_model.safetensors")))
        state = torch.load(a.resume / "training_state.pt", map_location="cpu", weights_only=False)
        opt.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torch_rng"])
        torch.cuda.set_rng_state(state["cuda_rng"])
        first = state["step"] + 1
    if rank == 0:
        atomic(
            out / "config.json",
            dict(
                steps=a.steps,
                questions=a.questions,
                group=a.group,
                base=str(reader),
                target_modules=sorted(model.peft_config["default"].target_modules),
                trainable_parameters=sum(p.numel() for p in params),
            ),
        )

    def wait(path, seconds=3600):
        start = time.time()
        while not path.exists():
            if time.time() - start > seconds:
                raise TimeoutError(str(path))
            time.sleep(1)

    for step in range(first, a.steps + 1):
        started = time.time()
        if rank == 0:
            path = prompts / f"input_{step:03d}.json"
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[path.name]:
                raise ValueError("RAG prompt checksum mismatch")
            source = json.loads(path.read_text())
            questions = source["questions"][: a.questions]
            adapter = out / "policies" / f"{step - 1:03d}"
            model.save_pretrained(adapter)
            for w in range(4):
                wait(out / f"worker_{w}.ready")
                atomic(
                    out / f"rollout_{step:03d}_w{w}.request.json",
                    dict(
                        step=step,
                        questions=questions[w::4],
                        group=a.group,
                        adapter=str(adapter),
                        seed=step * 1009 + w,
                    ),
                )
            rows = []
            # Reassemble questions in contiguous G-blocks; worker interleaving does not affect group math.
            for w in range(4):
                f = out / f"rollout_{step:03d}_w{w}.result.json"
                wait(f)
                result = json.loads(f.read_text())
                expected = [q for q in questions[w::4] for _ in range(a.group)]
                if result["step"] != step or any(
                    row["prompt_ids"] != q["prompt_ids"] or row["answer"] != q["answer"]
                    for row, q in zip(result["rows"], expected, strict=True)
                ):
                    raise ValueError("Rollout step or prompt order mismatch")
                rows.extend(result["rows"])
            assert len(rows) == a.questions * a.group
            jf = out / f"judgments_{step:03d}.json"
            if jf.exists():
                judgments = json.loads(jf.read_text())
            else:
                judgments = judge_rows(rows)
                atomic(jf, judgments)
            lens = np.array([len(r["token_ids"]) for r in rows])
            reward = np.array([r["score"] for r in judgments]) + penalty(lens)
            adv = advantages(reward, a.group)
            denom = sum(len(r["token_ids"]) for r in rows if r["finish_reason"] != "length")
            assert denom > 0
            for r, v in zip(rows, adv, strict=True):
                r["advantage"] = float(v)
            atomic(out / f"train_{step:03d}.json", dict(rows=rows, denom=denom))
        dist.barrier()
        batch = json.loads((out / f"train_{step:03d}.json").read_text())
        rows = batch["rows"]
        denom = batch["denom"]
        opt.zero_grad(set_to_none=True)
        loss_total = torch.zeros((), device="cuda", dtype=torch.float32)
        checked = False
        # Length-balanced LPT assignment across ranks to eliminate straggler idle time at all_reduce.
        active = [r for r in rows if r["finish_reason"] != "length" and r["advantage"] != 0]
        active.sort(key=lambda r: len(r["prompt_ids"]) + len(r["token_ids"]), reverse=True)
        rank_loads = [0] * world
        my_rows = []
        for r in active:
            dst = min(range(world), key=rank_loads.__getitem__)
            rank_loads[dst] += len(r["prompt_ids"]) + len(r["token_ids"])
            if dst == rank:
                my_rows.append(r)
        mbs = max(1, a.micro_batch_size)
        for mb_start in range(0, len(my_rows), mbs):
            mb = my_rows[mb_start : mb_start + mbs]
            seqs = [r["prompt_ids"] + r["token_ids"] for r in mb]
            max_len = max(len(s) for s in seqs)
            min_prompt = min(len(r["prompt_ids"]) for r in mb)
            keep = max_len - (min_prompt - 1)
            offset = max_len - keep
            ids = torch.zeros((len(mb), max_len), dtype=torch.long, device="cuda")
            attn_mask = torch.zeros((len(mb), max_len), dtype=torch.long, device="cuda")
            for i, s in enumerate(seqs):
                ids[i, : len(s)] = torch.tensor(s, dtype=torch.long, device="cuda")
                attn_mask[i, : len(s)] = 1
            # Single batched forward over length-sorted micro-batch with FlashAttention-2.
            logits = model(
                input_ids=ids, attention_mask=attn_mask, logits_to_keep=keep, use_cache=False
            ).logits.float()
            mb_loss = torch.zeros((), device="cuda", dtype=torch.float32)
            for i, r in enumerate(mb):
                p_len = len(r["prompt_ids"])
                n = len(r["token_ids"])
                s_idx = (p_len - 1) - offset
                lg_i = logits[i, s_idx : s_idx + n]
                tgt_i = ids[i, p_len : p_len + n]
                if not checked:
                    raw_lp = lg_i.gather(-1, tgt_i.unsqueeze(-1)).squeeze(-1) - torch.logsumexp(lg_i, dim=-1)
                    diff = float((raw_lp.detach().cpu() - torch.tensor(r["logprobs"])).abs().mean())
                    assert diff < 0.15, ("rollout/training logprob mismatch", diff)
                    checked = True
                lg_i = lg_i / 0.7
                lp = lg_i.gather(-1, tgt_i.unsqueeze(-1)).squeeze(-1) - torch.logsumexp(lg_i, dim=-1)
                ratio = torch.exp(lp - lp.detach())
                clipped = ratio.clamp(0.8, 1.28)
                mb_loss = (
                    mb_loss - torch.minimum(ratio * r["advantage"], clipped * r["advantage"]).sum() / denom
                )
            mb_loss.backward()
            loss_total += mb_loss.detach()
            del logits, mb_loss, ids, attn_mask
        assert torch.isfinite(loss_total), "non-finite loss_total"
        grads = [p.grad if p.grad is not None else torch.zeros_like(p) for p in params]
        flat_grad = torch._utils._flatten_dense_tensors(grads)
        dist.all_reduce(flat_grad, op=dist.ReduceOp.SUM)
        for p, g in zip(params, torch._utils._unflatten_dense_tensors(flat_grad, grads)):
            p.grad = g
        norm = torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        lr = 3e-5 * min((step - 1) / 5, 1.0)
        for g in opt.param_groups:
            g["lr"] = lr
        opt.step()
        total = loss_total.clone()
        dist.all_reduce(total)
        if rank == 0:
            metrics = dict(
                step=step,
                dataset=source["dataset"],
                loss=float(total),
                grad_norm=float(norm),
                lr=lr,
                reward=float(reward.mean()),
                correctness=float(np.mean([r["score"] for r in judgments])),
                mean_length=float(lens.mean()),
                truncation=float(np.mean([r["finish_reason"] == "length" for r in rows])),
                overlong_penalty=float(penalty(lens).mean()),
                nonzero_advantages=int(np.count_nonzero(adv)),
                seconds=time.time() - started,
            )
            print("RL_METRICS", json.dumps(metrics), flush=True)
            with (out / "metrics.jsonl").open("a") as f:
                f.write(json.dumps(metrics) + "\n")
            if step % 5 == 0 or step == a.steps or a.smoke:
                dest = out / "checkpoints" / f"{step:03d}"
                model.save_pretrained(dest)
                torch.save(
                    dict(
                        step=step,
                        optimizer=opt.state_dict(),
                        torch_rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state(),
                    ),
                    dest / "training_state.pt",
                )
                atomic(dest / "committed.json", dict(step=step, metrics=metrics))
            atomic(out / "progress.json", metrics)
        dist.barrier()
    if rank == 0:
        (out / "workers.stop").touch()
        atomic(out / "complete.json", dict(step=a.steps))
    dist.destroy_process_group()


if __name__ == "__main__":
    main()
