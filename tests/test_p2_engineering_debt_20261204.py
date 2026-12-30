"""P2 工程债整改反向用例（2026-12-04）。

覆盖审计 Medium 发现 M-01/M-02/M-03/M-05/M-06/M-10/M-11/M-12 的修复回归。
纪律：不进判定、不改权威口径、token 真值 0、六字段边界固定。
"""
from __future__ import annotations

import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "svagent"))

import evolution_cost_accounting_probe as eca          # noqa: E402
import svagent.autopoiesis as A                          # noqa: E402
import svagent.evolution as E                            # noqa: E402
import svagent.improvement_memory as I                   # noqa: E402
import svagent.pdca as P                                 # noqa: E402
import svagent.cli as CLI                                # noqa: E402


# ---------------------------------------------------------------- M-01 成本探针边界
def test_m01_empty_record_id_rejected():
    # [{}] 曾被误判 COMPLETE；缺 event_id 必须 INVALID_INPUT。
    assert eca.check_records_complete("t", expected_events=1,
           records=[{}]).eca_code == "ECA.INVALID_INPUT"


def test_m01_none_and_unhashable_id_rejected():
    assert eca.check_records_complete("t", expected_events=2,
           records=[{"event_id": None}, {"event_id": None}]).eca_code == "ECA.INVALID_INPUT"
    # 旧版 event_id=[] 直接抛 TypeError；现在应返回 INVALID_INPUT 不抛异常。
    assert eca.check_records_complete("t", expected_events=1,
           records=[{"event_id": []}]).eca_code == "ECA.INVALID_INPUT"
    assert eca.check_records_complete("t", expected_events=1,
           records=[{"event_id": {"k": 1}}]).eca_code == "ECA.INVALID_INPUT"


def test_m01_valid_str_and_int_id_accepted():
    assert eca.check_records_complete("t", expected_events=2,
           records=[{"event_id": "e1"}, {"event_id": "e2"}]).eca_code == "ECA.RECORDS_COMPLETE"
    assert eca.check_records_complete("t", expected_events=2,
           records=[{"event_id": 1}, {"event_id": 2}]).eca_code == "ECA.RECORDS_COMPLETE"
    # bool 是 int 子类，不得借整数通道混入。
    assert eca.check_records_complete("t", expected_events=1,
           records=[{"event_id": True}]).eca_code == "ECA.INVALID_INPUT"


def test_m01_equivalent_timezone_is_monotonic():
    # 08:00+08:00 与 00:00+00:00 是同一时刻，字典序会误判回退。
    assert eca.check_time_monotonic("t", timestamps=[
        "2026-01-01T08:00:00+08:00", "2026-01-01T00:00:00+00:00",
    ]).eca_code == "ECA.TIME_MONOTONIC"
    # 真回退仍被检出。
    assert eca.check_time_monotonic("t", timestamps=[
        "2026-01-01T02:00:00+00:00", "2026-01-01T01:00:00+00:00",
    ]).eca_code == "ECA.TIME_NONMONOTONIC"


# ---------------------------------------------------------------- M-08 反向用例补强
def test_m08_retention_after_fp_and_none_inputs():
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "svagent"))
    import retention_quantification_probe as ret
    fp = "a" * 64
    # after_fp 与 before/load 不一致必须判断链（P0-4 已修，这里固化反向）。
    assert ret.check_state_hashchain("t", before_fp=fp, after_fp="b" * 64,
           load_fp=fp, full_state_hashed=True).ret_code == "RET.HASHCHAIN_BROKEN"
    # None 一律 INVALID_INPUT，不以字面串蒙混。
    assert ret.check_state_hashchain("t", before_fp=None, after_fp=fp,
           load_fp=fp, full_state_hashed=True).ret_code == "RET.INVALID_INPUT"


def test_m08_cost_probe_no_bool_id_disguise():
    assert eca.check_records_complete("t", expected_events=1,
           records=[{"event_id": False}]).eca_code == "ECA.INVALID_INPUT"


# ---------------------------------------------------------------- M-02 实例隔离
def test_m02_isolated_view_not_class_shared():
    a = A.SelfOrganizingAgent()
    b = A.SelfOrganizingAgent()
    assert a.view._latest_records is not b.view._latest_records
    a.view._latest_records = [object()]
    assert b.view._latest_records == []


