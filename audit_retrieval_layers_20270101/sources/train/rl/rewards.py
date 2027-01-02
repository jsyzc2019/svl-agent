"""Binary answer judge shared by training and evaluation."""

import concurrent.futures
import os
import re
import time

import numpy as np
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utils.runtime.text import split_thinking

JUDGE_SYSTEM_PROMPT = """
You are an answer equivalence judge. Your task is to determine whether a generated answer covers the core factual point expressed in a ground truth answer.

The question is provided only for context to help you understand what is being asked — do not use it to independently evaluate correctness. The ground truth answer is the sole source of truth.

Rules:
- The ground truth answer is the divine truth. Judge solely based on whether the generated answer matches it.
- Focus only on whether the core information/claim in the ground truth is present in the generated answer.
- The generated answer may be more verbose, more concise, differently phrased, or written in a different style — this is fine as long as the core point is covered.
- Do NOT penalize for extra information in the generated answer.
- Do NOT require word-for-word matching.
- If the ground truth contains multiple points, the generated answer must cover all of them to be a match.
- If the generated answer contradicts or omits the core point of the ground truth, it is not a match.
"""

JUDGE_USER_TEMPLATE = """
Question (for context only):
{question}

Ground Truth:
{ground_truth}

Generated Answer:
{answer}

Does the generated answer cover the core point(s) of the ground truth? Output your final verdict in the tag below.
Use exactly one of:
<judgement>match</judgement>
<judgement>not match</judgement>
"""

JUDGEMENT_PATTERN = re.compile(r"<judgement>(.*?)</judgement>", re.IGNORECASE | re.DOTALL)


def judge_verdict(content):
    if not isinstance(content, str):
        raise ValueError("Missing judge verdict")
    tags = re.findall(r"<judgement>(.*?)</judgement>", content, re.I | re.S)
    verdict = (tags[-1] if tags else content).strip().lower()
    if verdict not in ("match", "not match"):
        raise ValueError("Malformed judge verdict")
    return float(verdict == "match")


def _parse_score(text: str) -> float:
    # LAST tag wins, not first: with thinking=True the judge sometimes writes a tentative
    # <judgement> while reasoning through a hypothetical ("if the answer were X, that would be
    # a match...") before landing on a different final verdict after </think>. `.search()` grabs
    # whichever comes first in the string, which silently picks up the hypothetical instead of
    # the real conclusion.
    matches = JUDGEMENT_PATTERN.findall(text)
    if matches:
        return 1.0 if matches[-1].strip().lower() == "match" else 0.0
    # Fallback: check for "not match" before "match" to avoid false positives
    lower = text.lower()
    if "not match" in lower:
        return 0.0
    if "match" in lower:
        return 1.0
    return 0.0


class OpenRouterLLMJudge:
    """OpenAI-compatible chat judge using the training prompt."""

    def __init__(
        self,
        model="openai/gpt-4o-mini",
        api_key=None,
        base_url="https://openrouter.ai/api/v1",
        temperature=0.6,
        top_p=0.95,
        max_tokens=1024,
        max_workers=16,
        max_retries=3,
        timeout=60.0,
        provider=None,
        pooled_fallback=None,
    ):
        api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError(
                "OpenRouterLLMJudge needs an API key: pass api_key=... or set "
                "OPENROUTER_API_KEY (e.g. in .env)."
            )
        self._pooled_fallback = pooled_fallback
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._model = model
        self._temperature = temperature
        self._top_p = top_p
        self._max_tokens = max_tokens
        self._max_workers = max_workers
        self._max_retries = max_retries
        self._provider = provider if provider is not None else {"sort": "throughput"}
        print(
            f"[openrouter_judge] ready, model={model} base_url={base_url} provider={self._provider}",
            flush=True,
        )

    def _score_one(self, question, ground_truth, generated_answer, *, validate=None, telemetry=None):
        # Tunix's micro-batch merge can wrap string metadata in a singleton
        # ndarray. Normalize it here at the API boundary; judge prompts must
        # always contain scalar text.
        def _text(value):
            # Do this once, rather than repeatedly indexing `[0]`: some array
            # implementations preserve a 0-D array wrapper after indexing, so
            # the old `while hasattr(shape, size)` loop never terminated.
            if hasattr(value, "shape") and hasattr(value, "size"):
                if value.size != 1:
                    raise ValueError(f"Judge field must be scalar, got shape {value.shape}")
                print(
                    f"[openrouter_judge] normalize field type={type(value).__name__} shape={value.shape}",
                    flush=True,
                )
                value = np.asarray(value).reshape(-1).item()
            return "" if value is None else str(value)

        question = _text(question)
        ground_truth = _text(ground_truth)
        answer = _text(generated_answer).strip() or "[Answer incomplete - max tokens reached]"
        user_prompt = JUDGE_USER_TEMPLATE.format(
            question=question, ground_truth=ground_truth.strip(), answer=answer
        )
        messages = [
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
        last_err = None
        for attempt in range(self._max_retries):
            try:
                payload = dict(
                    model=self._model,
                    messages=messages,
                    temperature=self._temperature,
                    top_p=self._top_p,
                    max_tokens=self._max_tokens,
                )
                if self._provider:
                    payload["provider"] = self._provider
                print(
                    f"[openrouter_judge] request begin attempt={attempt + 1}/{self._max_retries} "
                    f"prompt_chars={len(user_prompt)}",
                    flush=True,
                )
                _t0 = time.perf_counter()
                post = requests.post
                if self._pooled_fallback is not None:
                    payload.update(
                        models=[payload["model"], self._pooled_fallback],
                        reasoning={"effort": "low"},
                        provider={"sort": "latency"},
                        temperature=0.0,
                        max_tokens=512,
                    )
                    post = _SESSION.post
                response = post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json=payload,
                    timeout=self._timeout,
                )
                response.raise_for_status()
                print(
                    f"[timing] openrouter_judge_request_s={time.perf_counter() - _t0:.3f} "
                    f"status={response.status_code}",
                    flush=True,
                )
                body = response.json()
                text = body["choices"][0]["message"].get("content") or ""
                return (validate(body, text) if validate else _parse_score(text)), text
            except Exception as e:  # network/rate-limit/etc -- retry, then give up as 0.0
                last_err = e
                if telemetry is not None:
                    telemetry["errors"] += 1
                print(
                    f"[openrouter_judge] attempt {attempt + 1}/{self._max_retries} failed: {e}",
                    flush=True,
                )
        print(
            f"[openrouter_judge] giving up after {self._max_retries} attempts ({last_err})",
            flush=True,
        )
        return 0.0, ""

    def score(self, questions, ground_truths, generated_answers):
        """Returns list[float] in {0.0, 1.0}, len == len(questions). Requests run
        concurrently (I/O-bound HTTP calls) rather than one at a time."""
        _t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=self._max_workers) as pool:
            results = list(pool.map(self._score_one, questions, ground_truths, generated_answers))
        print(
            f"[timing] openrouter_judge_score: {time.perf_counter() - _t0:.3f}s "
            f"(n={len(questions)}, model={self._model})",
            flush=True,
        )
        return [r[0] for r in results]


