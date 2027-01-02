"""Small protocol tests without model downloads, accelerators or external services."""

import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from ablations.trajectory.curve import STEPS
from ablations.trajectory.dynamics import paired_qa
from baselines.rag.reader import build_rag_prompt, chunks
from data.corpus.prepare import build, prepare_training, rows, write
from data.generation.sft import generate, index_documents, negatives
from benchmarks.beam.prepare import nested_conversation
from benchmarks.beam.relay import shard_windows
from benchmarks.judge.simpleqa import messages, parse_last_label, template
from benchmarks.multihop.summarize import summarize
from benchmarks.common.protocol import temperature
from data.corpus.cohorts import DATASETS, cohort
from benchmarks.ruler.run import load_rows
from inference.serving.validation import export_metadata
from train.rl.checkpoints import overlay_sources
from train.rl.__main__ import settings
from data.corpus.prepare import cohort_questions


@pytest.mark.parametrize("setting, expected", [(None, "0"), ("1", "1")])
def test_beam_nvls_default(monkeypatch, tmp_path, setting, expected):
    from benchmarks.beam import relay, run

    # Track the variable before main() can modify it, even if initially unset.
    monkeypatch.setenv("NCCL_NVLS_ENABLE", setting or "")
    if setting is None:
        monkeypatch.delenv("NCCL_NVLS_ENABLE")
    observed = []
    monkeypatch.setattr(relay, "run", lambda args: observed.append(os.getenv("NCCL_NVLS_ENABLE")))
    monkeypatch.setattr(run, "resolve_export", lambda _: tmp_path)
    monkeypatch.setattr(run, "guard", lambda _: None)
    argv = ["beam", "--arm", "relay_rl300", "--stage", str(tmp_path), "--conversation", "1"]
    monkeypatch.setattr(sys, "argv", [*argv, "--output", str(tmp_path / "cell.json")])
    run.main()
    assert observed == [expected]


def test_frozen300():
    common = ["--sft-ckpt", "s", "--cohorts", "c", "--out", "o"]
    joint, execute = settings(["rl300", *common])
    frozen, _ = settings(["frozen300", *common])
    assert not execute and not joint.freeze_encoder_control
    assert vars(frozen) == {**vars(joint), "freeze_encoder_control": True}
    assert (joint.steps, joint.group, joint.questions, joint.save_every) == (
        300,
        16,
        32,
        5,
    )
    assert list(STEPS) == list(range(15, 301, 15))
    stats = paired_qa([0, *STEPS], [0] + [128] * 20, [0] * 21)
    assert stats["joint_wins"] == 20 and stats["mean_gap_pp"] == 50


def test_document_ids():
    docs = [dict(text=t) for t in ["", "A", "B", " A "]]
    question = dict(question="Who?", pos_doc="B\n||||\nA")
    indexed, qa = prepare_training(docs, [question])
    assert qa[0]["pos_doc_ids"] == [1, 0, 2]
    with pytest.raises(ValueError):
        prepare_training(docs[:2], [question])
    docs, rows = index_documents([dict(question="Q", paragraphs="A<|doc_separator|> a <|doc_separator|>b")])
    assert len(docs) == 2 and rows[0]["pos_doc_ids"] == [0, 1]
    assert negatives([0, 1, 2, 2, 3], [0, 1], 2) == [2, 3]


def test_end_to_end_data(tmp_path):
    exclusions = tmp_path / "exclude.jsonl"
    write(exclusions, [dict(query="Already-seen")])
    for ds in DATASETS:
        d = tmp_path / ds
        write(d / "docs.jsonl", [dict(text="Fact")])
        write(d / "qa.jsonl", [dict(pos_doc="Fact", question=ds, answer="a")])
        row = dict(question="new", answer="a", gold_texts=["Fact", "extra"])
        write(
            d / "validation.jsonl",
            [dict(row, question="ALREADY Seen!"), dict(row, question="MuSiQue"), row],
        )
    prior = tmp_path / "prior.jsonl"
    write(prior, [dict(question="old eval")])
    out = tmp_path / "prepared"
    build(tmp_path, out, [exclusions, prior], 42, 1)
    for ds in DATASETS:
        data = cohort(out / "cohorts" / f"{ds}_heldout1.json")
        assert data["queries"][0]["question"] == "new"
        assert data["queries"][0]["gold_doc_ids"] == [0, 1]
        bank = Path(data["bank"]["path"])
        assert hashlib.sha256(bank.read_bytes()).hexdigest() == data["bank"]["sha256"]
        assert len(list(rows(bank))) == 2


