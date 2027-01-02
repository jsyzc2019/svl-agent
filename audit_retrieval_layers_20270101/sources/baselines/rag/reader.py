"""Fixed Qwen3 retrieval and the reader prompt shared by RAG training and evaluation."""

import time

from utils.runtime.text import split_thinking
from benchmarks.common.protocol import GEN

EMBED = "Qwen/Qwen3-Embedding-0.6B"
SYSTEM_PROMPT = (
    "You are a helpful research assistant. Answer questions based on the "
    "provided context documents."
)


def build_rag_prompt(query, docs):
    if not docs:
        return f"Question: {query.strip()}\n\nAnswer:"
    block = "".join(f"[Document:]\n{d.strip()}\n\n" for d in docs)
    return (
        f"You have been provided with {len(docs)} relevant document(s) retrieved to "
        f"help answer the question below.\n\n---\n\n{block.strip()}\n\n---\n\n"
        f"Question: {query.strip()}\n\nAnswer:"
    )


def chat_prompt(tokenizer, user):
    return tokenizer.apply_chat_template(
        [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=True,
    )


class Embedder:
    """Qwen3-Embedding-0.6B: left pad, last-token pool, L2 norm (the JAX encoder's recipe)."""

    def __init__(self, device="cuda"):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch, self.device = torch, device
        self.tok = AutoTokenizer.from_pretrained(EMBED, padding_side="left")
        self.model = AutoModel.from_pretrained(EMBED, dtype=torch.bfloat16).to(device).eval()

    def __call__(self, texts, max_len, bs=256):
        import numpy as np

        torch = self.torch
        order = np.argsort([-len(t) for t in texts])
        out = np.zeros((len(texts), self.model.config.hidden_size), dtype=np.float32)
        with torch.no_grad():
            for s in range(0, len(texts), bs):
                idx = order[s : s + bs]
                b = self.tok(
                    [texts[i] for i in idx],
                    padding=True,
                    truncation=True,
                    max_length=max_len,
                    return_tensors="pt",
                ).to(self.device)
                h = self.model(**b).last_hidden_state[:, -1]
                out[idx] = torch.nn.functional.normalize(h.float(), dim=-1).cpu().numpy()
        return out

    def embed_query_gpu(self, text):
        """One query -> L2-normalised fp32 vector, left on the GPU (timed online path)."""
        torch = self.torch
        b = self.tok([text], padding=True, truncation=True, max_length=128, return_tensors="pt").to(
            self.device
        )
        with torch.no_grad():
            h = self.model(**b).last_hidden_state[:, -1]
        return torch.nn.functional.normalize(h.float(), dim=-1)[0]


def chunks(docs, tokenizer):
    texts, ids = [], []
    for i, doc in enumerate(docs):
        if doc["id"] != i:
            raise ValueError("Expected ordered integer document IDs")
        tokens = tokenizer(doc["text"] + (tokenizer.eos_token or "<|im_end|>"), truncation=False)["input_ids"]
        for start in range(0, min(1024, len(tokens)), 256):
            texts.append(tokenizer.decode(tokens[start : start + 256], skip_special_tokens=True))
            ids.append(i)
    return texts, ids


class Reader:
    def __init__(self, reader, docs):
        import torch
        from transformers import AutoTokenizer
        from vllm import LLM, SamplingParams

        self.torch, self.SamplingParams = torch, SamplingParams
        self.tok = AutoTokenizer.from_pretrained(reader)
        self.embedder = Embedder()
        texts, ids = chunks(docs, self.tok)
        self.corpus = dict(texts=texts, doc_ids=ids)
        self.doc_emb = torch.tensor(self.embedder(texts, 256), device="cuda")
        self.llm = LLM(
            reader,
            tensor_parallel_size=1,
            dtype="bfloat16",
            max_model_len=12288,
            gpu_memory_utilization=0.80,
            enable_prefix_caching=False,
            seed=1,
            max_num_seqs=1,
        )
        self.engine = self.llm.llm_engine
        warm = chat_prompt(self.tok, build_rag_prompt("warmup question?", texts[:10]))
        for _ in range(3):
            self.llm.generate([warm], SamplingParams(max_tokens=64, temperature=0.6), use_tqdm=False)
        for _ in range(3):
            self.retrieve("warmup question?", 10)
        torch.cuda.synchronize()

    def retrieve(self, question, k):
        torch = self.torch
        t0 = time.perf_counter()
        qv = self.embedder.embed_query_gpu(question)
        torch.cuda.synchronize()
        t1 = time.perf_counter()
        scores = self.doc_emb @ qv
        top = torch.topk(scores, 200).indices.cpu().numpy()  # synchronises
        t2 = time.perf_counter()
        return top, t1 - t0, t2 - t1

    def answer(self, qi, q, k, seed_i):
        ranking, embed_s, rank_s = self.retrieve(q["question"], k)
        t0 = time.perf_counter()
        docs = [self.corpus["texts"][c] for c in ranking[:k]]
        prompt = chat_prompt(self.tok, build_rag_prompt(q["question"], docs))
        prompt_build_s = time.perf_counter() - t0
        sp = self.SamplingParams(seed=seed_i, **GEN)
        rid = f"q{qi}-{seed_i}"
        t_add = time.perf_counter()
        self.engine.add_request(rid, prompt, sp)
        t_first, final = None, None
        while self.engine.has_unfinished_requests():
            for o in self.engine.step():
                if o.request_id != rid:
                    continue
                if t_first is None and len(o.outputs[0].token_ids) >= 1:
                    t_first = time.perf_counter()
                if o.finished:
                    final = o
                    t_last = time.perf_counter()
        comp = final.outputs[0]
        n = len(comp.token_ids)
        t_first = t_first if t_first is not None else t_last
        gold = {int(self.corpus["doc_ids"][c]) for c in ranking[:k]}
        g = set(q["gold_doc_ids"])
        thinking, ans = split_thinking(comp.text)
        decode_s = t_last - t_first
        return dict(
            question=q["question"],
            ground_truth=q["ground_truth"],
            generated_answer=ans,
            raw_output=comp.text,
            selected_chunk_indices=[int(c) for c in ranking[:k]],
            selected_doc_ids=[int(self.corpus["doc_ids"][c]) for c in ranking[:k]],
            any_gold=bool(g & gold),
            all_golds=bool(g <= gold),
            query_embed_s=embed_s,
            rank_s=rank_s,
            per_query_retrieval_s=embed_s + rank_s,
            prompt_build_s=prompt_build_s,
            prefill_s=t_first - t_add,
            decode_s=decode_s,
            decode_s_effective=decode_s,
            end_to_end_s=t_last - t_add,
            per_query_serving_s=embed_s + rank_s + (t_first - t_add) + decode_s,
            online_total_s=embed_s + rank_s + prompt_build_s + (t_last - t_add),
            n_gen_tokens=n,
            eos_ratio=n / (GEN["max_tokens"] - 1),
            per_token_decode_s=decode_s / max(n - 1, 1),
            decode_s_fixed_length_equiv=decode_s / max(n - 1, 1) * (GEN["max_tokens"] - 1),
            prompt_tokens=len(final.prompt_token_ids),
            finish_reason=comp.finish_reason,
        )
