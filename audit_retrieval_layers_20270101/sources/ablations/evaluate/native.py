"""Native JAX generation, teacher forcing and retrieval measurements."""

import os
from dataclasses import dataclass

import numpy as np

from retrieval_layer.attention.bank import reader_params, place_bank, put_global


def dense_mass(layers, valid, positive, active, start, temperature):
    """Compute Z_gold / Z over all valid slots, including the tail beyond the displayed top-k."""
    import math

    import jax.numpy as jnp

    from train.sft.loss import access_lse

    valid = jnp.asarray(valid).reshape(-1).astype(bool)
    pos = jnp.asarray(positive).astype(bool) & valid[None, :]
    active = jnp.asarray(active)
    count = active.sum(axis=1)
    if not layers or np.any(np.asarray(count) == 0):
        raise ValueError("No active answer tokens or retrieval layers")
    out = []
    for q, k in layers:
        q = q[:, start : start + active.shape[1]]
        total, gold = access_lse(q, k, valid, pos, q.shape[-1] ** 0.5, temperature, math.gcd(len(k), 4096))
        out.append((jnp.exp(gold - total).mean(-1) * active).sum(1) / count)
    return np.asarray(jnp.mean(jnp.stack(out), axis=0))


def teacher_probe(reader, q, continuation, dense, temperature):
    import jax
    import jax.numpy as jnp
    from jax.sharding import PartitionSpec as P

    prompt = q.prompt_tokens
    ids = reader.tokenizer.encode(continuation, add_special_tokens=False)
    if not ids:
        raise ValueError("Empty teacher continuation")
    seq = np.concatenate([prompt, ids]).astype(np.int32)[None, :]
    tokens = put_global(seq, reader.mesh, P("data", None))
    output = reader.model.forward(
        tokens,
        reader.params,
        pad_mask=jnp.ones_like(tokens, dtype=bool),
        collect_aux=True,
    )
    scores = output.logits[0, len(prompt) - 1 : -1].astype(jnp.float32)
    nll = -jax.nn.log_softmax(scores)[jnp.arange(len(ids)), jnp.asarray(ids)].mean()
    positive = np.isin(reader.flat_to_doc_id, q.gold_doc_ids) & np.asarray(reader.retrieval_mask_np).reshape(
        -1
    ).astype(bool)
    if not positive.any():
        raise ValueError("No supporting documents in the bank")
    if dense:
        mass = dense_mass(
            output.aux["retrieval_access_qk"],
            reader.retrieval_mask_np,
            positive[None, :],
            np.ones((1, len(ids))),
            len(prompt),
            temperature,
        )[0]
    else:
        masses = []
        for index, prob in zip(
            output.aux["retrieval_top_k_indices"], output.aux["retrieval_top_k_probs"], strict=True
        ):
            slots = np.asarray(index)[0, :, len(prompt) :]
            support = positive[slots.clip(0, len(positive) - 1)] & (slots >= 0) & (slots < len(positive))
            masses.append((support * np.asarray(prob)[0, :, len(prompt) :]).sum(-1).mean())
        mass = np.mean(masses)
    return dict(nll=float(nll), answer_tokens=len(ids), attn_mass_gold=float(mass))


def attention_mass(idx_by_layer, prob_by_layer, doc_ids, gold_ids, loss_mask, retrieval_validity):
    """Average valid generated-token mass across heads and layers, excluding padding."""
    layers = list(zip(idx_by_layer, prob_by_layer, strict=True))
    gold, distractor = [], []
    for i, support in enumerate(gold_ids):
        active = loss_mask[i].astype(bool)
        if not active.any() or not layers:
            gold.append(None)
            distractor.append(None)
            continue
        masses = []
        for indices, probs in layers:
            idx = indices[i][:, active, :]
            safe = idx.clip(0, len(doc_ids) - 1)
            valid = (idx >= 0) & (idx < len(doc_ids)) & retrieval_validity[safe].astype(bool)
            positive = np.isin(doc_ids[safe], support)
            weights = probs[i][:, active, :].astype(np.float64) * valid
            masses.append([(weights * mask).sum(-1).mean() for mask in (positive, ~positive)])
        g, d = np.mean(masses, axis=0)
        gold.append(float(g))
        distractor.append(float(d))
    return gold, distractor


@dataclass
class Answer:
    generated: str
    gold_mass: float | None
    distractor_mass: float | None


def prefill_aux(forward, params, prompt_tokens, pad_mask):
    return forward(prompt_tokens, params, pad_mask=pad_mask, collect_aux=True).aux


