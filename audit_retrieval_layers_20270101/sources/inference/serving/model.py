"""Question answering over a static document bank on one or more GPUs."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from utils.artifacts.hub import RL300, resolve_export

from .validation import check_export, validate_retrieval

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase

    from .runtime import RelayVLLM


def _documents(texts: Iterable[str]):
    if isinstance(texts, (str, bytes)):
        raise TypeError("Pass an iterable of documents, e.g. [text]")
    for number, text in enumerate(texts, 1):
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Document {number} must be a nonempty string")
        yield text


@dataclass
class ReLayLM:
    """Load one RL300 export, index once, and ask independent questions."""

    export_dir: Path
    tokenizer: PreTrainedTokenizerBase
    retrieval: str
    retrieval_temperature: float
    tensor_parallel_size: int = 1
    engine: RelayVLLM | None = field(init=False, default=None)

    @classmethod
    def from_pretrained(
        cls,
        export_dir: str | Path = RL300,
        *,
        retrieval: str = "exact",
        retrieval_temperature: float = 0.75,
        tensor_parallel_size: int = 1,
    ) -> ReLayLM:
        """Resolve the export and load its tokenizer. The engine starts in index()."""
        validate_retrieval(retrieval, retrieval_temperature, tensor_parallel_size=tensor_parallel_size)
        path = resolve_export(export_dir)
        check_export(path)
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(path / "model")
        return cls(path, tokenizer, retrieval, retrieval_temperature, tensor_parallel_size)

    def index(self, documents: Iterable[str]) -> None:
        """Encode every document in 256-token chunks, then start the custom vLLM engine."""
        if self.engine is not None:
            raise RuntimeError("The reader already has a bank. Use a fresh process to change documents.")
        from data.corpus.chunks import chunk_docs

        ids, masks, _, _ = chunk_docs(self.tokenizer, _documents(documents), max_chunks=None)
        validate_retrieval(
            self.retrieval,
            self.retrieval_temperature,
            int(masks.sum()),
            tensor_parallel_size=self.tensor_parallel_size,
        )

        from .bank_builder import TrainedBankEncoder
        from .runtime import RelayVLLM

        encoder = TrainedBankEncoder(self.export_dir, docs_per_batch=min(64, len(ids)), compile=False)
        try:
            bank = encoder.encode_docs(ids, masks)
        finally:
            encoder.close()
        self.engine = RelayVLLM.from_bank(
            self.export_dir,
            bank=bank,
            retrieval=self.retrieval,
            retrieval_temperature=self.retrieval_temperature,
            tensor_parallel_size=self.tensor_parallel_size,
        )

    def close(self) -> None:
        """Release the reader after the final query."""
        if self.engine is not None:
            self.engine.close()
            self.engine = None

    def generate(
        self,
        question: str,
        *,
        max_new_tokens: int = 4096,
        temperature: float = 0.6,
        seed: int | None = None,
    ) -> str:
        """Return the raw generated text, including any reasoning tags."""
        if self.engine is None:
            raise RuntimeError("Call index(documents) before generate()")
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Expected a nonempty question")
        prompt = self.engine.chat_prompt_ids(question, enable_thinking=True)
        if max_new_tokens < 1 or len(prompt) + max_new_tokens > self.engine.max_model_len:
            raise ValueError(
                f"Prompt uses {len(prompt)} tokens. Choose a positive max_new_tokens "
                f"that fits the {self.engine.max_model_len}-token context."
            )
        return self.engine.generate(
            prompt, max_new_tokens=max_new_tokens, temperature=temperature, seed=seed
        )["text"]