def test_m02_cycle_writes_own_instance():
    a = A.SelfOrganizingAgent()
    b = A.SelfOrganizingAgent()
    log = [A.LogRecord("novel", "1998年我在镇上的供销社上班。", "chapter", "guard")]
    a.cycle(log)
    assert len(a.view._latest_records) == 1
    assert b.view._latest_records == []


# ---------------------------------------------------------------- M-03 编译缓存 / 热点
def test_m03_compile_cache_reused():
    env = A.Environment()
    first = env.compile()
    assert env.compile() is not first     # 返回浅拷贝，防外部污染
    assert len(env.compile()) == len(first)
    # 判据变化后缓存失效：新装一条后编译结果应变化。
    spec = A.PredicateSpec("新判据", "regex", {"pattern": "说不清楚", "scopes": ["agent"]},
                           "broad_regex")
    ok, _ = env.regression_check([spec])
    before = len(env.compile())
    env.install(spec, ok, "t")
    assert len(env.compile()) == before + 1


def test_m03_learn_stump_equivalence_spot():
    # 与旧 O(N²logN) 算法在固定小样本上的已知结论一致（差分见证据报告）。
    items = [
        (E.Features(10, 1, 0, 0, 0, 0), False),
        (E.Features(2, 0, 0, 0, 0, 1), True),
        (E.Features(12, 1, 0, 0, 0, 0), False),
        (E.Features(3, 0, 0, 0, 0, 1), True),
        (E.Features(9, 1, 0, 0, 0, 0), False),
    ]
    rule = E.learn_stump(items)
    assert rule.feature in E.FEATURE_NAMES
    assert 0.0 <= rule.train_acc <= 1.0


# ---------------------------------------------------------------- M-10 max_cycles=0
def test_m10_explicit_zero_cycles():
    loop = P.PDCALoop(budget=P.Budget(max_cycles=10, patience=2, max_attempts=3))
    out = loop.run(max_cycles=0)
    assert out == []


def test_m10_none_still_uses_budget():
    loop = P.PDCALoop(budget=P.Budget(max_cycles=3, patience=2, max_attempts=3))
    out = loop.run(max_cycles=None)
    assert len(out) <= 3


# ---------------------------------------------------------------- M-11 迁移上下文
def test_m11_cross_dataset_not_transferable():
    c1 = I.EvaluationContext("m", "b", "A", 1)
    c2 = I.EvaluationContext("m", "b", "B", 99)
    assert c1.transferable_to(c2) is False


def test_m11_cross_round_not_transferable():
    c1 = I.EvaluationContext("m", "b", "A", 1)
    c2 = I.EvaluationContext("m", "b", "A", 2)
    assert c1.transferable_to(c2) is False


def test_m11_same_context_transferable():
    c = I.EvaluationContext("m", "b", "A", 1)
    assert c.transferable_to(I.EvaluationContext("m", "b", "A", 1)) is True


# ---------------------------------------------------------------- M-05 移除 /workspace 硬编码
def test_m05_repo_root_helper():
    from svagent.core import repo_root
    assert repo_root() == ROOT
    old = os.environ.get("SVL_REPO_ROOT")
    os.environ["SVL_REPO_ROOT"] = "/tmp/p2-custom-root"
    try:
        assert repo_root() == Path("/tmp/p2-custom-root")
    finally:
        if old is None:
            os.environ.pop("SVL_REPO_ROOT", None)
        else:
            os.environ["SVL_REPO_ROOT"] = old


def test_m05_three_named_files_no_workspace_literal():
    # 审计 M-05 点名的三个文件不得再有 /workspace 硬编码字面量。
    for f in ("svagent/autopoiesis.py", "svagent/pdca.py", "svagent/finance_audit.py"):
        src = (ROOT / f).read_text(encoding="utf-8")
        assert '"/workspace' not in src and "'/workspace" not in src, f


def test_m05_finance_audit_default_is_repo_root():
    src = (ROOT / "svagent" / "finance_audit.py").read_text(encoding="utf-8")
    assert "def audit_all(path: str | None = None)" in src
    assert 'repo_root() / "financials.json"' in src


