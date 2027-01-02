"""Full-parameter Qwen reader SFT with replicated DP and FP32 Adam/master weights.

This PyTorch comparison runner consumes examples from baselines.rag.prepare_sft.
BF16 autocast, FlashAttention2 and activation checkpointing reduce activation cost.
Only response hidden states are projected to the vocabulary (exact masked CE).
"""

import argparse
import contextlib
import json
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch.nn.functional as F
import transformers
from torch.nn.parallel import DistributedDataParallel as DDP
from transformers import AutoModelForCausalLM

from baselines.rag.sft_data import MappedRows, collate, file_sha256


class ResponseOnlyLM(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask, labels):
        hidden = self.model.model(
            input_ids=input_ids, attention_mask=attention_mask, use_cache=False
        ).last_hidden_state
        targets = labels[:, 1:]
        active = targets != -100
        logits = self.model.lm_head(hidden[:, :-1][active])
        return F.cross_entropy(logits.float(), targets[active], reduction="sum")


def learning_rate(step, peak, warmup, total):
    if step < warmup:
        return peak * (step + 1) / warmup
    progress = min(1.0, (step - warmup) / max(1, total - warmup - 1))
    return peak * 0.5 * (1 + math.cos(math.pi * progress))


def epoch_order(rows, seed, epoch):
    """Equal source exposure, independent shuffled order inside each source."""
    source_ids = rows.source_ids if isinstance(rows, MappedRows) else np.array([r["source"] for r in rows])
    sources = sorted(set(source_ids.tolist()))
    pools = [np.flatnonzero(source_ids == s).tolist() for s in sources]
    rng = random.Random(seed + epoch)
    for pool in pools:
        rng.shuffle(pool)
    return [p[i % len(p)] for i in range(max(map(len, pools))) for p in pools]


