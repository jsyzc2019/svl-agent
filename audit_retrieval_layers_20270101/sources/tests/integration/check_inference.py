"""Check one ReLay-LM serving mode on the RL300 export and one or more GPUs."""

import argparse

from inference import ReLayLM
from relay_harness import ReLayHarness
from utils.artifacts.hub import RL300
from utils.runtime.text import split_thinking


def documents(tp):
    # Each half must fit at least 256 slots per worker for a chat index build.
    return [
        f"Record {i}. The River Archive in Dunfield opened in October 1994. "
        f"Its collection includes survey maps and photographs of bridge number {i}."
        for i in range(max(64, 24 * tp))
    ]


def check_static(export, retrieval, tp):
    model = ReLayLM.from_pretrained(export, retrieval=retrieval, tensor_parallel_size=tp)
    model.index(documents(tp))
    engine = model.engine
    assert engine.tensor_parallel_size == len(engine.blocks_by_rank) == tp
    backend = "dense_exact" if retrieval == "exact" else "cagra"
    total = 0
    for (block,) in engine.blocks_by_rank:
        assert block["layer"] == 34 and block["trained"] and block["search_backend"] == backend
        assert block["bank_start"] == total and block["bank_slots"] >= 256
        total += block["bank_slots"]
    assert total == engine.capacity
    for question in (
        "Which city hosts the River Archive?",
        "When did the River Archive open?",
    ):
        text = model.generate(question, seed=1)
        _, answer = split_thinking(text)
        assert answer.strip(), question
        print(question, answer)
    model.close()
    print("PASS", backend, tp, "ranks,", total, "bank slots, two queries")


def check_chat(export, tp):
    chat = ReLayHarness.from_pretrained(export, window_tokens=max(512, 256 * tp), tensor_parallel_size=tp)
    first = chat.ask(
        "My train leaves from platform 12 at noon. Remember this.",
        max_new_tokens=64,
        seed=1,
    )
    second = chat.ask("Which platform should I go to?", max_new_tokens=64, seed=1)
    print("Live replies", repr(first), repr(second))
    assert first.strip() and second.strip()
    assert chat.live_tokens > 0 and chat.bank_slots == 0
    records = documents(tp)
    midpoint = len(records) // 2

    def inspect_index(worker):
        (block,) = worker.get_model().retrieval_blocks()
        index = block.cagra
        return index.n, index.backend, index.group.world_size if index.group is not None else 1

    for batch in (records[:midpoint], records[midpoint:]):
        before = chat.bank_slots
        chat.ask("\n".join(batch), max_new_tokens=16, seed=1)
        assert chat.bank_slots > before
        shards = chat._reader.llm.collective_rpc(inspect_index)
        assert len(shards) == tp
        assert all(n >= 256 and backend == "cagra" and world == tp for n, backend, world in shards)
        assert sum(n for n, _, _ in shards) == chat.bank_slots
        print("CAGRA bank slots", chat.bank_slots, "across", tp, "ranks")
    answer = chat.ask("When did the River Archive open?", max_new_tokens=32, seed=1)
    assert answer.strip()
    print(answer)
    chat.reset()
    assert chat.bank_slots == chat.live_tokens == 0
    chat.close()
    print("PASS two bank updates, follow-up question and reset")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", default=RL300)
    parser.add_argument("--tp", "--tensor-parallel-size", type=int, default=1)
    parser.add_argument("mode", choices=("exact", "cagra", "chat"))
    args = parser.parse_args()
    if args.mode == "chat":
        check_chat(args.export, args.tp)
    else:
        check_static(args.export, args.mode, args.tp)


if __name__ == "__main__":
    main()