def length_only_groups(raw, shaped, valid, group_size):
    """Count fully judged groups where length shaping alone creates a preference."""
    raw, shaped, valid = (np.asarray(x).reshape(-1, group_size) for x in (raw, shaped, valid))
    shaped_signal = valid.all(axis=1) & (np.ptp(shaped, axis=1) > 0)
    length_only = shaped_signal & (np.ptp(raw, axis=1) == 0)
    count, eligible = int(length_only.sum()), int(shaped_signal.sum())
    return dict(
        length_only_groups=count,
        shaped_signal_groups=eligible,
        length_only_share=count / eligible if eligible else None,
    )


def soft_overlong_penalty(lens, max_len, cache, weight=1.0):
    """Weighted DAPO Eq. 13; weight=1 preserves TRL's soft overlong punishment."""
    if not np.isfinite(weight) or weight < 0:
        raise ValueError("overlong weight must be finite and nonnegative")
    lens = np.asarray(lens, np.float32)
    return (
        weight
        * np.where(
            lens <= max_len - cache,
            0.0,
            np.where(lens <= max_len, (max_len - cache - lens) / cache, -1.0),
        )
    ).astype(np.float32)


_SESSION = requests.Session()
_SESSION.mount(
    "https://",
    HTTPAdapter(
        pool_connections=4,
        pool_maxsize=128,
        max_retries=Retry(total=3, connect=3, read=0, backoff_factor=0.2),
    ),
)
JUDGE_POOL = concurrent.futures.ThreadPoolExecutor(
    max_workers=32
)  # persistent: threads/connections survive steps


def judge_rewards(judge, questions, answers, texts, workers, skip=None, rounds=4, models=None):
    """Return rewards, validity, and routing telemetry. Skip known empty answers."""
    stripped = [split_thinking(t)[1] for t in texts]
    n = len(texts)
    skip = np.zeros(n, bool) if skip is None else skip
    rew = np.zeros(n, np.float32)
    valid = skip.copy()

    tallies = [{"errors": 0, "fallbacks": 0} for _ in range(n)]

    def one(i):
        if models is None:
            return judge._score_one(questions[i], answers[i], stripped[i])

        def validate(body, content):
            if body.get("error") or body["choices"][0].get("error"):
                raise ValueError("OpenRouter returned an error in a successful HTTP response")
            model = body.get("model", "")
            primary, fallback = models
            if model != primary and not model.startswith(primary + "-"):
                if not (model == fallback or model.startswith(fallback + "-")):
                    raise ValueError(f"Unexpected OpenRouter response model: {model!r}")
                tallies[i]["fallbacks"] += 1
            return judge_verdict(content)

        return judge._score_one(
            questions[i],
            answers[i],
            stripped[i],
            validate=validate,
            telemetry=tallies[i],
        )

    for rnd in range(rounds):
        todo = [i for i in range(n) if not valid[i]]
        if not todo:
            break
        if rnd:
            print(
                f"[judge] round {rnd + 1}: re-judging {len(todo)} failed rows",
                flush=True,
            )
            time.sleep(10 * rnd)
        for i, r in zip(todo, JUDGE_POOL.map(one, todo)):
            if r[1]:
                rew[i], valid[i] = r[0], True
    submitted = int((~skip).sum())
    errors = sum(x["errors"] > 0 for x in tallies)
    fallbacks = sum(x["fallbacks"] > 0 for x in tallies)
    unscored = int((~valid).sum())
    stats = dict(
        judge_submitted=submitted,
        judge_error_rows=errors,
        judge_fallback_rows=fallbacks,
        judge_error_attempts=sum(x["errors"] for x in tallies),
        judge_unscored=unscored,
        judge_error_rate=errors / max(submitted, 1),
        judge_fallback_rate=fallbacks / max(submitted, 1),
        judge_unscored_rate=unscored / max(submitted, 1),
        empty_final_answer_rate=float(skip.mean()),
    )
    return rew, valid, stats
