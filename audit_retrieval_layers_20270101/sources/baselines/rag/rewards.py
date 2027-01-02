"""DAPO reward semantics and historical pooled OpenRouter judging for vanilla RAG."""

import concurrent.futures
import os
import time

import numpy as np
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from train.rl.rewards import JUDGE_SYSTEM_PROMPT, JUDGE_USER_TEMPLATE, _parse_score

SESSION = requests.Session()
SESSION.mount(
    "https://",
    HTTPAdapter(
        pool_connections=4,
        pool_maxsize=128,
        max_retries=Retry(total=3, connect=3, read=0, backoff_factor=0.2),
    ),
)


def advantages(rewards, group):
    r = np.asarray(rewards, dtype=np.float32).reshape(-1, group)
    return ((r - r.mean(1, keepdims=True)) / (r.std(1, ddof=1, keepdims=True) + 1e-4)).reshape(-1)


def penalty(lengths):
    return -0.2 * np.clip((np.asarray(lengths, dtype=np.float32) - 640) / 384, 0, 1)


def judge_rows(rows):
    # Same thinking extraction as historical corpus-DAPO. Empty final answers earn zero.
    from utils.runtime.text import split_thinking

    def one(item):
        q, ans, text = item
        if not text:
            return dict(score=0.0, empty=True)
        payload = dict(
            model="openai/gpt-oss-safeguard-20b",
            models=["openai/gpt-oss-safeguard-20b", "anthropic/claude-sonnet-5"],
            messages=[
                dict(role="system", content=JUDGE_SYSTEM_PROMPT),
                dict(
                    role="user", content=JUDGE_USER_TEMPLATE.format(question=q, ground_truth=ans, answer=text)
                ),
            ],
            temperature=0.0,
            top_p=0.95,
            max_tokens=512,
            reasoning=dict(effort="low"),
            provider=dict(sort="latency"),
        )
        for attempt in range(16):
            try:
                r = SESSION.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]},
                    json=payload,
                    timeout=10,
                )
                r.raise_for_status()
                b = r.json()
                v = b["choices"][0]["message"].get("content") or ""
                if not v:
                    raise ValueError("empty judgment")
                return dict(score=_parse_score(v), text=v, model=b.get("model"), id=b.get("id"))
            except Exception as e:
                if attempt == 15:
                    raise RuntimeError("Unresolved reward judgment; update must not proceed") from e
                time.sleep(min(30, 2 + attempt))

    # Deduplicate identical (question, ground_truth, extracted_answer) triples before calling
    # the deterministic (temperature=0) judge — avoids 2-4x redundant HTTP latency & API cost.
    keys = [(r["question"], r["answer"], split_thinking(r["text"])[1].strip()) for r in rows]
    uniq = list(dict.fromkeys(keys))
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as pool:
        by_key = dict(zip(uniq, pool.map(one, uniq)))
    return [dict(by_key[k]) for k in keys]