def save_checkpoint(path, wrapped, optimizer, step, config, data_hash, rng_states):
    """Atomic checkpoint including master weights and Adam moments."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    torch.save(
        dict(
            model=wrapped.state_dict(),
            optimizer=optimizer.state_dict(),
            step=step,
            config=config,
            data_sha256=data_hash,
            rng_states=rng_states,
        ),
        tmp,
    )
    tmp.rename(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--attention", choices=("sdpa", "flash_attention_2"), default="sdpa")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", default="Qwen/Qwen3-4B")
    p.add_argument("--revision", default="1cfa9a7208912126459214e8b04321603b3df60c")
    p.add_argument("--steps", type=int, default=100000)
    p.add_argument("--schedule-steps", type=int, default=100000)
    p.add_argument("--warmup", type=int, default=8000)
    p.add_argument("--lr", type=float, default=1e-5)
    p.add_argument("--global-batch", type=int, default=16)
    p.add_argument("--micro-batch", type=int, default=2)
    p.add_argument("--fixed-length", type=int, default=None)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--warmup-measure-steps", type=int, default=5)
    p.add_argument("--save-every", type=int, default=2000)
    p.add_argument(
        "--save-smoke-checkpoint",
        action="store_true",
        help="Save the final smoke checkpoint to measure I/O and verify resume",
    )
    p.add_argument("--keep-checkpoints", type=int, default=3)
    p.add_argument("--resume", type=Path)
    a = p.parse_args()
    if a.keep_checkpoints < 1:
        raise ValueError("Keep at least one checkpoint")
    rank, world, local = (
        int(os.environ.get("RANK", 0)),
        int(os.environ.get("WORLD_SIZE", 1)),
        int(os.environ.get("LOCAL_RANK", 0)),
    )
    torch.cuda.set_device(local)
    device = torch.device("cuda", local)
    if world > 1:
        dist.init_process_group("nccl", device_id=device)
    if a.global_batch % (world * a.micro_batch):
        raise ValueError("Global batch must be divisible by DP × micro batch")
    accum = a.global_batch // (world * a.micro_batch)
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    random.seed(a.seed)
    data_hash = file_sha256(a.data)
    artifact = torch.load(a.data, map_location="cpu", weights_only=False)
    if artifact["manifest"]["sample_only"] and not a.smoke:
        raise ValueError("Sample-only artifacts are for smoke tests, not the full training run")
    if artifact.get("format") == "memmap-v1":
        if rank == 0:
            for name, expected in artifact["manifest"]["files"].items():
                if file_sha256(a.data.parent / name) != expected:
                    raise ValueError(f"Data artifact checksum mismatch: {name}")
        if world > 1:
            dist.barrier()
        rows = MappedRows(a.data.parent)
    else:
        rows = artifact["rows"]
    pad_id = artifact["pad_id"]
    a.out.mkdir(parents=True, exist_ok=True)
    if (a.out / "metrics.jsonl").exists():
        raise FileExistsError("Choose a fresh output directory, also when resuming")
    load_start = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(
        a.model, revision=a.revision, dtype=torch.bfloat16, attn_implementation=a.attention
    )
    model = model.float().to(device)
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.train()
    wrapped = ResponseOnlyLM(model)
    optimizer = torch.optim.AdamW(
        wrapped.parameters(), lr=a.lr, betas=(0.9, 0.999), weight_decay=0.1, eps=1e-8, fused=True
    )
    start = 0
    if a.resume:
        state = torch.load(a.resume, map_location="cpu", weights_only=False)
        if state["data_sha256"] != data_hash:
            raise ValueError("Resume dataset hash changed")
        for key in ["global_batch", "lr", "warmup", "schedule_steps", "seed", "model", "revision"]:
            if state["config"][key] != getattr(a, key):
                raise ValueError(f"Resume setting changed: {key}")
        wrapped.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        start = state["step"]
        if len(state["rng_states"]) != world:
            raise ValueError("Resume requires the same DP size for exact RNG restoration")
        rng = state["rng_states"][rank]
        torch.set_rng_state(rng["cpu"])
        torch.cuda.set_rng_state(rng["cuda"], device)
        del state
    train_model = (
        DDP(wrapped, device_ids=[local], gradient_as_bucket_view=True, broadcast_buffers=False)
        if world > 1
        else wrapped
    )
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - load_start
    config = {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()}
    config.update(
        dp=world,
        accumulation=accum,
        data_sha256=data_hash,
        torch=torch.__version__,
        transformers=transformers.__version__,
        gpu=torch.cuda.get_device_name(),
        code_sha256={
            name: file_sha256(Path(__file__).with_name(name)) for name in ["train_sft.py", "sft_data.py"]
        },
        trainable_parameters=sum(p.numel() for p in model.parameters()),
        precision="fp32 parameters/gradients/Adam, bf16 autocast",
    )
    if rank == 0:
        (a.out / "config.json").write_text(json.dumps(config, indent=2) + "\n")
        print(json.dumps(dict(event="loaded", seconds=load_seconds, **config)), flush=True)
    records, current_epoch, order, checkpoint_seconds = [], -1, [], []
    order_len = 0
    for step in range(start, a.steps):
        if world > 1:
            dist.barrier()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        batch_rows = []
        for m in range(accum):
            local_rows = []
            for b in range(a.micro_batch):
                global_index = step * a.global_batch + m * world * a.micro_batch + rank * a.micro_batch + b
                if not order:
                    order = epoch_order(rows, a.seed, 0)
                    order_len, current_epoch = len(order), 0
                epoch = global_index // order_len
                if epoch != current_epoch:
                    order = epoch_order(rows, a.seed, epoch)
                    current_epoch = epoch
                local_rows.append(rows[order[global_index % order_len]])
            batch_rows.append(local_rows)
        batches = [
            {k: v.to(device) for k, v in collate(rs, pad_id, a.fixed_length).items()} for rs in batch_rows
        ]
        count = sum((b["labels"][:, 1:] != -100).sum() for b in batches)
        totals = torch.stack([count, sum(b["attention_mask"].sum() for b in batches)])
        if world > 1:
            dist.all_reduce(totals)
        if totals[0].item() == 0:
            raise ValueError("Batch has no supervised tokens")
        optimizer.zero_grad(set_to_none=True)
        lr = learning_rate(step, a.lr, a.warmup, a.schedule_steps)
        for g in optimizer.param_groups:
            g["lr"] = lr
        summed_loss = torch.zeros((), device=device)
        for m, batch in enumerate(batches):
            sync = train_model.no_sync() if world > 1 and m < accum - 1 else contextlib.nullcontext()
            with sync, torch.autocast("cuda", dtype=torch.bfloat16):
                loss_sum = train_model(**batch)
                # DDP averages rank gradients; normalize over ALL response tokens globally.
                loss = loss_sum * world / totals[0]
            loss.backward()
            summed_loss += loss_sum.detach()
        grad_norm = torch.nn.utils.clip_grad_norm_(train_model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        if world > 1:
            dist.all_reduce(summed_loss)
        torch.cuda.synchronize()
        elapsed = torch.tensor(time.perf_counter() - t0, device=device)
        if world > 1:
            dist.all_reduce(elapsed, op=dist.ReduceOp.MAX)
        memory = torch.tensor(torch.cuda.max_memory_allocated(), device=device)
        if world > 1:
            dist.all_reduce(memory, op=dist.ReduceOp.MAX)
        record = dict(
            step=step + 1,
            seconds=elapsed.item(),
            loss=(summed_loss / totals[0]).item(),
            grad_norm=grad_norm.item(),
            lr=lr,
            response_tokens=totals[0].item(),
            input_tokens=totals[1].item(),
            peak_allocated_gib=memory.item() / 2**30,
        )
        if not math.isfinite(record["loss"]):
            raise ValueError("Non-finite loss")
        records.append(record)
        if rank == 0:
            print(json.dumps(record), flush=True)
            with (a.out / "metrics.jsonl").open("a") as f:
                f.write(json.dumps(record) + "\n")
        should_save = (not a.smoke and ((step + 1) % a.save_every == 0 or step + 1 == a.steps)) or (
            a.save_smoke_checkpoint and step + 1 == a.steps
        )
        if should_save:
            save_start = time.perf_counter()
            rng = dict(cpu=torch.get_rng_state(), cuda=torch.cuda.get_rng_state(device))
            rng_states = [None] * world
            if world > 1:
                dist.all_gather_object(rng_states, rng)
            else:
                rng_states = [rng]
            if rank == 0:
                target = a.out / f"step{step + 1}.pt"
                save_checkpoint(target, wrapped, optimizer, step + 1, config, data_hash, rng_states)
                checkpoints = sorted(a.out.glob("step*.pt"), key=lambda x: int(x.stem[4:]))
                for old in checkpoints[: -a.keep_checkpoints]:
                    old.unlink()
            if world > 1:
                dist.barrier()
            seconds = time.perf_counter() - save_start
            checkpoint_seconds.append(seconds)
            if rank == 0:
                print(
                    json.dumps(
                        dict(event="checkpoint", step=step + 1, seconds=seconds, bytes=target.stat().st_size)
                    ),
                    flush=True,
                )
    measured = records[a.warmup_measure_steps :]
    if rank == 0 and measured:
        seconds = np.array([r["seconds"] for r in measured])
        summary = dict(
            measured_steps=len(measured),
            load_seconds=load_seconds,
            mean_step_seconds=float(seconds.mean()),
            median_step_seconds=float(np.median(seconds)),
            p90_step_seconds=float(np.percentile(seconds, 90)),
            projected_100k_hours=float(seconds.mean() * 100000 / 3600),
            peak_allocated_gib=max(r["peak_allocated_gib"] for r in records),
            examples_per_second=a.global_batch / float(seconds.mean()),
            nonpadding_tokens_per_second=sum(r["input_tokens"] for r in measured) / float(seconds.sum()),
            caveat="Excludes checkpoint, full-data preparation, evaluation and operational downtime.",
        )
        if checkpoint_seconds:
            summary["checkpoint_seconds"] = checkpoint_seconds
            summary["projected_100k_hours_with_checkpoint_io"] = (
                summary["projected_100k_hours"]
                + math.ceil(100000 / a.save_every) * np.mean(checkpoint_seconds) / 3600
            )
        (a.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps(summary), flush=True)
    if world > 1:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
