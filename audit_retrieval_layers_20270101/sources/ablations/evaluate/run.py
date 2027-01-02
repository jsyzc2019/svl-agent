"""Generate answers from native checkpoints with an exact, shared document bank."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import numpy as np
from benchmarks.common.protocol import temperature
from data.corpus.cohorts import cohort, documents


@dataclass
class Query:
    question: str
    ground_truth: str
    gold_doc_ids: list[int]
    prompt_tokens: np.ndarray


def select_corpus(corpus, queries, target_docs, chunks_per_doc):
    """Keep all supporting chunks, then fill the budget in original corpus order."""
    if target_docs is None:
        return corpus
    gold = sorted({doc for q in queries for doc in q.gold_doc_ids})
    positive = np.isin(corpus.doc_ids, gold)
    keep = np.flatnonzero(positive)
    remaining = max(0, target_docs * chunks_per_doc - len(keep))
    selected = np.concatenate([keep, np.flatnonzero(~positive)[:remaining]])
    from retrieval_layer.attention.bank import PrefixCorpus

    return PrefixCorpus(corpus.ids[selected], corpus.masks[selected], corpus.doc_ids[selected])


def queries_for(data, tok):
    result = []
    for q in data["queries"]:
        text = tok.apply_chat_template(
            [{"role": "user", "content": q["question"]}],
            add_generation_prompt=True,
            tokenize=False,
            enable_thinking=True,
        )
        ids = np.asarray(tok.encode(text, add_special_tokens=False), np.int32)
        gold = list(map(int, q["gold_doc_ids"]))
        if not gold or min(gold) < 0:
            raise ValueError("Expected supporting document IDs")
        result.append(Query(q["question"], str(q["ground_truth"]), gold, ids))
    return result


def restore(path, overlay):
    from train.rl.train import build_model
    import orbax.checkpoint as ocp
    from omegaconf import OmegaConf
    from retrieval_layer import get_model
    from utils.artifacts.checkpoint import load_inference_checkpoint, resolve_train_cfg
    import jax

    if overlay:
        model = build_model(
            argparse.Namespace(
                sft_ckpt=path,
                lora_rank=64,
                lora_alpha=32.0,
                encoder_lora_rank=64,
                encoder_lora_alpha=32.0,
            )
        )
        with np.load(overlay) as z:
            if not any(k.endswith("_b_proj") for k in z.files):
                raise ValueError("Missing LoRA weights")
            from train.rl.checkpoints import overlay_sources

            for k, source in overlay_sources(z.files).items():
                value = z[source]
                w = model.weights[k]
                if value.shape != w.shape:
                    raise ValueError(k)
                model.weights[k] = jax.device_put(value.astype(w.dtype), w.sharding)
            return model, int(z["step"])
    config, _, step = resolve_train_cfg(OmegaConf.create({"checkpoint_dir": path}))
    config.model.retrieval.approx_topk = False
    model = get_model(config.model, 1)
    root = path.rstrip("/").rsplit("/", 1)[0]
    with ocp.CheckpointManager(
        root if root.startswith("gs://") else str(Path(root).resolve()),
        ocp.PyTreeCheckpointer(),
        options=ocp.CheckpointManagerOptions(read_only=True, create=False),
    ) as mgr:
        load_inference_checkpoint(mgr, model, step=step)
    return model, 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ckpt", required=True)
    p.add_argument("--overlay", type=Path)
    p.add_argument("--cohort", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--retrieval-temperature", type=temperature, default=1.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--max-new", type=int, default=4096)
    p.add_argument(
        "--trace-tokens",
        type=int,
        default=0,
        help="Replay the first N answer tokens for gold mass",
    )
    p.add_argument(
        "--target-docs",
        type=int,
        help="Use prefix distractors plus cohort gold documents",
    )
    p.add_argument(
        "--teacher",
        action="store_true",
        help="Use the teacher_text field of each question for NLL and attention probes",
    )
    p.add_argument("--documents", type=Path)
    a = p.parse_args()
    if a.out.exists() or a.max_new <= 0 or not 0 <= a.trace_tokens <= a.max_new:
        p.error("Check output path or token limits")
    data = cohort(a.cohort)
    ds = data["dataset"]
    os.environ.update(
        RELAY_SOFTMAX_TEMP=str(a.retrieval_temperature),
        RELAY_APPROX_TOPK="0",
        RELAY_SKIP_SCORES_AUX="0",
    )
    from data.corpus.documents import DocumentsDataset
    from ablations.evaluate.native import Reader, teacher_probe
    from retrieval_layer.attention.bank import bank_reader, build_bank, collect_corpus, model_mesh
    from utils.runtime.text import split_thinking
    from utils.runtime.distributed import init_jax_distributed

    init_jax_distributed()
    model, step = restore(a.ckpt, a.overlay)
    tok = model.tokenizer
    mesh = model_mesh(model)
    cfg = model.cfg["main_model"]
    pool = cfg.get("retrieval_pool_search")
    dense = cfg.get("retrieval_attention_mode") == "dense"
    if a.teacher and a.trace_tokens:
        p.error("Choose either teacher forcing or generated-token telemetry")
    if int(mesh.shape["data"]) != 1:
        p.error("Set one visible device for single-question decoding")
    queries = queries_for(data, tok)
    docs = DocumentsDataset(
        tok,
        hf_name=ds,
        records=documents(data, a.documents),
        split="train",
        column="text",
        batch_size=64,
        chunk_size=256,
        max_chunks_per_doc=4,
    )
    corpus = select_corpus(collect_corpus(docs), queries, a.target_docs, 4)
    bank = build_bank(model, corpus, mesh)
    del corpus
    with bank_reader(model, mesh, lookup_chunk_size=None if pool or dense else 8192):
        reader = Reader(
            model,
            mesh,
            bank,
            seed=a.seed,
            max_new_tokens=a.max_new,
            trace_tokens=a.trace_tokens,
        )
        del bank
        if pool:
            from retrieval_layer.attention.variants import mean_pool_tokens

            w = reader.params
            k = w["main_model.retrieval_k"]
            pooled, valid = mean_pool_tokens(
                k.reshape(-1, 256, k.shape[-1]),
                w["main_model.retrieval_mask"].reshape(-1, 256),
                256,
            )
            w["main_model.retrieval_k_pool"] = pooled[:, 0]
            w["main_model.retrieval_pool_mask"] = valid[:, 0]
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x") as f:
            for i, q in enumerate(queries):
                if set(q.gold_doc_ids) - reader.doc_ids:
                    raise ValueError("Missing supporting document")
                if a.teacher:
                    metrics = teacher_probe(
                        reader,
                        q,
                        data["queries"][i]["teacher_text"],
                        dense,
                        a.retrieval_temperature,
                    )
                    print(
                        json.dumps(
                            dict(
                                dataset=ds,
                                question=q.question,
                                checkpoint=a.ckpt,
                                rl_step=step,
                                retrieval_temperature=a.retrieval_temperature,
                                slots=int(reader.retrieval_mask_np.sum()),
                                **metrics,
                            )
                        ),
                        file=f,
                        flush=True,
                    )
                    continue
                answer = reader.answer_batch([q], i)[0]
                mass = answer.gold_mass
                if a.trace_tokens and mass is None:
                    raise RuntimeError("Missing attention telemetry")
                print(
                    json.dumps(
                        dict(
                            dataset=ds,
                            question=q.question,
                            ground_truth=q.ground_truth,
                            generated=split_thinking(answer.generated)[1],
                            raw=answer.generated,
                            attn_mass_gold=mass,
                            slots=int(reader.retrieval_mask_np.sum()),
                            rl_step=step,
                            seed=a.seed,
                            retrieval_temperature=a.retrieval_temperature,
                            checkpoint=a.ckpt,
                            trace_tokens=a.trace_tokens,
                        ),
                        default=float,
                    ),
                    file=f,
                    flush=True,
                )


if __name__ == "__main__":
    main()
