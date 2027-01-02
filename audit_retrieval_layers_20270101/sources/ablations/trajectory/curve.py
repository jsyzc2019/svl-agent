"""Evaluate one checkpoint in the frozen-versus-joint RL300 trajectory."""

import argparse
import json
import os
import random
import time
from pathlib import Path

from utils.artifacts.hub import SFT100K, resolve_sft

from ablations.trajectory.curve_runtime import (
    ALL_LINEAR,
    DECODE_PROTOCOL,
    MAX_NEW,
    SAMPLING,
    SFT,
    encode_bank,
    generate,
    load_arm,
    load_runtime,
    padded_width,
    place_for_decoder,
    prompt_text,
    provenance,
    read_inputs,
    seed_for,
    tokenize_docs,
)


def write_rows(path, rows):
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in rows))
    tmp.replace(path)


COUNTS = {"musique": 86, "hotpotqa": 85, "2wikimultihopqa": 85}
SUBSET_SEED = 20261202
STEPS = range(15, 301, 15)


def selected_indices(dataset):
    return sorted(random.Random(f"{SUBSET_SEED}:{dataset}").sample(range(256), COUNTS[dataset]))


def make_scorer(judge_env):
    from dotenv import load_dotenv

    from utils.runtime.text import split_thinking
    from train.rl.rewards import JUDGEMENT_PATTERN, OpenRouterLLMJudge

    load_dotenv(judge_env)
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("OpenRouter credentials are unavailable")
    judges = (
        OpenRouterLLMJudge(
            pooled_fallback="anthropic/claude-sonnet-5",
            model="openai/gpt-oss-safeguard-20b",
            max_workers=32,
            timeout=20,
            max_retries=4,
        ),
        OpenRouterLLMJudge(
            pooled_fallback="anthropic/claude-sonnet-5",
            model="anthropic/claude-sonnet-5",
            max_workers=32,
            timeout=30,
            max_retries=3,
        ),
    )

    def score(row):
        _, answer = split_thinking(row["completion"])
        for judge in judges:
            reward, raw = judge._score_one(row["question"], row["ground_truth"], answer)
            tags = JUDGEMENT_PATTERN.findall(raw or "")
            if tags and tags[-1].strip().lower() in {"match", "not match"} and reward in (0, 1):
                return int(reward), judge._model
        return None

    return score


