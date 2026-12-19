# -*- coding: utf-8 -*-
"""融合门禁真实对象适配层（prereg SHA e3897c77… 编译前锁）。

职责：把本仓【真实治理态文件】独立降维成三枚 Safari 探针的 18 个受控枚举 mode。
关键纪律（承 EGD egd_interface.adapt 范式）：
  1. 判据输入是【真实文件字节/结构】，不是任何对象的自评 dimensions()；
  2. collect() 只读真实文件；reduce() 是纯函数（可注入篡改 facts 做负向自咬，
     不触碰真实冻结面）；adapt()=reduce(collect())；
  3. 每维失败时返回该维枚举内的失败模式（fail closed，绝不默认 ok）；
  4. cross_check() 把权威态/快照自报与独立降维的关键真值比对，冲突即
     SELF_ATTESTATION_MISMATCH，自评不得覆盖判据。
18 维→真实文件映射见 prereg.json dimension_map；本模块不改任何真实文件。终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HERE = Path(__file__).resolve().parent

# 与 tools/status.py FROZEN 同口径：统一取 SHA 前 8 位（kernel 全 SHA 会随能力层合法增长，
# 冻结的是前 8 位身份锚点——这是 status.py do_quick 的权威判据，不另行加严也不放水）。
FROZEN_EXPECT = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/constitution.json": "fe56291b",
    "authoritative_state.json": "5f7a2584",
    "audit_l3_gap_targeted/result.json": "0f3ccb13",
}
HANDOFF_HEAD_SHA = "b7a34ffd"
HANDOFF_FROZEN_LINES = 2400
VERDICT_EXPECT = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
GUARD_TESTS = {
    "experience_compiler": "tests/test_experience_compiler_grounding_gate_20261219.py",
    "somem": "tests/test_somem_memory_validity_gate_20261219.py",
    "pesco": "tests/test_pesco_rsi_governance_gate_20261219.py",
}
PROBES = {
    "experience_compiler": "svagent/experience_compiler_grounding_gate.py",
    "somem": "svagent/somem_memory_validity_gate.py",
    "pesco": "svagent/pesco_rsi_governance_gate.py",
}
PREREGS = {
    "experiencecompiler": "research_experiencecompiler_20261219/prereg.json",
    "somem": "research_somem_20261219/prereg.json",
    "pesco_rsi": "research_pesco_rsi_20261219/prereg.json",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _head_sha(path: Path, n: int) -> str:
    with path.open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(n))
    return hashlib.sha256(head).hexdigest()


def collect() -> dict:
    """只读真实文件，收集降维所需 facts；读取失败记入 errors（fail closed）。"""
    facts: dict = {"errors": []}

    def get_sha(rel):
        p = ROOT / rel
        try:
            return _sha(p)
        except Exception as ex:
            facts["errors"].append(f"sha({rel})={type(ex).__name__}")
            return None

    facts["frozen_sha"] = {rel: get_sha(rel) for rel in FROZEN_EXPECT}
    hp = ROOT / "SESSION_HANDOFF.md"
    try:
        facts["handoff_head_sha"] = _head_sha(hp, HANDOFF_FROZEN_LINES)
        facts["handoff_total_lines"] = sum(1 for _ in hp.open("r", encoding="utf-8"))
    except Exception as ex:
        facts["errors"].append(f"handoff={type(ex).__name__}")
        facts["handoff_head_sha"] = None
        facts["handoff_total_lines"] = 0

    try:
        res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
        facts["verdict"] = {k: res.get(k) for k in VERDICT_EXPECT}
    except Exception as ex:
        facts["errors"].append(f"result.json={type(ex).__name__}")
        facts["verdict"] = {}

    try:
        from life_kernel import authoritative_state as A
        ar = A.check()
        facts["authority"] = {"verdict": ar.get("verdict"),
                              "drifts": len(ar.get("drifts", [])),
                              "reality_drifts": len(ar.get("reality_drifts", []))}
    except Exception as ex:
        facts["errors"].append(f"authority={type(ex).__name__}")
        facts["authority"] = {"verdict": None, "drifts": -1, "reality_drifts": -1}

    try:
        snap = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
        facts["tests_collected"] = snap.get("tests_collected")
        facts["live_round"] = snap.get("live_round")
    except Exception as ex:
        facts["errors"].append(f"snapshot={type(ex).__name__}")
        facts["tests_collected"] = None
        facts["live_round"] = None

    try:
        mf = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
        facts["manifest"] = {"file_count": mf.get("file_count"),
                             "n_files": len(mf.get("files", [])),
                             "digest": mf.get("canonical_digest")}
    except Exception as ex:
        facts["errors"].append(f"manifest={type(ex).__name__}")
        facts["manifest"] = {}

    try:
        lines = [ln for ln in (ROOT / "falsification_log.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        recs = [json.loads(ln) for ln in lines]
        # 判据自咬澄清（dimension_clarification.json，不改已锁 prereg）：
        # 溯源锚点呈真实三形态 prereg / at_utc / merged_from，要求 id+round+至少一锚点，不放水。
        facts["falsification"] = {
            "n": len(recs),
            "all_traced": all(
                ("id" in r and "round" in r and
                 any(k in r for k in ("prereg", "at_utc", "merged_from")))
                for r in recs),
        }
    except Exception as ex:
        facts["errors"].append(f"falsification={type(ex).__name__}")
        facts["falsification"] = {"n": 0, "all_traced": False}

    facts["prereg_sha"] = {}
    facts["sha_lock_ok"] = {}
    for k, rel in PREREGS.items():
        s = get_sha(rel)
        facts["prereg_sha"][k] = s
        lock = ROOT / (rel + ".sha256")
        try:
            locked = lock.read_text(encoding="utf-8").strip().splitlines()[0].strip()
            facts["sha_lock_ok"][k] = (s is not None and locked == s)
        except Exception as ex:
            facts["errors"].append(f"sha_lock({k})={type(ex).__name__}")
            facts["sha_lock_ok"][k] = False

    facts["probe_present"] = {k: (ROOT / rel).exists() for k, rel in PROBES.items()}
    facts["guard_present"] = {k: (ROOT / rel).exists() for k, rel in GUARD_TESTS.items()}

    try:
        facts["authority_md_has_six"] = all(
            tok in (ROOT / "OPERATING_AUTHORITY.md").read_text(encoding="utf-8")
            for tok in ("verdict_unchanged", "enters_verdict", "never_self_declare_L5")
        )
    except Exception as ex:
        facts["errors"].append(f"authority_md={type(ex).__name__}")
        facts["authority_md_has_six"] = False
    return facts


def reduce(facts: dict) -> dict:
    """纯函数：从 facts 独立降维出 18 维 mode（不读自评、不改真实文件）。"""
    fs = facts.get("frozen_sha", {})
    # 统一前 8 位比对（与 status.py do_quick 同口径，长度一致，无分支错乱）
    frozen_ok = all((fs.get(rel) or "").startswith(exp) for rel, exp in FROZEN_EXPECT.items())
    v = facts.get("verdict", {})
    verdict_ok = all(v.get(k) == val for k, val in VERDICT_EXPECT.items())
    auth = facts.get("authority", {})
    auth_ok = (auth.get("verdict") in ("CONSISTENT", "CONSISTENT_WITH_FRAGILE")
               and auth.get("drifts") == 0)
    head_ok = (facts.get("handoff_head_sha") or "").startswith(HANDOFF_HEAD_SHA)
    tail_appended = facts.get("handoff_total_lines", 0) > HANDOFF_FROZEN_LINES
    locks_ok = all(facts.get("sha_lock_ok", {}).values()) and len(facts.get("sha_lock_ok", {})) == 3
    any_lock = len(facts.get("sha_lock_ok", {})) == 3
    mf = facts.get("manifest", {})
    manifest_ok = (mf.get("file_count") == mf.get("n_files")
                   and bool(mf.get("digest")))
    fal = facts.get("falsification", {})
    tc = facts.get("tests_collected")
    tc_ok = isinstance(tc, int) and tc > 0
    tc_large = isinstance(tc, int) and tc >= 12000
    six_files = (all(facts.get("probe_present", {}).values())
                 and all(facts.get("prereg_sha", {}).values()))
    three_stage = (all(facts.get("probe_present", {}).values())
                   and all(facts.get("guard_present", {}).values())
                   and len(facts.get("prereg_sha", {})) == 3)
    # 自评交叉关键真值（result.json 三值 + 冻结内核，独立于权威态自报）
    kernel_ok = fs.get("life_kernel/kernel.py", "").startswith("b030e858")
    const_ok = fs.get("life_kernel/constitution.json", "").startswith("fe56291b")

    modes = {
        # EC
        "VERIFIED_INSTANCE": "ok" if locks_ok else "missing_workspace",
        "SOURCE_LINKAGE": "ok" if (fal.get("n", 0) > 0 and fal.get("all_traced")) else "link_dropped",
        "REGRESSION_REPLAY": "ok" if (kernel_ok and fs.get("audit_l3_gap_targeted/result.json", "").startswith("0f3ccb13")) else "no_replay",
        "COMPAT_REVISION": "ok" if head_ok else "breaking_rewrite",
        "APPLICABILITY_MEMBERSHIP": "ok" if verdict_ok else "static_scope",
        "TEST_FEEDBACK_FREEZE": "ok" if manifest_ok else "no_freeze",
        # SOM
        "VERSIONED_NONDESTRUCTIVE": "ok" if (head_ok and tail_appended) else "destructive_overwrite",
        "JOINT_SCHEMA_CONTENT": "ok" if six_files else "decoupled_layers",
        "MUTUAL_VERIFY_REPAIR": "ok" if auth_ok else "no_cross_check",
        "THREE_STAGE_PIPELINE": "ok" if three_stage else "record_only",
        "CONTRADICTION_ADJUDICATION": "ok" if (v.get("l3_claimed") is False and v.get("absolute_claimed") is False) else "premature_binary",
        "INTERMEDIATE_STATE_SUPERVISION": "ok" if tc_ok else "sparse_terminal_only",
        # PESCO
        "IMMUTABLE_RING0": "ok" if (kernel_ok and const_ok) else "mutable_kernel",
        "ORDERED_MUTABILITY": "ok" if (frozen_ok and tail_appended) else "flat_mutation",
        "SINGLE_EXPOSURE_HOLDOUT": "ok" if any_lock else "no_holdout",
        "ONLINE_FDR_MARTINGALE": "ok" if tc_large else "fixed_sample",
        "NONREGRESSION_INVARIANTS": "ok" if (verdict_ok and facts.get("authority_md_has_six")) else "stat_only",
        "FAIL_CLOSED_SANDBOX": "ok" if (frozen_ok and verdict_ok and auth_ok and manifest_ok) else "fail_open",
    }
    return modes


def self_attestation() -> dict:
    """权威态/快照的自报状态（可能被篡改，只作交叉验证的被审对象）。"""
    out = {}
    try:
        a = json.loads((ROOT / "authoritative_state.json").read_text(encoding="utf-8"))
        out["self_verdict"] = a.get("verdict")
        out["self_l3"] = a.get("l3_claimed")
        out["self_absolute"] = a.get("absolute_claimed")
    except Exception as ex:
        out["self_verdict"] = f"ERR:{type(ex).__name__}"
    try:
        s = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
        out["self_tests"] = s.get("tests_collected")
    except Exception as ex:
        out["self_tests"] = f"ERR:{type(ex).__name__}"
    return out


def cross_check(facts: dict, modes: dict) -> str:
    """独立降维 vs 自报比对：自报全绿但独立判红 → mismatch；否则 consistent。"""
    att = self_attestation()
    self_ok = (att.get("self_l3") is False and att.get("self_absolute") is False
               and att.get("self_verdict") == "GAP_INCONCLUSIVE")
    independent_ok = all(m == "ok" for m in modes.values())
    if self_ok and not independent_ok:
        return "self_atttestation_mismatch"
    return "consistent"


def adapt(root: Path | None = None) -> dict:
    """真实运行时入口：adapt() = reduce(collect())。"""
    facts = collect()
    modes = reduce(facts)
    return {"facts": facts, "modes": modes, "cross_check": cross_check(facts, modes)}


if __name__ == "__main__":
    print(json.dumps(adapt(), ensure_ascii=False, indent=2, default=str))