class Tokenizer:
    eos_token = "!"

    def __call__(self, text, **kwargs):
        return {"input_ids": list(text) if isinstance(text, str) else [list(t) for t in text]}

    def decode(self, ids, **kwargs):
        return "".join(ids)

    def apply_chat_template(self, messages, **kwargs):
        return "prompt"


def test_generation_filters():
    def chat(prompts, thinking):
        return (
            ["why</think>A", "bad", "x" * 1025 + "</think>B", "why</think>C"]
            if thinking
            else ["<verdict>YES</verdict>", "<verdict>NO</verdict>"]
        )

    row = dict(question="Q", answer="A", paragraphs='{"A":"doc"}')
    counts = Counter()
    accepted = list(generate([row] * 4, Tokenizer(), chat, counts, 4))
    assert len(accepted) == 1 and accepted[0]["think"] == "why"
    assert counts == dict(accepted=1, rejected=1, incomplete=1, too_long=1)


def test_nested_beam():
    d = dict(
        conversation_id="a",
        docs=[dict(id=i, text="abc") for i in range(12)],
        context_sha256="test",
        qa=[dict(source_chat_ids=[0]), dict(source_chat_ids=[11])],
    )
    small, big = [nested_conversation(d, Tokenizer(), Tokenizer(), n) for n in (20, 40)]
    assert {0, 11} <= set(small["selected_ordinals"]) < set(big["selected_ordinals"])
    assert len(small["context"]) <= 20


def test_rag_protocol():
    text, ids = chunks([dict(text="a" * 1500, id=0), dict(text="B", id=1)], Tokenizer())
    assert ids == [0, 0, 0, 0, 1] and text[-1] == "B!"
    assert build_rag_prompt("Q", text[:2]).count("[Document:]") == 2
    with pytest.raises(ValueError, match="mixed"):
        summarize(
            [dict(dataset=ds, seed=1, question="q", correct=1, k=i) for i, ds in enumerate(DATASETS)],
            "correct",
        )


def test_local_curve_is_explicit_and_integrity_checked(tmp_path):
    from ablations.trajectory.curve_runtime import read_inputs

    source = tmp_path / "raw"
    for ds in DATASETS:
        write(source / ds / "docs.jsonl", [dict(text="Doc")])
        write(
            source / ds / "qa.jsonl",
            [dict(question="Train", answer="A", pos_doc="Doc")],
        )
        write(
            source / ds / "validation.jsonl",
            (dict(question=f"q {i}", answer="A", gold_texts=["Doc"]) for i in range(256)),
        )
    exclusions = [source / "sft.jsonl", source / "eval.jsonl"]
    for path in exclusions:
        write(path, [dict(question="excluded")])
    out = tmp_path / "out"
    build(source, out, exclusions, 0, 256)
    with pytest.raises(ValueError, match="hash"):
        read_inputs(out, DATASETS[0])
    cohort, docs = read_inputs(out, DATASETS[0], prepared=True)
    assert docs == ["Doc"] and cohort["_identity"]["input_source"] == "prepared"
    (out / "corpora" / "musique_heldout256_docs.jsonl").write_text("changed")
    with pytest.raises(ValueError, match="hash"):
        read_inputs(out, DATASETS[0], prepared=True)


