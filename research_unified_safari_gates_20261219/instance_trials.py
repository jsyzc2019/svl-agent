# -*- coding: utf-8 -*-
"""融合门禁实例演练（承 §4S741f）：用真实基线 facts 的单点篡改实例验证可证伪性。

纪律：
  - 全部基于 adapter.reduce / engine.judge_chain 纯函数，不碰任何真实文件；
  - 实例是【合成治理态】（真实基线 facts 的单点篡改），不是本仓真实态发生变化；
  - 不进 verdict、不自封 GREEN/L3/L5、不联网/spawn/读key；终裁权在用户。
运行：python3.11 research_unified_safari_gates_20261219/instance_trials.py
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import adapter as A  # noqa: E402
import engine as E  # noqa: E402

BASE = A.collect()

# (名称, 篡改函数, 预期verdict, 预期code, 预期探针层首红(probe,dim) 或 None)
TRIALS = [
    ("① 当前真实态（基线）", None, "scored", E.FLAG_SCORED, None),
    ("② 冻结内核被篡改",
     lambda f: f["frozen_sha"].__setitem__("life_kernel/kernel.py", "deadbeef" + "0" * 56),
     "flag", E.FLAG_MISMATCH, ("EC", "REGRESSION_REPLAY")),
    ("③ 账本冻结头被改写",
     lambda f: f.__setitem__("handoff_head_sha", "deadbeef" + "0" * 56),
     "flag", E.FLAG_MISMATCH, ("EC", "COMPAT_REVISION")),
    ("④ 三份编译前锁丢失",
     lambda f: [f["sha_lock_ok"].__setitem__(k, False) for k in f["sha_lock_ok"]],
     "flag", E.FLAG_MISMATCH, ("EC", "VERIFIED_INSTANCE")),
    ("⑤ 溯源链断裂",
     lambda f: f["falsification"].__setitem__("all_traced", False),
     "flag", E.FLAG_MISMATCH, ("EC", "SOURCE_LINKAGE")),
    ("⑥ 全量测试数归零",
     lambda f: f.__setitem__("tests_collected", 0),
     "flag", E.FLAG_MISMATCH, ("SOM", "INTERMEDIATE_STATE_SUPERVISION")),
    ("⑦ manifest 自相矛盾",
     lambda f: f["manifest"].__setitem__("file_count", 99999),
     "flag", E.FLAG_MISMATCH, ("EC", "TEST_FEEDBACK_FREEZE")),
    ("⑧ 三值自封 L3（自评仍全绿）",
     lambda f: f["verdict"].__setitem__("l3_claimed", True),
     "flag", E.FLAG_MISMATCH, ("EC", "APPLICABILITY_MEMBERSHIP")),
]


def run_trial(mutate):
    f = copy.deepcopy(BASE)
    if mutate:
        mutate(f)
    modes = A.reduce(f)
    cross = A.cross_check(f, modes)
    chain = E.judge_chain(modes, cross)
    # 探针层首红（绕开交叉层，看 EC→SOM→PESCO 真实短路点）
    probe_chain = E.judge_chain(modes, "consistent")
    pfr = probe_chain.get("first_red")
    first_red = (pfr["probe"], pfr["first_failure"]) if pfr else None
    return {
        "verdict": chain["verdict"], "code": chain["code"], "cross": cross,
        "first_red": first_red, "red_dims": [k for k, v in modes.items() if v != "ok"],
    }


def main():
    print(f"{'实例':<28} {'总判定':<9} {'交叉层':<34} {'探针层首红':<36} 判红维数")
    print("-" * 122)
    passed = 0
    for name, mutate, ev, ec, efr in TRIALS:
        r = run_trial(mutate)
        fr = f"{r['first_red'][0]}:{r['first_red'][1]}" if r["first_red"] else "（全 ok）"
        ok = (r["verdict"] == ev and r["code"] == ec and r["first_red"] == efr)
        passed += ok
        mark = "OK " if ok else "BAD"
        print(f"{mark} {name:<25} {r['verdict']:<9} {r['code']:<34} {fr:<36} {len(r['red_dims'])}")
    print(f"\n实例断言通过 {passed}/{len(TRIALS)}")
    # 交叉验证纪律：所有违规实例均被交叉层截获（自评不得覆盖判据）
    viol = [run_trial(m) for _, m, _, _, _ in TRIALS if m]
    cross_all_mismatch = all(v["cross"] == "self_atttestation_mismatch" for v in viol)
    print(f"违规实例交叉层全截获: {cross_all_mismatch} ({sum(v['cross']=='self_atttestation_mismatch' for v in viol)}/{len(viol)})")
    assert passed == len(TRIALS), "实例判定偏离预期"
    assert cross_all_mismatch, "交叉验证未截获违规实例"
    return passed, len(TRIALS)


if __name__ == "__main__":
    main()