def evaluate_dataset(rt, args, decoder, checkpoint_sha, dataset, score):
    cohort, docs = read_inputs(args.data, dataset, prepared=args.prepared)
    queries = cohort["queries"]
    indices = selected_indices(dataset)
    path = args.output / f"{dataset}.jsonl"
    partial = path.with_suffix(".partial.jsonl")
    existing = path if path.is_file() else partial
    rows = [json.loads(line) for line in existing.read_text().splitlines()] if existing.is_file() else []

    for row, index in zip(rows, indices[: len(rows)], strict=True):
        if any(row.get(k) != v for k, v in cohort["_identity"].items() if k != "input_source"):
            raise ValueError(f"Incompatible saved cohort or corpus in {existing}")
        if (
            row["index"],
            row["seed"],
            row["question_key"],
            row["cohort_sha256"],
            row["checkpoint_sha256"],
            row["arm"],
            row["step"],
            row["decode_protocol"],
        ) != (
            index,
            seed_for(index),
            queries[index]["question_key"],
            cohort["queries_sha256"],
            checkpoint_sha,
            args.arm,
            args.step,
            DECODE_PROTOCOL,
        ):
            raise ValueError(f"Invalid saved row in {existing}")
    if path.is_file():
        if len(rows) != len(indices) or any(row.get("reward") not in (0, 1) for row in rows):
            raise ValueError(f"Incomplete final result in {path}")
        return

    if len(rows) < len(indices):
        ids, masks, mapping = tokenize_docs(rt, docs)
        raw_bank = encode_bank(rt, decoder, dataset, ids, masks)
        params = place_for_decoder(rt, decoder, raw_bank)
        del raw_bank
        meta = provenance(dataset, cohort, mapping)
        prompts = [rt.tok(prompt_text(rt.tok, query["question"]))["input_ids"] for query in queries]
        width = padded_width(max(map(len, prompts)))
        print(f"BANK {dataset} {len(mapping):,} slots, {len(indices)} selected questions", flush=True)
        for index in indices[len(rows) :]:
            start = time.perf_counter()
            result = generate(rt, params, prompts[index], width, seed_for(index))
            result.pop("completion_token_ids")
            query = queries[index]
            rows.append(
                dict(
                    **result,
                    **meta,
                    arm=args.arm,
                    step=args.step,
                    index=index,
                    seed=seed_for(index),
                    question_key=query["question_key"],
                    question=query["question"],
                    ground_truth=query["answer"],
                    checkpoint_sha256=checkpoint_sha,
                    bank_slots=len(mapping),
                    decode_protocol=DECODE_PROTOCOL,
                    max_new=MAX_NEW,
                    sampling=SAMPLING,
                    duration_s=time.perf_counter() - start,
                )
            )
            if len(rows) == 1 or len(rows) % 8 == 0 or len(rows) == len(indices):
                write_rows(partial, rows)
                print(f"GENERATE {dataset} {len(rows)}/{len(indices)}", flush=True)
        del params

    for attempt in range(4):
        pending = [row for row in rows if "reward" not in row]
        if not pending:
            break
        from train.rl.rewards import JUDGE_POOL

        for row, verdict in zip(pending, JUDGE_POOL.map(score, pending), strict=True):
            if verdict is not None:
                row["reward"], row["judge_model"] = verdict
        write_rows(partial, rows)
        if any("reward" not in row for row in pending):
            time.sleep(5 * (attempt + 1))
    if any(row.get("reward") not in (0, 1) for row in rows):
        raise RuntimeError(f"Unresolved judgments in {partial}")
    partial.replace(path)
    print(f"DONE {dataset} {sum(row['reward'] for row in rows)}/{len(rows)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("sft", "frozen", "joint"), required=True)
    parser.add_argument("--step", type=int, required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument(
        "--execute", action="store_true", help="Generate and send answers to paid OpenRouter judges"
    )
    parser.add_argument(
        "--prepared", action="store_true", help="Use the local manifest from 'python -m data prepare'"
    )
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--judge-env", type=Path, required=True)
    parser.add_argument("--sft", default=SFT100K, help=f"Orbax step directory (default {SFT100K})")
    args = parser.parse_args()
    if args.arm == "sft":
        if args.step != 0 or args.checkpoint is not None:
            parser.error("SFT requires step zero and no RL checkpoint")
    elif args.step not in STEPS or args.checkpoint is None:
        parser.error("An RL arm requires its checkpoint at a scheduled step")

    if not args.execute:
        for ds in COUNTS:
            read_inputs(args.data, ds, prepared=args.prepared)
        print("Verified cohort and bank inputs. Use --execute to run paid judging.")
        return
    args.output.mkdir(parents=True, exist_ok=True)
    rt = load_runtime(resolve_sft(args.sft))
    if rt.jax.local_device_count() != 1 or rt.layer != 34:
        raise RuntimeError("Expected one visible GPU and retrieval layer 34")
    decoder, sha = load_arm(
        rt,
        SFT if args.arm == "sft" else ALL_LINEAR,
        args.checkpoint,
        step=args.step,
        frozen=args.arm == "frozen",
    )
    print(f"RESTORED {args.arm} step {args.step} checkpoint {sha or args.sft}", flush=True)
    score = make_scorer(args.judge_env)
    for dataset in COUNTS:
        evaluate_dataset(rt, args, decoder, sha, dataset, score)


if __name__ == "__main__":
    main()
