"""L0 原子重排见证目标（修复臂）。legacy 臂由 witness_spec.revert_patch 还原。"""
import hashlib
import re

HEX = re.compile(r"[0-9a-f]{8,64}")


def atomic_rebase(baselines, files, expected_pins, kb_sha8, kb_sha16):
    # 从现场文件内容提取旧 token（不硬编码快照）
    toks_a = HEX.findall(files["tests/test_a.py"])
    old_base = next(t for t in toks_a if len(t) == 8)
    old_kb_16 = next(t for t in toks_a if len(t) == 16)
    toks_b = HEX.findall(files["tests/test_b.py"])
    old_mod = next(t for t in toks_b if len(t) == 8)

    # SINGLE_SOURCE_BEGIN
    nb = dict(baselines)
    nb["seven_piece"] = dict(baselines["seven_piece"])
    nb.pop("knowledge_base_store.json", None)
    nb["seven_piece"]["knowledge_base_store.json"] = kb_sha8
    # SINGLE_SOURCE_END

    mapping = {old_base: expected_pins["life_kernel/baselines.json"],
               old_kb_16: kb_sha16}
    cur_mod_pin = old_mod
    nf = dict(files)
    iterations = 0
    for i in range(1, 11):
        iterations = i
        m2 = dict(mapping)
        if cur_mod_pin != expected_pins["svagent/m.py"]:
            m2[cur_mod_pin] = expected_pins["svagent/m.py"]
        cand = {k: HEX.sub(lambda m: m2.get(m.group(0), m.group(0)), v)
                for k, v in files.items()}
        real_mod = hashlib.sha256(cand["svagent/m.py"].encode("utf-8")).hexdigest()[:8]
        if real_mod == expected_pins["svagent/m.py"]:
            nf = cand
            break
        cur_mod_pin = expected_pins["svagent/m.py"]
        expected_pins = dict(expected_pins)
        expected_pins["svagent/m.py"] = real_mod
    else:
        raise RuntimeError("fixed point did not converge")

    all_pins_exact = (
        nb["seven_piece"]["knowledge_base_store.json"] == kb_sha8
        and "knowledge_base_store.json" not in nb
        and expected_pins["life_kernel/baselines.json"] in nf["tests/test_a.py"]
        and expected_pins["svagent/m.py"] in nf["tests/test_b.py"]
        and kb_sha16 in nf["tests/test_a.py"]
    )
    return {"baselines": nb, "files": nf, "iterations": iterations,
            "all_pins_exact": all_pins_exact}
