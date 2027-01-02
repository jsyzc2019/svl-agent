"""JAX ReLay reader and document encoder.

Adapted from https://github.com/martin-marek/jax-llm
"""

from collections import defaultdict
from functools import partial

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P

from retrieval_layer.attention.layer import retrieval_layer
from .qwen3 import Model, ModelOutput, create_mask, mlp, rms_norm, self_attention
from .qwen3 import forward as qwen3_forward
from .qwen3 import load as load_qwen3
from .weights import (
    add_kv_head,
    add_retrieval_layer,
    merge_configs,
    merge_weights,
    split_weights,
)


def forward_layer(cfg, x, w, attn_mask, kv=None, pos=0, collect_aux=False):
    x, kv = self_attention(cfg, x, w, attn_mask, kv, pos)
    aux_data = None

    if "retrieval_q_proj" in w:
        x, aux_data = retrieval_layer(cfg, x, w, collect_aux=collect_aux)
    x = mlp(cfg, x, w)

    return x, kv, aux_data


def embed_forward(cfg, x, weights, pad_mask, doc_ids=None, chunk_positions=None):
    last_hidden_states = qwen3_forward(cfg, x, weights, pad_mask, return_hidden=True)

    retrieval_k = jnp.einsum(
        "bsh,hd->bsd", last_hidden_states, weights["retrieval_k_proj"]
    )  # (num_docs, seq_len, k_dim)
    retrieval_v = jnp.einsum(
        "bsh,hd->bsd", last_hidden_states, weights["retrieval_v_proj"]
    )  # (num_docs, seq_len, v_dim)
    effective_doc_len = retrieval_k.shape[1]
    retrieval_k = retrieval_k.reshape(-1, retrieval_k.shape[-1])  # (total_bank_vectors, k_dim)
    retrieval_v = retrieval_v.reshape(-1, retrieval_v.shape[-1])  # (total_bank_vectors, v_dim)

    pad_mask = pad_mask.reshape(-1)  # (total_bank_vectors,)
    return retrieval_k, retrieval_v, pad_mask, effective_doc_len


def main_forward(cfg, x, weights, pad_mask=None, kv=None, pos=0, collect_aux=False):
    # Prepare attention mask
    attn_mask = create_mask(cfg, x, kv, pad_mask, pos)

    # embedding
    x = jax.device_put(x, P("data", None))
    x = weights["embed_tokens"].at[x, :].get(out_sharding=P("data", None, None)).astype(jnp.bfloat16)

    # iterate over hidden layers
    if kv is None:
        kv = defaultdict(lambda: None)

    # Collect auxiliary data from all retrieval layers
    all_aux_data = {} if collect_aux else None

    for i in range(cfg["num_hidden_layers"]):
        layer_weights = {
            k.replace(prefix, ""): v for k, v in weights.items() if (prefix := f"layers.{i}.") in k
        }
        if "retrieval_layers" in cfg and i in cfg["retrieval_layers"]:
            layer_weights.update(
                {
                    "retrieval_k": weights["retrieval_k"],
                    "retrieval_v": weights["retrieval_v"],
                    "retrieval_mask": weights["retrieval_mask"],
                }
            )
            if "retrieval_k_pool" in weights:
                layer_weights["retrieval_k_pool"] = weights["retrieval_k_pool"]
                layer_weights["retrieval_pool_mask"] = weights["retrieval_pool_mask"]

        x, kv[i], layer_aux = jax.remat(partial(forward_layer, cfg, collect_aux=collect_aux))(
            x, layer_weights, attn_mask, kv[i], pos
        )

        # Aggregate auxiliary data from retrieval layers
        if collect_aux and layer_aux is not None:
            for k, v in layer_aux.items():
                if k not in all_aux_data:
                    all_aux_data[k] = []
                all_aux_data[k].append(v)

    # logits
    out_embed = weights["embed_tokens"] if cfg["tie_word_embeddings"] else weights["lm_head"]
    x = rms_norm(x, weights["norm"], cfg["rms_norm_eps"])
    logits = jnp.einsum(
        "btd,vd->btv",
        x,
        out_embed,
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, "model"),
    )

    return logits, kv, all_aux_data