def test_archive_identity(tmp_path):
    from benchmarks.beam.prepare import archived_stage
    from benchmarks.beam.run import load_conversation

    path = tmp_path / "archived.jsonl"
    checksum = write(
        path,
        (
            dict(
                conversation_id=str(i // 2),
                idx=i,
                context="doc",
                question=str(i),
                ground_truth="x",
            )
            for i in range(39)
        ),
    )
    (tmp_path / "conversations").mkdir()
    archived_stage(path, tmp_path, Tokenizer(), Tokenizer())
    last = load_conversation(tmp_path, "19")
    assert len(last["qa"]) == 1 and last["dataset_revision"] == checksum


def test_heldout(tmp_path):
    p = tmp_path / "hp.json"
    rows = [dict(question="Who  Wrote This?", ground_truth="A")]
    p.write_text(json.dumps(dict(dataset="hotpotqa", queries=rows)))
    assert cohort(p)["queries"] == rows
    assert cohort_questions(tmp_path) == {"who wrote this?"}
    p.write_text(json.dumps(dict(dataset="hotpotqa", queries=rows * 2)))
    with pytest.raises(ValueError):
        cohort(p)
    for t in ["nan", "-1", "inf", "0"]:
        with pytest.raises(ValueError):
            temperature(t)


def test_export_guard(tmp_path):
    (tmp_path / "model").mkdir()
    (tmp_path / "model/config.json").write_text("{}")
    (tmp_path / "encoder.safetensors").touch()
    meta = dict(rl_step=300, lora_all_linear=True, encoder_lora_merged=4, lora_merged=4)
    for key in meta:
        (tmp_path / "meta.json").write_text(json.dumps({**meta, key: 0}))
        with pytest.raises(ValueError):
            export_metadata(tmp_path, rl300=True)
    (tmp_path / "meta.json").write_text(json.dumps(meta))
    assert export_metadata(tmp_path, rl300=True) == meta
    with pytest.raises(ValueError):
        export_metadata(tmp_path, rl300=False)


def test_stats():
    rows = [
        dict(dataset=d, seed=i, question=str(n), correct=i)
        for d in DATASETS
        for n in range(1 + (d == "musique"))
        for i in (0, 1)
    ]
    x = summarize(rows, "correct")
    assert x["mean"] == 0.5 and np.isclose(x["sample_sd"], 2**-0.5)
    for bad in [
        rows[:-1],
        rows + [rows[0]],
        [],
        [{**rows[0], "retrieval_temperature": 1}] + rows[1:],
    ]:
        with pytest.raises(ValueError):
            summarize(bad, "correct")


def test_simpleqa():
    assert parse_last_label("<judgement>A</judgement> <judgement>B</judgement>") == (
        "B",
        True,
    )
    assert not parse_last_label("A")[1]
    qa = dict(question="Q", ground_truth="A")
    assert messages(dict(qa, generated="B"), template()) == messages(
        dict(qa, generated_answer="B"), template()
    )
    prompt = messages(dict(question="Who?", ground_truth="Alice", generated=""), template())[0]["content"]
    assert "Answer incomplete" in prompt and "Alice" in prompt


def test_sharding_and_offsets(tmp_path):
    assert shard_windows(np.array([[1, 1, 0], [1, 1, 1], [1, 0, 0]]), 1, 4) == (0, 2, 1)
    p = tmp_path / "val.jsonl"
    p.write_text('{"id":0}\n{"id":1}\n')
    assert list(load_rows(p, 1)) == [dict(id=1)]
    with pytest.raises(IndexError):
        list(load_rows(p, 2))


def test_dense_gold_tail():
    import jax.numpy as jnp

    from ablations.evaluate.native import dense_mass

    # A gold slot below rank 64 contributes non-zero probability.
    k = jnp.array([1.0] * 64 + [0.0, 9.0])[:, None]
    gold = np.array([[False] * 64 + [True, True]])
    q = jnp.ones((1, 3, 1, 1))
    m = dense_mass([(q, k)], np.arange(66) < 65, gold, np.ones((1, 2)), 1, 1.0)
    np.testing.assert_allclose(m, [1 / (64 * np.e + 1)], rtol=1e-5)


def test_curve_subset_and_smoothing():
    from ablations.trajectory.curve import selected_indices
    from ablations.trajectory.dynamics import cycles

    assert [len(set(selected_indices(d))) for d in DATASETS] == [86, 85, 85]
    rows = [dict(step=i + 1, dataset=DATASETS[i % 3], reward_raw=i // 3) for i in range(6)]
    scores = list(cycles(rows))
    assert scores[0]["ema"] == 0 and scores[1]["ema"] == pytest.approx(1 - (1 - 2 / 65) ** 3)
    with pytest.raises(ValueError):
        list(cycles(rows[1:]))
    with pytest.raises(ValueError):
        list(cycles(rows[:-1]))


def test_heldout_bank(tmp_path):
    from data.corpus.cohorts import documents

    path = tmp_path / "questions.json"
    path.write_text(
        json.dumps(
            dict(
                dataset="musique_heldout256",
                queries=[dict(question="Q", answer="A", gold_ids=[1])],
            )
        )
    )
    data = cohort(path)
    assert data["queries"][0]["ground_truth"] == "A" and data["queries"][0]["gold_doc_ids"] == [1]
    with pytest.raises(ValueError, match="documents"):
        documents(data)
    bank = tmp_path / "docs.jsonl"
    bank.write_text('{"id":1,"text":"abc"}\n')
    assert list(documents(data, bank)["text"]) == ["abc"]
    data["bank"] = dict(sha256="bad")
    with pytest.raises(ValueError, match="SHA"):
        documents(data, bank)


def test_decode_lengths_and_original_ids():
    from ablations.trajectory.curve_runtime import completion_tokens, slot_document_ids

    m = np.asarray([[True, True], [True, False], [True, True]])
    assert slot_document_ids(np, m, np.asarray([4, 4, 5])).tolist() == [4, 4, 4, 5, 5]
    assert completion_tokens(np.asarray([7, 9, 0]), 1, True, (9,))[0].tolist() == [7]


def test_generated_mass_excludes_prompt_eos_and_padding(monkeypatch):
    from types import SimpleNamespace as NS

    from retrieval_layer.network import generation
    from ablations.evaluate import native

    tok = NS(pad_token_id=0, eos_token_id=9, decode=lambda ids, **kw: list(ids))
    model = NS(tokenizer=tok, forward=None, init_kv=None, cfg={"main_model": {}}, weights={})
    bank = NS(
        retrieval_k=None,
        retrieval_v=None,
        retrieval_mask=np.array([True, True, False]),
        flat_to_doc_id=np.array([10, 11, 10]),
    )
    monkeypatch.setattr(native, "place_bank", lambda *args, **kw: bank)
    reader = native.Reader(model, None, bank, seed=None, max_new_tokens=3, trace_tokens=3)
    reader.prompt_pad_len = 2
    row = NS(prompt_tokens=[2], gold_doc_ids=[10])
    monkeypatch.setattr(native, "put_global", lambda x, *args: x)
    monkeypatch.setattr(generation, "generate_tokens", lambda *a, **kw: (np.array([[1, 9, 3]]),))
    indices = np.broadcast_to(np.arange(3), (1, 2, 5, 3))
    probs = np.zeros(indices.shape)
    probs[0, :, 2, :] = [[0.2, 0.7, 0.1], [0.6, 0.3, 0.1]]
    monkeypatch.setattr(
        reader,
        "prefill_aux",
        lambda *a: dict(retrieval_top_k_indices=[indices, indices], retrieval_top_k_probs=[probs, probs / 2]),
    )
    answer = reader.answer_batch([row], 0)[0]
    assert answer.generated == [1]
    assert answer.gold_mass == pytest.approx(0.30)
    assert answer.distractor_mass == pytest.approx(0.375)


def test_merge_both_towers():
    from inference.convert.merge_lora import merge_namespace

    rng = np.random.default_rng(42)
    w, expected = {}, {}
    for ns in ("main_model", "embed_model"):
        shapes = {
            "gate": (5, 7),
            "up": (5, 7),
            "down": (7, 5),
            "q": (4, 3, 7),
            "k": (2, 3, 7),
            "v": (2, 3, 7),
            "o": (7, 4, 3),
        }
        for leaf, shape in shapes.items():
            key = f"{ns}.layers.0.{leaf}"
            base = rng.normal(size=shape).astype(np.float32)
            if leaf in ("q", "k", "v"):
                heads, head_dim, width = shape
                a = rng.normal(size=(3, width)).astype(np.float32)
                b = rng.normal(size=(heads * head_dim, 3)).astype(np.float32)
                update = np.einsum("nhr,rd->nhd", b.reshape(heads, head_dim, 3), a)
            elif leaf == "o":
                width, heads, head_dim = shape
                a = rng.normal(size=(3, heads * head_dim)).astype(np.float32)
                b = rng.normal(size=(width, 3)).astype(np.float32)
                update = np.einsum("dr,rnh->dnh", b, a.reshape(3, heads, head_dim))
            else:
                a = rng.normal(size=(3, shape[1])).astype(np.float32)
                b = rng.normal(size=(shape[0], 3)).astype(np.float32)
                update = b.dot(a)
            w[key + "_proj"], w[key + "_a_proj"], w[key + "_b_proj"] = base, a, b
            expected[key + "_proj"] = base + (32 / 3) * update
    w["embed_model.retrieval_k_proj"] = np.array([[123.0]], np.float32)
    w["embed_model.retrieval_v_proj"] = np.array([[456.0]], np.float32)
    for ns in ("main_model", "embed_model"):
        assert merge_namespace(w, ns, 32, len(shapes)) == len(shapes)
    for key, value in expected.items():
        np.testing.assert_allclose(w[key], value, rtol=1e-6, atol=1e-6)
    np.testing.assert_array_equal(w["embed_model.retrieval_k_proj"], [[123.0]])
    np.testing.assert_array_equal(w["embed_model.retrieval_v_proj"], [[456.0]])
    assert not any(k.endswith(("_a_proj", "_b_proj")) for k in w)
    with pytest.raises(AssertionError):
        merge_namespace(w, "embed_model", 32, len(shapes))


def test_overlay_sources():
    layer = "main_model.layers.34."
    active = [
        layer + "retrieval_q_proj",
        layer + "retrieval_layernorm",
        "embed_model.retrieval_k_proj",
        "unknown",
    ]
    sources = overlay_sources(["step", layer + "retrieval_o_norm", layer + "retrieval_layer_scale", *active])
    assert sources == {key: key for key in active}


def test_ruler_preview(monkeypatch, tmp_path):
    import sys

    from benchmarks.ruler.prepare import main

    target = tmp_path / "output"
    args = "prepare --ruler . --model qwen --task niah_single_1 --length 2097152 --out".split()
    monkeypatch.setattr(sys, "argv", [*args, str(target)])
    main()
    assert not target.exists()


def test_corpus_order_and_padding():
    from types import SimpleNamespace

    from ablations.evaluate.run import select_corpus
    from retrieval_layer.attention.bank import collect_corpus, pad_bank_to_multiple

    ids = np.arange(10).reshape(5, 2)
    docs = np.array([4, 7, 4, 8, 7])
    batches = [(x, x >= 0, d) for x, d in zip(np.split(ids, [2]), np.split(docs, [2]))]
    dataset = SimpleNamespace(generator=lambda: iter(batches))
    assert collect_corpus(dataset, 3).doc_ids.tolist() == [4, 7, 4]
    corpus = collect_corpus(dataset)
    q = [SimpleNamespace(gold_doc_ids=[7])]
    assert select_corpus(corpus, q, None, 4) is corpus
    selected = select_corpus(corpus, q, 1, 4)
    assert selected.ids[:, 0].tolist() == [2, 8, 0, 4]
    bank = pad_bank_to_multiple(ids, ids, np.ones(5, bool), 4, docs)
    assert bank.flat_to_doc_id.tolist() == [4, 7, 4, 8, 7, -1, -1, -1]
    assert not bank.retrieval_mask[5:].any()


def test_generated_mass_ignores_invalid_slots():
    from ablations.evaluate.native import attention_mass

    ids = np.array([[[[0, 1, 2, -1], [0, 1, 2, -1]]]])
    weights = np.array([[[[0.3, 0.4, 0.2, 0.1], [1, 0, 0, 0]]]])
    gold, other = attention_mass(
        [ids],
        [weights],
        np.array([10, 11, 10]),
        [[10]],
        np.array([[1, 0]]),
        np.array([True, True, False]),
    )
    assert gold == pytest.approx([0.3]) and other == pytest.approx([0.4])


def test_released_ruler_bank(monkeypatch, tmp_path):
    from benchmarks.ruler import release

    unit = tmp_path / "noise.npy"
    np.save(unit, np.array([7, 8], dtype="<i4"))
    monkeypatch.setattr(release, "evaluation_file", lambda *args: unit)
    expected = np.array([3] + [7, 8] * 130 + [4], dtype="<i4")
    row = dict(
        background="noise",
        length=8192,
        background_tokens=len(expected),
        first=3,
        last=4,
        sha256=hashlib.sha256(expected).hexdigest(),
        needle_token_ids=[5, 6],
    )
    tokens = release.background(row)
    np.testing.assert_array_equal(tokens, expected)
    for chunk, slot in [(0, 0), (1, 256), (2, len(tokens))]:
        row.update(insertion_chunk=chunk, insertion_bank_slot=slot)
        ids, valid = release.plan_chunks(row, tokens, pad_token_id=0)
        assert ids.shape == (3, 256)
        assert valid[chunk].sum() == 2
        np.testing.assert_array_equal(ids[valid], np.insert(expected, slot, [5, 6]))
    row["sha256"] = "wrong"
    with pytest.raises(ValueError, match="checksum"):
        release.background(row)


def test_released_ruler_scoring_without_source(tmp_path):
    from types import SimpleNamespace

    from benchmarks.ruler.run import save_prediction

    args = SimpleNamespace(
        ruler=None,
        export="model",
        example=0,
        bank_bf16=False,
        tp=1,
        kv_cache_gib=2,
        diagnostic_temperatures=None,
    )
    engine = SimpleNamespace(blocks_by_rank=[], start_s=0)
    gen = dict(text="abc</think>XYZ", timing={"finish_reason": "stop"}, token_ids=[1, 2])
    path = tmp_path / "example_0"
    result = save_prediction(args, {"references": ["ABC"]}, engine, gen, 0.5, path)
    assert result["score_percent"] == result["raw_response_score_percent"] == 100
    assert result["final_answer_score_percent"] == 0
    assert result["adjusted_score_percent"] == 100
    gen["timing"]["finish_reason"] = "length"
    result = save_prediction(args, {"references": ["xyz"]}, engine, gen, 0.5, path)
    assert result["final_answer_score_percent"] == 100
    assert result["adjusted_score_percent"] == 0
    assert json.loads(path.with_suffix(".result.json").read_text()) == result


def test_released_beam_stage(monkeypatch, tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from benchmarks.beam import prepare
    from benchmarks.beam.run import load_conversation

    source = tmp_path / "validation.parquet"
    context = "first\n\nlast"
    row = dict(
        conversation_id="1",
        docs=[{"text": "first"}, {"text": "last"}],
        qa=[{"idx": i, "conversation_id": "1"} for i in range(2)],
        context_sha256=hashlib.sha256(context.encode()).hexdigest(),
        tokens_qwen3=3,
    )
    pq.write_table(pa.Table.from_pylist([row]), source)
    monkeypatch.setitem(prepare.LENGTHS, "1m", ("1M", 1, 2))

    def fetch(repo, filename):
        assert repo == prepare.BEAM and filename == "1m/validation.parquet"
        return source

    monkeypatch.setattr(prepare, "evaluation_file", fetch)
    stage = tmp_path / "stage"
    prepare.stage_release(stage, "1m")
    assert load_conversation(stage, "1")["context"] == context
    manifest = json.loads((stage / "cohort.json").read_text())
    assert manifest["release_revision"] == prepare.REVISIONS[prepare.BEAM]

    row["docs"].reverse()
    pq.write_table(pa.Table.from_pylist([row]), source)
    with pytest.raises(ValueError, match="context mismatch"):
        prepare.stage_release(tmp_path / "reordered", "1m")
