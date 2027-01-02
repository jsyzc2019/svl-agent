# Data

The [Hugging Face collection](https://huggingface.co/collections/ragrawal36/retrieval-layers-6b31f5552edbba71149e3e41)
contains the checkpoints and data for all stages. The default loaders use
[pinned revisions](../utils/artifacts/hub.py). Run the examples from the
[repository root](../README.md#install).

| Stage | Inputs | Guide |
| --- | --- | --- |
| Document QA | JSONL with a `text` field per line | [Example corpus](../inference/examples/documents.jsonl) |
| SFT | Preprocessed QA shards | [Download](#sft-shards) |
| RL | Training questions, ordered documents and held-out question lists | [Multi-hop QA](#multi-hop-qa) |
| Multi-hop QA evaluation | Fixed queries and matching document banks | [Held-out cohorts](#held-out-cohorts) |
| BEAM-IE | [Conversations and extraction questions](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-beam) | [BEAM](../benchmarks/README.md#beam) |
| RULER | [SA1–SA3 plans and backgrounds](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-ruler) | [RULER](../benchmarks/README.md#ruler) |

## SFT shards

The [default mixture](../configs/dataset/sources/) reads four Hub datasets.

| Source | Training data |
| --- | --- |
| Science QA | [relay-lm-sft-scienceqa](https://huggingface.co/datasets/ragrawal36/relay-lm-sft-scienceqa) |
| Diverse QA | [relay-lm-sft-diverseqa](https://huggingface.co/datasets/ragrawal36/relay-lm-sft-diverseqa) |
| TriviaQA, HotpotQA, NQ, SQuAD and MS MARCO | [relay-lm-sft-misc-qa](https://huggingface.co/datasets/ragrawal36/relay-lm-sft-misc-qa) |
| Synthetic multi-hop QA | [relay-lm-sft-synthetic-multihop](https://huggingface.co/datasets/ragrawal36/relay-lm-sft-synthetic-multihop) |

The [SFT trainer](../train/sft/README.md) can stream them directly. For a
local copy, preview the download and then fetch the shards. The preview may
cache one sample shard per source.

```bash
uv run python -m data download --dataset qa_hard_neg_think_sft4b --plan
uv run python -m data download --dataset qa_hard_neg_think_sft4b
```

Set `GROUND_HF_PARQUET` to the resulting directory for offline training.
[packing.py](training/packing.py) applies the shared ReLay and RAG filters.
[qa.py](training/qa.py) streams examples with Grain and restores the data cursor.

## Multi-hop QA

[RL](../train/rl/README.md) loads [relay-lm-rl](https://huggingface.co/datasets/ragrawal36/relay-lm-rl)
automatically. Each benchmark has two configurations with a `train` split.
Keep each question set paired with its ordered documents so the support IDs resolve.

| Benchmark | Questions | Documents |
| --- | --- | --- |
| HotpotQA | `hotpotqa-qa` (1,000) | `hotpotqa-docs` (9,811) |
| MuSiQue | `musique-qa` (999) | `musique-docs` (11,656) |
| 2WikiMultihopQA | `2wikimultihopqa-qa` (1,000) | `2wikimultihopqa-docs` (6,119) |

```python
from datasets import load_dataset

questions = load_dataset("ragrawal36/relay-lm-rl", "hotpotqa-qa", split="train")
documents = load_dataset("ragrawal36/relay-lm-rl", "hotpotqa-docs", split="train")
```

For local training, set `HF_USERNAME` to the downloaded dataset directory or the
output of `data prepare`. A custom Hub owner can also supply the legacy
`msa-{benchmark}-{qa|docs}-with-ids` repositories.

### Rebuild the splits (optional)

Put one directory per dataset under `raw/`. Use `musique`, `hotpotqa` and `2wikimultihopqa`. Each file contains one JSON object per line.

| File | Required fields |
|---|---|
| `docs.jsonl` | `text` from the corresponding MSA document corpus, in source order |
| `qa.jsonl` | `question`, `answer`, `pos_doc` with supports separated by a newline, four vertical bars and a newline |
| `validation.jsonl` | `question`, `answer` and either `gold_texts`, `pos_doc_ids` or 2Wiki `context` and `supporting_facts` |
| `validation_docs.jsonl` | Ordered `text` rows when validation uses `pos_doc_ids` |

Keep the raw training rows in their original order. Supply SFT questions and prior evaluation questions in separate JSONL files with a `question` or `query` field. The seed below is illustrative.

```bash
uv run python -m data prepare --source raw --out inputs --seed 42 --exclude sft.jsonl previous.jsonl
export HF_USERNAME="$PWD/inputs"
```

The command builds six local train splits. Documents receive consecutive IDs after blank rows are removed. Identical supporting texts retain every matching ID. Missing training supports stop preparation. Held-out selection excludes normalized questions across all three training pools, SFT and prior evaluations. Each cohort gets a fixed augmented bank containing missing gold paragraphs. Review `inputs/manifest.json` and the source lists before claiming disjointness. Use `--prepared` with `ablations.trajectory.curve` to evaluate this new sample. The default checks pinned paper hashes.

## SFT reasoning and optional negatives

```bash
uv run python -m data generate --input source.jsonl --out generated.jsonl
uv run python -m data mine --input generated.jsonl --weights "$HF_CKPT_DIR" --out negatives
```

Generation runs Qwen3-4B locally in vLLM. ScienceQA and DiverseQA take `query`, `answer`, `pos_doc`, `neg_docs` and `neg_scores`. Multi-hop takes `question`, `answer` and `paragraphs` as an entity-to-text object or delimited text. Each batch uses the shared 4,096-token document budget, 1,024-token sequence filter and a second pass for answer equivalence. The combined five-dataset source uses the [prepared training artifact](../configs/dataset/sources/combined_hard_neg_sft4b.yaml). Override the relevant dataset source when training on new files.

Mining is optional for generated multi-hop rows. It reads `paragraphs`, deduplicates normalized texts and writes document and row IDs. Run on one accelerator host with enough space for a replicated BF16 bank. Qwen3-Embedding-0.6B scores candidates. Every supporting document is excluded before taking the requested negatives. This command leaves the default SFT recipe unchanged.

## Held-out cohorts

The [held-out set](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-multihop)
contains 256 questions per benchmark and the corresponding augmented document banks.
RL downloads only the question files for exclusion. The [evaluation command](../benchmarks/README.md#multi-hop-qa)
fetches both files for the requested benchmark via `--dataset`.
For a local copy of all three pairs, run

```bash
uv run hf download ragrawal36/relay-lm-eval-multihop --repo-type dataset --local-dir inputs
```

Use `inputs/cohorts/{dataset}_heldout256.json` with
`inputs/corpora/{dataset}_heldout256_docs.jsonl`. To use your own questions,
put one JSON file per benchmark in a separate directory and pass it to
`train.rl` with `--cohorts`. The dataset names are `musique`, `hotpotqa` and `2wikimultihopqa`. A minimal file looks like this.

```json
{
  "dataset": "hotpotqa",
  "queries": [
    {"question": "Which city hosts the archive?", "ground_truth": "Bath", "gold_doc_ids": [7, 11]}
  ]
}
```

Use the original held-out questions and matching document IDs for a reproduction. The example above illustrates the schema. The evaluation loader accepts the archived `answer` and `gold_ids` spellings. Pass an explicit `--documents` JSONL bank for augmented cohorts. Supply one object with fields `id` and `text` per line. The cohort loader checks declared file hashes and document counts. Keep these inputs outside version control.

The launcher excludes normalized held-out questions from RL training. Preserve the same inputs and order for both controls. Exclusion from RL alone cannot establish disjointness from SFT. The Hub snapshot preserves the question order and document IDs. Its metadata uses relative paths.

### Document order

[documents.py](corpus/documents.py) yields chunks, masks and document IDs.
[chunks.py](corpus/chunks.py) keeps every chunk for inference and chat. Multi-hop
QA uses up to four chunks per document. [cohorts.py](corpus/cohorts.py) checks
the question set and resolves its bank.
