"""JAX token sampling, prompt prefill and cached decoding for native checkpoints."""

from functools import partial

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P


def sample_token(logits, key, temperature=0.7, top_k=0, top_p=1.0):
    # Gather logits to replicated so slicing/sampling works regardless of sharding
    logits = jax.sharding.reshard(logits, P("data", None))

    if temperature == 0.0:
        return jnp.argmax(logits, axis=-1, keepdims=True)

    # Top-K
    if top_k > 0:
        top_k_val, _ = jax.lax.top_k(logits, top_k)
        logits = jnp.where(logits < top_k_val[..., -1:], -jnp.inf, logits)

    # Top-P
    if top_p < 1.0:
        sorted_logits, indices = jax.lax.top_k(logits, k=logits.shape[-1])
        sorted_probs = jax.nn.softmax(sorted_logits / temperature, axis=-1)
        cum_probs = jnp.cumsum(sorted_probs, axis=-1)
        sorted_mask = cum_probs > top_p
        sorted_mask = jnp.concatenate([jnp.zeros_like(sorted_mask[..., :1]), sorted_mask[..., :-1]], axis=-1)
        sorted_logits = jnp.where(sorted_mask, -jnp.inf, sorted_logits)

        # Sample from sorted
        idx = jax.random.categorical(key, sorted_logits / temperature, axis=-1)
        # Map back
        return indices.at[jnp.arange(indices.shape[0])[:, None], idx[..., None]].get(
            mode="fill", fill_value=0, out_sharding=P("data", None)
        )

    return jax.random.categorical(key, logits / temperature, axis=-1)[..., None]


@partial(
    jax.jit,
    static_argnames=(
        "forward",
        "init_kv",
        "max_new_tokens",
        "temperature",
        "top_k",
        "top_p",
    ),
)
def _prefill_step(
    forward,
    init_kv,
    params,
    prompt_tokens,
    max_new_tokens=32,
    pad_mask=None,
    key=None,
    temperature=0.7,
    top_k=20,
    top_p=0.8,
    **kwargs,
):
    """Prefill stage of generate_tokens: one forward() call over the full prompt plus the
    first sampled token. Internal building block, not a public entry point on its own — use
    generate_tokens (split out purely so it can be jitted, and re-jitted, independently of
    _decode_loop; see both functions' callers for why that separation matters).
    Returns exactly the state _decode_loop needs to continue from."""
    if isinstance(prompt_tokens, dict):
        B, T = prompt_tokens["batch"].shape
        dtype = prompt_tokens["batch"].dtype
    else:
        B, T = prompt_tokens.shape
        dtype = prompt_tokens.dtype

    max_seq_len = T + max_new_tokens

    # Initialize KV cache
    kv = init_kv(B, max_seq_len)

    # Shard input. Under jit (this fn is jitted) this is a sharding constraint on the traced
    # argument, which is multi-host safe — callers pass globally-placed arrays as arguments.
    prompt_tokens = jax.device_put(prompt_tokens, P("data", None))

    # Extend pad_mask to match KV cache size for prefill
    # Positions [T:max_seq_len] are unfilled, so mask them as invalid (0)
    if pad_mask is not None:
        prefill_pad_mask = jnp.concatenate(
            [pad_mask, jnp.zeros((B, max_new_tokens), dtype=pad_mask.dtype)], axis=1
        )
    else:
        prefill_pad_mask = None

    # Prefill
    output = forward(prompt_tokens, params, kv=kv, pos=0, pad_mask=prefill_pad_mask, **kwargs)
    logits, kv = output.logits, output.kv
    next_logits = logits[:, -1, :]

    if key is None:
        key = jax.random.PRNGKey(42)

    if temperature > 0.0:
        key, subkey = jax.random.split(key)
        next_token = sample_token(next_logits, subkey, temperature, top_k, top_p)
    else:
        next_token = sample_token(next_logits, None, 0.0, top_k, top_p)

    next_token = next_token.astype(dtype)

    # Store generated tokens and per-token log probs (unscaled, for RL old-policy logps)
    generated_tokens = jnp.zeros((B, max_new_tokens), dtype=dtype)
    generated_tokens = generated_tokens.at[:, 0].set(next_token[:, 0], out_sharding=P("data", None))

    log_probs = jnp.zeros((B, max_new_tokens), dtype=jnp.float32)
    # Under an Explicit-axis-type mesh (required elsewhere for .at[].get(out_sharding=...),
    # e.g. retrieval_layer/network/qwen3.py's embed_tokens lookup), plain fancy indexing `arr[jnp.arange(B), idx]`
    # raises "All operands should have the same sharding": jnp.arange(B) defaults to fully
    # replicated while next_token[:, 0] is P('data',)-sharded, and Explicit mode (unlike Auto)
    # does not auto-reshard mismatched operands. Reshard the index explicitly and use
    # .at[].get(out_sharding=...) instead of bracket indexing (same fix needed in _decode_loop).
    batch_idx = jax.sharding.reshard(jnp.arange(B), P("data"))
    first_lp = jax.nn.log_softmax(next_logits).at[batch_idx, next_token[:, 0]].get(out_sharding=P("data"))
    log_probs = log_probs.at[:, 0].set(first_lp, out_sharding=P("data", None))

    # For the decode loop, we'll update the mask dynamically.
    # Start with the prefill mask and update positions as we generate
    extended_pad_mask = prefill_pad_mask if pad_mask is not None else None

    return kv, next_token, key, generated_tokens, extended_pad_mask, log_probs


