"""EOS-terminating decoding for the RL trajectory protocol."""

from functools import partial
import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P
from train.rl.rollout import sample_fast, token_logprob


@partial(jax.jit, static_argnames=("forward", "init_kv", "max_seq_len", "G", "temperature", "top_k", "top_p"))
def prefill_and_start(
    forward, init_kv, params, prompt, prompt_mask, key, *, max_seq_len, G, temperature, top_k, top_p
):
    """Prefill ONE prompt, tile its KV across G rollouts, sample G independent first tokens."""
    T = prompt.shape[1]
    kv = init_kv(1, max_seq_len)
    pm = jnp.concatenate([prompt_mask, jnp.zeros((1, max_seq_len - T), prompt_mask.dtype)], axis=1)
    out = forward(prompt, params, kv=kv, pos=0, pad_mask=pm)
    logits = out.logits[:, -1, :]  # [1, V]
    kv = [jnp.repeat(layer, G, axis=1, out_sharding=P(None, "data", None, "model", None)) for layer in out.kv]
    logits_g = jnp.repeat(logits, G, axis=0, out_sharding=P("data", None))
    token = sample_fast(logits_g, key, temperature, top_k, top_p).astype(prompt.dtype)
    lp0 = token_logprob(logits_g, token)
    pm_g = jnp.repeat(pm, G, axis=0, out_sharding=P("data", None))
    return kv, token, lp0, pm_g


@partial(jax.jit, static_argnames=("forward", "max_new", "temperature", "top_k", "top_p", "eos_ids"))
def decode_until_eos(
    forward,
    params,
    T,
    kv,
    token,
    lp0,
    pad_mask,
    key,
    step_limit,
    *,
    max_new,
    temperature,
    top_k,
    top_p,
    eos_ids,
):
    """while_loop decode: stops when every row is done (EOS emitted) or step_limit steps ran.

    Returns (gen_tokens [G, max_new], logps [G, max_new], lengths [G], steps_run)."""
    G = token.shape[0]
    eos = jnp.asarray(eos_ids, dtype=token.dtype)
    rows2 = P("data", None)
    gen = (
        jnp.zeros((G, max_new), token.dtype, out_sharding=rows2).at[:, 0].set(token[:, 0], out_sharding=rows2)
    )
    lps = jnp.zeros((G, max_new), jnp.float32, out_sharding=rows2).at[:, 0].set(lp0, out_sharding=rows2)
    done0 = jnp.isin(token[:, 0], eos)
    lengths0 = jnp.where(done0, 1, 0).astype(jnp.int32)

    def cond(state):
        i, _, _, _, _, _, done, _, _ = state
        return (i < max_new - 1) & (i < step_limit) & (~jnp.all(done))

    def body(state):
        i, kv, cur, key, gen, lps, done, lengths, mask = state
        pos = T + i
        mask = mask.at[:, pos].set(True, out_sharding=P("data", None))
        out = forward(cur, params, kv=kv, pos=pos, pad_mask=mask)
        logits = out.logits[:, 0, :]
        key, sub = jax.random.split(key)
        tok = sample_fast(logits, sub, temperature, top_k, top_p).astype(cur.dtype)
        lp = token_logprob(logits, tok)
        live = ~done
        gen = gen.at[:, i + 1].set(jnp.where(live, tok[:, 0], 0), out_sharding=P("data", None))
        lps = lps.at[:, i + 1].set(jnp.where(live, lp, 0.0), out_sharding=P("data", None))
        lengths = lengths + live.astype(jnp.int32)
        done = done | jnp.isin(tok[:, 0], eos)
        return i + 1, out.kv, tok, key, gen, lps, done, lengths, mask

    init = (jnp.int32(0), kv, token, key, gen, lps, done0, lengths0, pad_mask)
    i, _, _, _, gen, lps, done, lengths, _ = jax.lax.while_loop(cond, body, init)
    return gen, lps, lengths, i, done


# --------------------------------------------------------------------------- main