class Reader:
    def __init__(self, model, mesh, bank, *, seed, max_new_tokens, trace_tokens):
        import jax

        self.prefill_aux = jax.jit(prefill_aux, static_argnames=("forward",))
        self.model, self.mesh, self.tokenizer = model, mesh, model.tokenizer
        self.seed, self.max_new_tokens, self.trace_tokens = (
            seed,
            max_new_tokens,
            trace_tokens,
        )
        self.prompt_pad_len = 128
        self.retrieval_mask_np = bank.retrieval_mask
        self.flat_to_doc_id = bank.flat_to_doc_id
        self.doc_ids = set(np.unique(self.flat_to_doc_id))
        placed = place_bank(
            bank.retrieval_k,
            bank.retrieval_v,
            bank.retrieval_mask,
            mesh,
            shard_axis="model",
            replicate=True,
        )
        self.params = reader_params(model)
        self.params["main_model.retrieval_k"] = placed.retrieval_k
        self.params["main_model.retrieval_v"] = placed.retrieval_v
        self.params["main_model.retrieval_mask"] = placed.retrieval_mask

    def answer_batch(self, rows, start):
        import jax
        from jax.experimental import multihost_utils
        from jax.sharding import PartitionSpec as P

        from retrieval_layer.network.generation import generate_tokens

        B = len(rows)
        self.prompt_pad_len = max(self.prompt_pad_len, max(len(row.prompt_tokens) for row in rows))
        pad_id = (
            self.tokenizer.pad_token_id
            if self.tokenizer.pad_token_id is not None
            else self.tokenizer.eos_token_id
        )
        prompt_tokens = np.full(
            (B, self.prompt_pad_len),
            pad_id,
            dtype=np.asarray(rows[0].prompt_tokens).dtype,
        )
        prompt_pad_mask = np.zeros((B, self.prompt_pad_len), dtype=np.bool_)
        for i, row in enumerate(rows):
            prompt = np.asarray(row.prompt_tokens)
            offset = self.prompt_pad_len - len(prompt)
            prompt_tokens[i, offset:] = prompt
            prompt_pad_mask[i, offset:] = True

        prompt_jax = put_global(prompt_tokens, self.mesh, P("data", None))
        pmask_jax = put_global(prompt_pad_mask, self.mesh, P("data", None))
        gen_result = generate_tokens(
            self.model.forward,
            self.model.init_kv,
            self.params,
            prompt_jax,
            self.max_new_tokens,
            pad_mask=pmask_jax,
            temperature=0.6,
            top_k=20,
            top_p=0.95,
            key=jax.random.fold_in(jax.random.PRNGKey(self.seed), start) if self.seed is not None else None,
        )
        gen_tokens = gen_result[0]
        jax.block_until_ready(gen_tokens)
        gen_tokens_np = np.asarray(multihost_utils.process_allgather(gen_tokens, tiled=True))

        batch_attn_mass_gold = [None] * B
        batch_attn_mass_distractor = [None] * B

        if self.trace_tokens:
            gold_ids = [row.gold_doc_ids for row in rows]
            gen_np = gen_tokens_np[:B, : self.trace_tokens]
            prompt_width = prompt_tokens.shape[1]
            full_seq = np.concatenate([prompt_tokens, gen_np], axis=1)
            full_mask = np.concatenate(
                [
                    prompt_pad_mask,
                    np.ones((B, gen_np.shape[1]), dtype=prompt_pad_mask.dtype),
                ],
                axis=1,
            )
            full_seq_jax = put_global(full_seq, self.mesh, P("data", None))
            full_mask_jax = put_global(full_mask, self.mesh, P("data", None))
            aux_gen = self.prefill_aux(self.model.forward, self.params, full_seq_jax, full_mask_jax)

            max_gen = gen_np.shape[1]
            gen_lengths = np.full(B, max_gen, dtype=np.int32)
            for i in range(B):
                eos = np.where(gen_np[i] == self.tokenizer.eos_token_id)[0]
                if len(eos):
                    gen_lengths[i] = int(eos[0])
            gen_active = np.zeros((B, max_gen), dtype=np.float32)
            for i in range(B):
                gen_active[i, : gen_lengths[i]] = 1.0
            if self.model.cfg["main_model"].get("retrieval_attention_mode") == "dense":
                positive = np.stack([np.isin(self.flat_to_doc_id, ids) for ids in gold_ids])
                batch_attn_mass_gold = dense_mass(
                    aux_gen["retrieval_access_qk"],
                    self.retrieval_mask_np,
                    positive,
                    gen_active,
                    prompt_width,
                    float(os.getenv("RELAY_SOFTMAX_TEMP", "1")),
                )
                batch_attn_mass_distractor = 1 - batch_attn_mass_gold

            else:

                def generated_layers(key):
                    return [
                        np.asarray(
                            multihost_utils.process_allgather(layer[:, :, prompt_width:, :], tiled=True)
                        )[:B]
                        for layer in aux_gen[key]
                    ]

                batch_attn_mass_gold, batch_attn_mass_distractor = attention_mass(
                    generated_layers("retrieval_top_k_indices"),
                    generated_layers("retrieval_top_k_probs"),
                    self.flat_to_doc_id,
                    gold_ids,
                    gen_active,
                    self.retrieval_mask_np,
                )
        answers = []
        for tokens, gold, distractor in zip(
            gen_tokens_np[:B],
            batch_attn_mass_gold,
            batch_attn_mass_distractor,
            strict=True,
        ):
            eos = np.flatnonzero(tokens == self.tokenizer.eos_token_id)
            generated = self.tokenizer.decode(
                tokens[: eos[0]] if len(eos) else tokens, skip_special_tokens=True
            )
            answers.append(Answer(generated, gold, distractor))
        return answers