@partial(
    jax.jit,
    static_argnames=("forward", "T", "max_new_tokens", "temperature", "top_k", "top_p"),
)
def _decode_loop(
    forward,
    params,
    T,
    max_new_tokens,
    kv,
    next_token,
    key,
    generated_tokens,
    extended_pad_mask,
    log_probs,
    temperature=0.7,
    top_k=20,
    top_p=0.8,
    **kwargs,
):
    """Decode stage of generate_tokens: the autoregressive jax.lax.fori_loop, continuing from
    _prefill_step's output state. T (prompt length) is passed explicitly since prompt_tokens
    itself isn't an input here. Internal building block, not a public entry point on its own —
    use generate_tokens."""
    B = next_token.shape[0]

    # Decode loop
    def step_fn(i, state):
        kv, current_token, key, gen_seq, gen_mask, lps = state
        pos = T + i

        # Update mask to mark this position as valid (we're generating a real token)
        if gen_mask is not None:
            gen_mask = gen_mask.at[:, pos].set(True)

        output = forward(current_token, params, kv=kv, pos=pos, pad_mask=gen_mask, **kwargs)
        logits, kv = output.logits, output.kv
        next_logits = logits[:, 0, :]

        if temperature > 0.0:
            key, subkey = jax.random.split(key)
            token = sample_token(next_logits, subkey, temperature, top_k, top_p)
        else:
            token = sample_token(next_logits, None, 0.0, top_k, top_p)

        token = token.astype(current_token.dtype)
        gen_seq = gen_seq.at[:, i + 1].set(token[:, 0], out_sharding=P("data", None))
        # Same Explicit-mesh fancy-indexing fix as _prefill_step's first_lp computation.
        step_batch_idx = jax.sharding.reshard(jnp.arange(B), P("data"))
        lps = lps.at[:, i + 1].set(
            jax.nn.log_softmax(next_logits).at[step_batch_idx, token[:, 0]].get(out_sharding=P("data")),
            out_sharding=P("data", None),
        )

        return kv, token, key, gen_seq, gen_mask, lps

    init_state = (kv, next_token, key, generated_tokens, extended_pad_mask, log_probs)
    final_state = jax.lax.fori_loop(0, max_new_tokens - 1, step_fn, init_state)

    return final_state[3], final_state[5]  # (generated_tokens, log_probs)


def generate_tokens(
    forward,
    init_kv,
    params,
    prompt_tokens,
    max_new_tokens=32,
    pad_mask=None,
    key=None,
    temperature=0.7,
    top_k=20,
    top_p=0.8,
    **kwargs,
):
    if isinstance(prompt_tokens, dict):
        T = prompt_tokens["batch"].shape[1]
    else:
        T = prompt_tokens.shape[1]

    kv, next_token, key2, generated_tokens, extended_pad_mask, log_probs = _prefill_step(
        forward,
        init_kv,
        params,
        prompt_tokens,
        max_new_tokens,
        pad_mask=pad_mask,
        key=key,
        temperature=temperature,
        top_k=top_k,
        top_p=top_p,
        **kwargs,
    )

    gen_tokens, gen_log_probs = _decode_loop(
        forward,
        params,
        T,
        max_new_tokens,
        kv,
        next_token,
        key2,
        generated_tokens,
        extended_pad_mask,
        log_probs,
        temperature=temperature,
        top_k=top_k,
        top_p=top_p,
        **kwargs,
    )
    return gen_tokens, gen_log_probs
