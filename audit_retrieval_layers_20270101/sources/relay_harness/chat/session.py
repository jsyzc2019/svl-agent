"""Qwen3 chat with a live window and an append-only retrieval bank."""

from __future__ import annotations

from math import isfinite
from pathlib import Path
from uuid import uuid4

from utils.artifacts.hub import RL300, resolve_export

SYSTEM_PROMPT = "You are a helpful assistant."


class PromptError(ValueError):
    """Invalid input that can be corrected without resetting the conversation."""


class ReLayHarness:
    """One conversation on one dedicated reader. Call reset() to start over."""

    @classmethod
    def from_pretrained(
        cls,
        export_dir: str | Path = RL300,
        *,
        system_prompt: str = SYSTEM_PROMPT,
        window_tokens: int = 32768,
        tensor_parallel_size: int = 1,
    ) -> ReLayHarness:
        """Load the joint RL300 export with the ReLay vLLM plugin."""
        from .vllm_backend import LiveReader

        LiveReader.validate_window(window_tokens, tensor_parallel_size)
        return cls(
            LiveReader(resolve_export(export_dir), tensor_parallel_size=tensor_parallel_size),
            system_prompt=system_prompt,
            window_tokens=window_tokens,
        )

    def __init__(self, reader, *, system_prompt=SYSTEM_PROMPT, window_tokens=32768):
        if not reader.min_bank_slots <= window_tokens <= reader.max_model_len:
            raise ValueError("window_tokens must fit the model context")
        self._reader = reader
        self.window_tokens = window_tokens
        self._system = self._encode(f"<|im_start|>system\n{system_prompt}<|im_end|>\n")
        self._user = self._encode("<|im_start|>user\n")
        self._assistant = self._encode("<|im_start|>assistant\n<think>\n\n</think>\n\n")
        self._end = self._encode("<|im_end|>\n")
        self.reset()

    def _encode(self, text):
        return self._reader.tokenizer.encode(text, add_special_tokens=False)

    def close(self):
        """Release the encoder, reader and worker processes."""
        if self._reader is not None:
            self._ready = False
            self._reader.close()
            self._reader = None

    def reset(self) -> None:
        """Forget both the current messages and all encoded windows."""
        self._ready = False
        self._reader.clear()
        self.bank_slots = 0
        self._new_window()
        self._ready = True

    def _new_window(self):
        # Cached hidden states depend on the bank, even for identical prompts.
        self._salt = uuid4().hex
        self._prefix = list(self._system)
        self._documents = []
        self.live_tokens = 0

    def _archive(self):
        self.bank_slots = self._reader.append(self._documents)
        self._new_window()

    def _record(self, role, header, ids):
        text = self._reader.tokenizer.decode(ids, skip_special_tokens=False)
        self._documents.append(f"{role}: {text}")
        self.live_tokens += len(ids)
        self._prefix.extend(header)
        self._prefix.extend(ids)
        self._prefix.extend(self._end)
        if self.live_tokens >= self.window_tokens:
            self._archive()
        return text

    def ask(
        self, question: str, *, max_new_tokens: int = 4096, temperature: float = 0.6, seed: int | None = None
    ) -> str:
        """Generate a reply and keep its actual token IDs in the conversation."""
        if not self._ready:
            raise RuntimeError("The last turn failed. Call reset() before continuing.")
        if (
            not isinstance(question, str)
            or not question.strip()
            or max_new_tokens <= 0
            or not isfinite(temperature)
            or temperature < 0
        ):
            raise PromptError("Expected a question, positive output budget and nonnegative temperature")
        user_ids = self._encode(question)
        reserve = len(self._user) + len(user_ids) + len(self._end) + len(self._assistant) + max_new_tokens
        if len(self._system) + reserve > self._reader.max_model_len:
            raise PromptError("Question and reply budget exceed the reader context")

        # If the user message itself closes the window, the reader only
        # receives the new window, so no early archive is necessary.
        archive_early = (
            self.live_tokens + len(user_ids) < self.window_tokens
            and len(self._prefix) + reserve > self._reader.max_model_len
        )
        if archive_early and self.bank_slots + self.live_tokens < self._reader.min_bank_slots:
            raise PromptError(
                "Too little history for a first index. Shorten the question or reduce max_new_tokens."
            )

        # A failed index build can leave the worker between banks. Prevent
        # further decoding against ambiguous state until an explicit reset.
        self._ready = False
        if archive_early:
            self._archive()
        self._record("user", self._user, user_ids)
        answer = self._reader.generate(
            self._prefix + self._assistant,
            cache_salt=self._salt,
            max_tokens=max_new_tokens,
            temperature=temperature,
            seed=seed,
        )
        # vLLM may return the stop token. ChatML inserts its own terminator.
        if answer and answer[-1] == self._reader.tokenizer.eos_token_id:
            answer = answer[:-1]
        text = self._record("assistant", self._assistant, answer)
        self._ready = True
        return text