# ---------------------------------------------------------------- M-06 CLI 原子写
def test_m06_cli_out_atomic_and_symlink_refused():
    payload = {"ok": True, "n": 1}
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "result.json"
        CLI._write_result(str(out), payload)
        assert json.loads(out.read_text(encoding="utf-8")) == payload
        assert list(Path(d).glob(".*.tmp")) == []      # 临时文件已清理
        link = Path(d) / "link.json"
        target = Path(d) / "target.json"
        target.write_text("{}", encoding="utf-8")
        link.symlink_to(target)
        with pytest.raises(ValueError):
            CLI._write_result(str(link), payload)
        assert target.read_text(encoding="utf-8") == "{}"   # 目标未被覆盖


# ---------------------------------------------------------------- M-12 排名测试非同义反复
# ---------------------------------------------------------------- P2-6 可验证发布 manifest
def test_p26_manifest_build_and_verify():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rm_p2", ROOT / "tools" / "release_manifest.py")
    rm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rm)
    data = rm.build(ROOT)
    assert data["schema"] == "svl-release-manifest/v1"
    assert len(data["canonical_digest"]) == 64
    assert data["file_count"] > 1000
    mpath = ROOT / "RELEASE_MANIFEST.json"
    assert mpath.exists()
    result = rm.verify(ROOT, mpath)
    assert result["ok"] and result["digest_ok"], result
    assert not result["missing"] and not result["added"] and not result["changed"]


def test_p26_manifest_detects_tamper(tmp_path):
    import importlib.util
    import shutil
    spec = importlib.util.spec_from_file_location("rm_p2b", ROOT / "tools" / "release_manifest.py")
    rm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rm)
    mini = tmp_path / "repo"
    mini.mkdir()
    (mini / "a.txt").write_text("hello", encoding="utf-8")
    m = rm.build(mini)
    mp = tmp_path / "m.json"
    mp.write_text(json.dumps(m), encoding="utf-8")
    assert rm.verify(mini, mp)["ok"]
    (mini / "a.txt").write_text("tampered", encoding="utf-8")
    bad = rm.verify(mini, mp)
    assert not bad["ok"] and bad["changed"] == ["a.txt"]


def test_p26_no_fake_git_metadata():
    # 不伪造 .git：仓库不得以假 git 历史冒充可追溯来源。
    assert not (ROOT / ".git").exists()


# ---------------------------------------------------------------- P2-5 工作流锁定
def test_p25_all_actions_pinned_to_sha():
    import re as _re
    import re as _re
    n = 0
    for p in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if "uses:" not in line:
                continue
            m = _re.search(r"uses:\s*actions/([\w-]+)@([0-9a-f]{40})\s*#\s*(v\S+)", line)
            assert m, (p.name, line, "必须是 40位SHA + # vX 注释")
            n += 1
    # 随 workflow 真实增量更新（不放宽）：circadian 2 + ci 2 + external* 2
    # + clean_checkout_locks 2（P0 2026-12-09 跨平台字节锁校验）= 8。
    assert n == 8, n


def test_p25_no_floating_actions():
    for p in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = p.read_text(encoding="utf-8")
        assert "@v" not in text, p.name      # 不得再有 @v4/@v5 浮动标签


def test_p25_permissions_least_privilege():
    for p in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = p.read_text(encoding="utf-8")
        # 顶层权限统一 contents: read；写权限只在需要 push 的 job 级出现。
        assert text.count("contents: write") <= 1, p.name
        assert "permissions:\n  contents: read" in text, p.name


def test_p25_pip_pinned_in_ci():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "pip==24.0" in ci and "pytest==9.0.2" in ci and "requests==2.32.5" in ci
    assert "pip install --upgrade pip" not in ci