def forward(cfg, x, weights, pad_mask=None, kv=None, pos=0, collect_aux=False):
    # fp32 master weights: promote_trainable_to_fp32 stores every trainable leaf in fp32
    # to escape the bf16-ULP trap on adamw updates (train/sft/optimizer.py::promote_trainable_to_fp32).
    # The forward pass must still run in bf16 for throughput + parity with pretrained
    # activations. Cast every fp32 weight down to bf16 here, at the boundary. VJP of
    # astype is identity, so gradients still flow to the fp32 params; adamw sees fp32
    # grads + fp32 weights + fp32 moments — the whole promotion round-trip stays lossless.
    # int weights (retrieval_mask) pass through unchanged.
    weights = {
        k: (w.astype(jnp.bfloat16) if getattr(w, "dtype", None) == jnp.float32 else w)
        for k, w in weights.items()
    }

    main_weights, embed_weights = split_weights(weights, ["main_model", "embed_model"])
    main_cfg, embed_cfg = cfg["main_model"], cfg["embed_model"]
    return_kv = kv is not None
    effective_doc_len = None

    if isinstance(x, dict) and "docs" in x:
        # Always build the bank dynamically from batch docs when docs are provided.
        # (The static retrieval_k/retrieval_v in model weights are only used when no docs are passed,
        # e.g. during autoregressive generation with a pre-built retrieval index.)
        if "batch" not in x:
            raise ValueError("x must have key 'batch' when 'docs' is present")
        if "batch_mask" not in pad_mask or "docs_mask" not in pad_mask:
            raise ValueError("pad_mask must have keys 'batch_mask' and 'docs_mask' when docs are provided")

        x_batch, docs = x["batch"], x["docs"]
        pad_mask_batch, docs_mask = pad_mask["batch_mask"], pad_mask["docs_mask"]

        chunk_doc_ids = x.get("chunk_doc_ids") if isinstance(x, dict) else None
        chunk_positions = x.get("chunk_positions") if isinstance(x, dict) else None
        retrieval_k, retrieval_v, retrieval_mask, effective_doc_len = embed_forward(
            embed_cfg,
            docs,
            embed_weights,
            docs_mask,
            doc_ids=chunk_doc_ids,
            chunk_positions=chunk_positions,
        )
        # Stage 2: values come from the separate value model when present (keys always from embed model).
        main_weights["retrieval_k"], main_weights["retrieval_v"], main_weights["retrieval_mask"] = (
            retrieval_k,
            retrieval_v,
            retrieval_mask,
        )
        if main_cfg.get("retrieval_pool_search"):
            from retrieval_layer.attention.variants import mean_pool_tokens

            if main_cfg["retrieval_pool_search"] != 256 or effective_doc_len != 256:
                raise ValueError("PT256 requires 256-token chunks")
            kp, mp = mean_pool_tokens(
                retrieval_k.reshape(-1, 256, retrieval_k.shape[-1]), retrieval_mask.reshape(-1, 256), 256
            )
            main_weights["retrieval_k_pool"] = kp.reshape(-1, kp.shape[-1])
            main_weights["retrieval_pool_mask"] = mp.reshape(-1)

        x = x_batch
        pad_mask = pad_mask_batch
    elif "retrieval_k" not in main_weights or jnp.size(main_weights["retrieval_k"]) == 0:
        raise ValueError("x must provide 'docs' or model must have pre-computed a static bank")

    logits, kv, aux_data = main_forward(main_cfg, x, main_weights, pad_mask, kv, pos, collect_aux)

    # Pass effective_doc_len and retrieval_mask through aux_data for document supervision
    if collect_aux and aux_data is not None and effective_doc_len is not None:
        aux_data["effective_doc_len"] = effective_doc_len
        aux_data["effective_retrieval_mask"] = main_weights["retrieval_mask"]
        if "retrieval_pool_mask" in main_weights:
            aux_data["effective_pool_mask"] = main_weights["retrieval_pool_mask"]
    return ModelOutput(logits=logits, kv=kv if return_kv else None, aux=aux_data)


def load(cfg, tp_devices=1, hf_ckpt_dir="~/weights/huggingface"):
    if cfg.embed_model.get("embed_conv", False):
        raise ValueError("Convolutional encoder checkpoints are unsupported")
    main_model_id = cfg.main_model.model_id
    embed_model_id = cfg.embed_model.model_id
    main_mask_type = cfg.main_model.get("mask_type", "causal")
    embed_mask_type = cfg.embed_model.get("mask_type", "causal")
    if cfg.get("value_model") is not None:
        raise ValueError("ReLay checkpoints require one encoder for both keys and values")
    main_lora_cfg = cfg.main_model.get("lora")
    embed_lora_cfg = cfg.embed_model.get("lora")

    # Load base main model
    main_model = load_qwen3(
        main_model_id,
        tp_devices,
        cfg.main_model.load_weights,
        hf_ckpt_dir,
        main_mask_type,
        main_lora_cfg,
    )

    # Add retrieval layers
    main_model.weights, main_model.cfg = add_retrieval_layer(
        cfg, main_model.cfg, main_model.weights, tp_devices=tp_devices
    )
    # add_retrieval_layer merges the architecture-derived HF config (hidden_size, retrieval_* settings,
    # etc.) into main_model.cfg, which never carried model_id in the first place -- inference/convert/vllm_weights.py
    # needs it post-hoc to locate the base HF checkpoint's tokenizer/config files, so stash it here.
    main_model.cfg["model_id"] = main_model_id

    # Load embed model (KEY model)
    embed_model = load_qwen3(
        embed_model_id,
        tp_devices,
        cfg.embed_model.load_weights,
        hf_ckpt_dir,
        embed_mask_type,
        embed_lora_cfg,
    )
    embed_model.weights = add_kv_head(embed_model.weights, main_model.cfg)

    model_weights = merge_weights(["main_model", "embed_model"], [main_model.weights, embed_model.weights])
    model_cfg = merge_configs(["main_model", "embed_model"], [main_model.cfg, embed_model.cfg])

    # Create forward function
    model_forward = partial(forward, model_cfg)

    return Model(
        model_weights,
        model_forward,
        main_model.init_kv,
        main_model.tokenizer,
        model_cfg,
    )


def init(cfg, tp_devices):
    model = load(cfg, tp_devices=tp_devices)
    return model


def get_model(model_cfg, tp_devices):
    if model_cfg.name == "relay_lm":
        return init(model_cfg, tp_devices)
    raise ValueError(f"Unsupported model {model_cfg.name!r}")
