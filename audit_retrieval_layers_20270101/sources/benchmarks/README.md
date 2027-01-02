# Benchmarks

Run `uv sync` from the repository root. ReLay benchmarks use the
[RL300 model](../inference/README.md) by default. The model and all three
evaluation datasets are public. Pass `--export /path/to/export`
for a local model. SFT evaluations require a [converted SFT export](../inference/README.md#convert-training-checkpoints). Choose a fresh output path
for every checkpoint, seed and retrieval setting.

| Task | Input | GPUs per reader |
| --- | --- | --- |
| [Multi-hop QA](#multi-hop-qa) | [Cohort and corpus](../data/README.md#held-out-cohorts) | 1 by default, optional `--tp` |
| [BEAM](#beam) | [BEAM-IE conversations](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-beam) | 4 for the paper protocol |
| [RULER](#ruler) | [SA1–SA3 evaluation plans](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-ruler) | 1 by default, optional `--tp` |

See [baselines](../baselines/README.md) for comparison methods.

## Multi-hop QA

Choose `hotpotqa`, `musique` or `2wikimultihopqa`. The runner fetches 256 questions
and the matching bank. To supply local files, replace `--dataset hotpotqa` with
`--cohort PATH --documents PATH`. Add `--tp 2` to shard the reader and bank across two GPUs.
Tracing and audits require a single worker.

```bash
uv run python -m benchmarks.multihop --dataset hotpotqa \
  --retrieval cagra --seed 1 --retrieval-temperature 0.75 --out outputs/hp-cagra.jsonl
uv run python -m benchmarks.judge outputs/hp-cagra.jsonl --out outputs/hp-graded.jsonl
```

Grading previews the request count. Set `ANTHROPIC_API_KEY` and add `--execute` to send the question, reference and extracted answer to the paid SimpleQA judge. The last valid A/B/C verdict determines correctness. Unresolved requests stop grading. Completed labels are cached next to the output. The same command accepts BEAM cell JSON. Availability of the historical judge model must be confirmed independently.

<details>
<summary>Temperature, attention traces and CAGRA checks</summary>

Repeat for each dataset with the same question order. For the temperature study use 1, 0.75, 0.5 and 0.25. For the search comparison use `--retrieval exact` and `--retrieval cagra` at a matched temperature. Both paths use the same temperature-aware read after candidate selection. Use `--trace` on a separate run to measure supporting-document mass on the decode steps. Tracing requires one eager in-process worker and integer document IDs. It suppresses end-to-end timings because the extra scoring changes the measured latency.

Add `--audit` to a CAGRA run at T=0.5 to sample 64 decode steps from the first eight questions. The [audit](multihop/trace.py) uses the live block, the original BF16 bank and these queries to estimate recall, retained attention mass and CUDA graph replay time. It saves the sampled tensors and audit JSON alongside the answers. This diagnostic needs additional GPU memory for the FP32 reference. Confirm the query sampling seed and engine version before comparing a particular archived number.

</details>

## BEAM

Prepare the public 1M stage in a fresh directory. Then set `CID` to a conversation ID in the generated
manifest. The 1M run has two extraction questions per conversation and
rebuilds the bank for each request.

```bash
uv run python -m benchmarks.beam.prepare --stage inputs/beam
uv run python -m benchmarks.beam --arm relay_rl300 --stage inputs/beam \
  --conversation "$CID" --output outputs/beam-cell.json
```

Use `--length 128k`, `256k`, `512k` or `1m` to download a single split.
The independent 128K archive has 39 questions across 20 conversations.
Each larger split has 70 questions across 35 conversations. The 256K and 512K
subsets retain annotated supports and add other turns in a fixed hash order.
Use `--nested` to stage both subsets alongside 1M.

To rebuild from upstream BEAM, pass `--from-source` with optional `--nested`.
To import a local 128K JSONL archive, use `--archive-128k PATH` in a fresh stage.
Each row needs `conversation_id`, `idx`, `context`, `question` and `ground_truth`.

For continuous chat with a persistent bank, use [ReLay Harness](../relay_harness/README.md). This benchmark evaluates independent questions.

Use `--smoke` for the short generation check.

## RULER

Select `niah_single_1`, `niah_single_2` or `niah_single_3` and a length in tokens.
The runner downloads one plan and its shared background, verifies the token
checksum and inserts the needle as its own chunk. Use a separate output
directory for each task, length and checkpoint.

```bash
uv run python -m benchmarks.ruler encode --task niah_single_1 --length 8192 \
  --out outputs/ruler --example 0
uv run python -m benchmarks.ruler predict --task niah_single_1 --length 8192 \
  --out outputs/ruler --example 0 --retrieval-temperature 0.5
```

Use example indices 0–63 through 1M (1,000,000 tokens) and 0–31 from 2M to
32M. Run `uv run python -m benchmarks.ruler encode --help` for exact lengths.
The release includes **1,824 archived examples** across 12 lengths.
The **192 examples at 16K were regenerated** and carry `origin=regenerated`.
Their scores may differ from the original experiment.

The driver saves a full bank per example. Check available GPU memory, host
memory and disk space before using the longest lengths.

<details>
<summary>Scoring and optional upstream JSONL</summary>

The default scorer checks for the single reference in the prediction, ignoring
case. Use `adjusted_score_percent` to count generation-limit responses as
incorrect. To use the official scorer, pass `--ruler PATH` pointing to a
[NVIDIA/RULER](https://github.com/NVIDIA/RULER) checkout.

To generate a separate control, preview `uv run python -m benchmarks.ruler.prepare --ruler "$RULER" --task niah_single_1 --length 8192 --out inputs/sa1`.
Add `--execute` to generate the data. Replace `--task … --length …` in both
commands above with `--data "$TASK" --ruler "$RULER"`, where `TASK` is the
generated JSONL. This control chunks the original text with a 196-token
stride. The published plans use non-overlapping 256-token chunks and a
separate padded needle.

</details>
