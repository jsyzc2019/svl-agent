"""Grade QA JSONL or a BEAM cell. Preview by default. --execute sends requests to Anthropic."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time

import requests

MODEL = "claude-sonnet-5-5"
FORMAT_INSTRUCTION = "\n\nOutput format override: Put your final grade in HTML-style tags: <judgement>A</judgement>, <judgement>B</judgement>, or <judgement>C</judgement>. The last complete judgement tag pair must contain only your final A, B, or C label. These output-format instructions replace the request above to output a bare letter; all grading criteria remain unchanged."


def parse_last_label(text):
    matches = list(re.finditer(r"<judgement>(.*?)</judgement>", text, re.DOTALL))
    label = matches[-1].group(1).strip() if matches else ""
    return label, label in ("A", "B", "C")


def template():
    prompts = Path(__file__).parent / "prompts"
    text = (prompts / "simpleqa.txt").read_text().strip()
    if (
        hashlib.sha256(text.encode()).hexdigest()
        != json.loads((prompts / "simpleqa.source.json").read_text())["prompt_sha256"]
    ):
        raise ValueError("Unexpected SimpleQA template")
    return text


def messages(row, prompt):
    answer = (
        row.get("generated_answer", row.get("generated")) or ""
    ).strip() or "[Answer incomplete - max tokens reached]"
    return [
        dict(
            role="user",
            content=prompt.format(
                question=row["question"], target=str(row["ground_truth"]).strip(), predicted_answer=answer
            )
            + FORMAT_INSTRUCTION,
        )
    ]


def grade(batch):
    for attempt in range(12):
        if attempt:
            time.sleep(min(30, 2 ** (attempt - 1)))
        try:
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                json=dict(
                    model=MODEL,
                    messages=batch,
                    max_tokens=1024 if not attempt else 2048,
                    output_config={"effort": "low"},
                ),
                timeout=120,
            )
        except (requests.Timeout, requests.ConnectionError):
            continue
        if r.status_code in (429, 500, 502, 503, 504, 529):
            continue
        r.raise_for_status()
        body = r.json()
        label, ok = parse_last_label("".join(b.get("text", "") for b in body["content"]))
        if ok:
            return label
        if body.get("stop_reason") == "refusal":
            break
    raise RuntimeError("Unresolved grade. Completed rows are cached.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    rows = (
        [json.loads(x) for x in a.source.read_text().splitlines()]
        if a.source.suffix == ".jsonl"
        else json.loads(a.source.read_text())["rows"]
    )
    prompt = template()
    batches = [messages(r, prompt) for r in rows]
    if not batches or a.out.exists():
        p.error("Use nonempty input and a fresh output path")
    print(len(rows), "questions,", MODEL, "with up to 12 attempts per question")
    if not a.execute:
        return
    cache = a.out.parent / ".grades"
    cache.mkdir(parents=True, exist_ok=True)
    for row, batch in zip(rows, batches, strict=True):
        key = hashlib.sha256(json.dumps([MODEL, "low", batch], sort_keys=True).encode()).hexdigest()
        path = cache / key
        if not path.exists():
            path.write_text(grade(batch))
        label = path.read_text()
        if label not in ("A", "B", "C"):
            raise ValueError("Invalid cached grade")
        row.update(judge=MODEL, label=label, correct=int(label == "A"))
    with a.out.open("x") as f:
        for row in rows:
            print(json.dumps(row), file=f)
    print("Accuracy", sum(r["correct"] for r in rows) / len(rows))


if __name__ == "__main__":
    main()
