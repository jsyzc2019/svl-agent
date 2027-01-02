"""Answer questions over a local JSONL corpus using ReLay-LM and custom vLLM."""

import argparse
import json
from contextlib import closing
from pathlib import Path

from utils.artifacts.hub import RL300

from .serving.model import ReLayLM


def read_documents(path):
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{number}: {exc.msg}") from exc
            if not isinstance(row, dict) or not isinstance(row.get("text"), str) or not row["text"].strip():
                raise ValueError(f"{path}:{number}: expected an object with a nonempty 'text' string")
            yield row["text"]


def main():
    parser = argparse.ArgumentParser(prog="python -m inference", description=__doc__)
    parser.add_argument("--export", default=RL300, help=f"Local export directory (default {RL300})")
    parser.add_argument(
        "--documents", type=Path, required=True, help="JSONL with one text field per document"
    )
    parser.add_argument("--question", action="append", required=True, help="Repeat for independent queries")
    parser.add_argument("--retrieval", choices=["exact", "cagra"], default="exact")
    parser.add_argument(
        "--tp",
        "--tensor-parallel-size",
        dest="tensor_parallel_size",
        type=int,
        default=1,
        help="Number of GPUs sharing the reader and document bank (default 1)",
    )
    parser.add_argument("--retrieval-temperature", type=float, default=0.75)
    parser.add_argument("--max-new-tokens", type=int, default=4096)
    parser.add_argument("--temperature", type=float, default=0.6, help="Generation temperature")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if args.max_new_tokens < 1 or any(not q.strip() for q in args.question):
        parser.error("Use a positive output budget and nonempty questions")
    try:
        model = ReLayLM.from_pretrained(
            args.export,
            retrieval=args.retrieval,
            retrieval_temperature=args.retrieval_temperature,
            tensor_parallel_size=args.tensor_parallel_size,
        )
        with closing(model):
            model.index(read_documents(args.documents))
            for question in args.question:
                print(
                    model.generate(
                        question,
                        max_new_tokens=args.max_new_tokens,
                        temperature=args.temperature,
                        seed=args.seed,
                    ),
                    flush=True,
                )
    except (FileNotFoundError, ValueError) as exc:
        parser.error(str(exc))
    except ModuleNotFoundError as exc:
        parser.error(f"{exc}. Run uv sync from the repository root.")


if __name__ == "__main__":
    main()