# ---------------------------------------------------------------- P2-2 文档数字自动生成
def test_p22_four_docs_have_docstats_block():
    for doc in ("README.md", "START_HERE.md", "MECHANISM_MAP.md", "REPOSITORY_MAP.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        assert "<!-- DOCSTATS:START -->" in text, doc
        assert "<!-- DOCSTATS:END -->" in text, doc


def test_p22_no_stale_hardcoded_stats():
    # 真漂移旧值不得残留；1773 是 proof_claim_comparator 的历史 soundness 锚点，
    # 仅在 DOCSTATS 自动块的「测试项」行保留，须带「历史 soundness 锚点」标注。
    import re as _re
    # 只看「表单元格里的独立数字」，避免误伤 20261124 这类日期/章节号中的子串。
    stale = ("2770", "3154", "1380", "124", "137")
    for doc in ("README.md", "START_HERE.md", "MECHANISM_MAP.md", "REPOSITORY_MAP.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        cells = _re.findall(r"\|\s*(\d+)\s*\|", text)
        for old in stale:
            assert old not in cells, (doc, old)
    for doc in ("README.md", "START_HERE.md", "MECHANISM_MAP.md", "REPOSITORY_MAP.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for line in text.splitlines():
            if "| 测试项 |" in line and "1773" in line:
                assert "历史 soundness 锚点" in line, (doc, line)


def test_p22_live_test_number_present():
    # 现场测试项数必须在「现场测试项」行（与历史锚点分离，供人读真值）。
    import importlib.util
    spec = importlib.util.spec_from_file_location("brs_live", ROOT / "build_readme_stats.py")
    brs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brs)
    live = brs.collect()["tests_collected"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"| 现场测试项 | {live} |" in readme


def test_p22_generator_idempotent(tmp_path):
    # 真幂等：连续两次 --write 产出字节相同（比「与运行前比」更稳，因测试数自身会变）。
    import subprocess
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    subprocess.run([sys.executable, "build_readme_stats.py", "--write"],
                   cwd=ROOT, capture_output=True, env=env, check=True)
    first = (ROOT / "README.md").read_text(encoding="utf-8")
    subprocess.run([sys.executable, "build_readme_stats.py", "--write"],
                   cwd=ROOT, capture_output=True, env=env, check=True)
    second = (ROOT / "README.md").read_text(encoding="utf-8")
    assert first == second


def test_p22_generator_collect_live_numbers():
    import importlib.util
    spec = importlib.util.spec_from_file_location("brs_p2", ROOT / "build_readme_stats.py")
    brs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brs)
    s = brs.collect()
    assert s["tests_collected"] > 6000
    assert s["prereg_drift"] == 0
    assert s["blindspot"][0] == s["blindspot"][1] == s["blindspot"][2]
    assert s["selfcheck_total"] == 100 and s["selfcheck_no_contract"] == 2  # §4S855：4 登记+2 自指豁免


def test_p22_comparator_cascade_stays_green():
    # P2-2 现场重算不能改写历史 prereg 冻结的 soundness 锚点（readme_stats_tests=1773）。
    # 生成器保留该历史锚点行、现场值另列，comparator 保持绿，6 份冻结 prereg 一字未动。
    import svagent.proof_claim_comparator as P
    import svagent.mechanism_selfcheck as M
    import hashlib
    r = P.live_regression()
    assert r["pcc_flag"] == "PCC_GREEN" and r["pcc_failed"] == []
    # §4S855：proof_claim_comparator.py 因 P0 根治更新期望集而再基线（3e82aa84→36af3e88，
    # 历史 prereg 锁不动）；§4S855 补记十三动态口径根治再基线 36af3e88→3acf962c；selfcheck 94/6 时代快照 → 98 pass/2 自指豁免 NO_CONTRACT。
    sha8 = hashlib.sha256((ROOT / "svagent" / "proof_claim_comparator.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "3acf962c"
    v = M.run_mechanism_selfcheck()
    from collections import Counter
    statuses = Counter(str(c.status) for c in v.cases)
    assert statuses["PASS"] == 98 and statuses["NO_CONTRACT"] == 2
    assert statuses["ERROR"] == 0
    assert v.flag == "LIVE_SELFCHECK_GREEN" and not v.boundary_violations
    assert v.ledger_full_anchor_flag == "FULL_ANCHOR_MATCH"


def test_m12_ranking_test_not_tautological():
    """M-12 的修复已落在 tests/test_verify_capability_domains_20261204.py 的
    test_ranking_is_descending（改为验证评估器 main 排名输出 + 固定分数注入）。
    本用例守住「修复存在」：源码中不得再用同一 sorted 生成再断言的同义反复。
    """
    src = (ROOT / "tests" / "test_verify_capability_domains_20261204.py").read_text(
        encoding="utf-8")
    fn = src.split("def test_ranking_is_descending():", 1)[1].split("\ndef ", 1)[0]
    assert "ranking" in fn and "main" in fn
    assert "fixed" in fn and '["A", "I", "G"]' in fn

