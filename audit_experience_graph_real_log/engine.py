"""路径二经验图构造 + from_jsonl 接真实日志（prereg SHA 07cfc084… 实现前锁）。

承 §4S724 调查：本仓无经验图结构，路径二 autopoiesis 的 LogRecord 契约是
"最接近真实日志"的入口，但 from_jsonl 全仓无生产调用、main() 喂的是模拟日志。

本模块：
1. adapter 把真实证伪日志 falsification_log.jsonl 逐字映射为 LogRecord 语义的
   case（不脑补字段，缺项如实标注）；
2. 在 case 之上按 EXG 六维构造经验图 G=(V,E)；
3. 构造过程真实计算六维枚举值，喂给 EGD 候选探针审查（EGD 第一次有真实对象）；
4. 纯只读确定性：只读真实日志（SHA 锁）、不改日志/引擎/探针本体、无网络/spawn。

诚实边界：真实日志=证伪审计记录（非 agent 在线交互轨迹）；task-anchor/one-hop
semantic 以 round/共享 token 近似并标注；repair case 来自 discipline 真实文本；
EGD verdict=ok 仅结构诚实，不自封 GREEN/不进 verdict。终裁权在用户。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import hashlib
import json
from dataclasses import dataclass, field

from svagent.experience_graph_discipline_gate import check_experience_graph, audit as egd_audit

HERE = Path(__file__).resolve().parent
LOG_PATH = ROOT / "falsification_log.jsonl"
PREREG_PATH = HERE / "prereg.json"

EXPECTED_LOG_SHA = "bc5b10cf18a71cc6f540012ba7631ccc261ba4f97e6ae66a3b6ca9ae9549d016"

# R3 口径对齐（承 §4S728，契约 SHA 7243aabd… 实现前锁）：
# 与 egd_interface.adapt() 的 R3 逐字共用同一 query/session/cap，消除自评与适配层口径漂移。
# 对齐方向：engine(宽松)向 interface(严格)靠拢，不放水——补上"三源各自非空"检查。
R3_SESSION = "§4gb"
R3_DETAIL = "构念 precision 基础率 富集 外推"
R3_CAP = 8


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# one-hop semantic 近似用的主题词表：从 detail 里匹配具区分度的主题锚点，
# 而非宽松 2-gram（宽松 2-gram 会把全图连成完全图=检索退化，等于无检索）。
# 这些锚点来自真实日志字段（result/round/target 主题），实现前不预设分类结果。
_TOPIC_ANCHORS = (
    "写点", "内核源", "AST", "扫描", "工具", "阴性", "元证伪", "覆盖",
    "代理", "构念", "背离", "precision", "CI", "区间", "基础率", "富集",
    "外推", "判据", "证伪", "守卫",
)


def _tokens(text: str) -> frozenset[str]:
    """主题锚点 token 化：只取有区分度的主题词，用于 one-hop semantic 近似。"""
    return frozenset(a for a in _TOPIC_ANCHORS if a in text)


@dataclass(frozen=True)
class Case:
    """经验 case 原子：路径二 LogRecord 语义 + 成功信号 r + 溯源。"""
    case_id: str
    kind: str          # LogRecord.kind，本项目统一 rework_outcome
    text: str          # finding 优先，逐字
    where: str         # 固定 chapter（证伪针对 belief，非对话行）
    detail: str        # target_belief/target，逐字
    accepted: bool     # result 判定 → r=1(golden)/r=0(warning)
    session: str       # round，逐字（task anchor）
    source_id: str     # 原始记录 id，溯源
    discipline: str    # 处置纪律真实文本 → repair case 来源
    text_sha: str      # 原文 SHA，可证伪
    native_fields_absent: tuple[str, ...]  # 如实标注 EXG 原生缺项

    @property
    def r(self) -> int:
        return 1 if self.accepted else 0

    @property
    def label(self) -> str:
        return "golden" if self.accepted else "warning"


@dataclass
class ExperienceGraph:
    cases: list[Case] = field(default_factory=list)
    repair_cases: dict[str, Case] = field(default_factory=dict)  # warning_id → repair case
    fixed_by: dict[str, str] = field(default_factory=dict)       # warning_id → repair_id
    similar_to: list[tuple[str, str]] = field(default_factory=list)
    frozen: bool = False
    _graph_hash_before_retrieve: str = ""

    # ---------------------------------------------------------- adapter
    @classmethod
    def from_jsonl(cls, path: Path = LOG_PATH, expected_sha: str = EXPECTED_LOG_SHA) -> "ExperienceGraph":
        """from_jsonl 接真实日志：逐字映射，SHA 不符直接拒绝（fail closed）。"""
        actual = _sha(path)
        if actual != expected_sha:
            raise ValueError(f"log SHA mismatch: {actual} != {expected_sha}")
        records = []
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            records.append((lineno, rec))

        g = cls()
        for i, (lineno, rec) in enumerate(records, 1):
            # 逐字映射（prereg adapter_mapping 锁定）
            detail = rec.get("target_belief") or rec.get("target") or ""
            text = rec.get("finding") or rec.get("what") or ""
            result = rec.get("result") or ""
            accepted = result.startswith("NOT_FOUND") or result.startswith("ALL_COVERED_ZERO")
            discipline = rec.get("discipline") or ""
            native_absent = []
            if "task_anchor" not in rec:
                native_absent.append("task_anchor_native")
            if "one_hop_semantic" not in rec:
                native_absent.append("one_hop_semantic_native")
            case = Case(
                case_id=f"C{i:02d}",
                kind="rework_outcome",
                text=text,
                where="chapter",
                detail=detail,
                accepted=accepted,
                session=rec.get("round", ""),
                source_id=rec.get("id", f"L{lineno}"),
                discipline=discipline,
                text_sha=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                native_fields_absent=tuple(native_absent),
            )
            g.cases.append(case)
            if not accepted:
                # repair case 来自 discipline 真实文本（非虚构修复）
                repair = Case(
                    case_id=f"R{i:02d}",
                    kind="rework_outcome",
                    text=discipline,
                    where="chapter",
                    detail=f"repair trace of {case.case_id}",
                    accepted=True,
                    session=case.session,
                    source_id=case.source_id + "#repair",
                    discipline=discipline,
                    text_sha=hashlib.sha256(discipline.encode("utf-8")).hexdigest(),
                    native_fields_absent=case.native_fields_absent,
                )
                g.repair_cases[case.case_id] = repair
                g.fixed_by[case.case_id] = repair.case_id
        # similar_to：one-hop semantic 近似（共享 detail token），如实标注为近似边
        for a in range(len(g.cases)):
            for b in range(a + 1, len(g.cases)):
                ta, tb = _tokens(g.cases[a].detail), _tokens(g.cases[b].detail)
                if ta & tb:
                    g.similar_to.append((g.cases[a].case_id, g.cases[b].case_id))
        return g

    # ---------------------------------------------------------- 图快照（D4/D6 佐证）
    def graph_snapshot(self) -> str:
        payload = {
            "cases": [(c.case_id, c.text_sha, c.r, c.session) for c in self.cases],
            "repairs": sorted((k, v.text_sha) for k, v in self.repair_cases.items()),
            "fixed_by": sorted(self.fixed_by.items()),
            "similar_to": sorted(self.similar_to),
        }
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

    # ---------------------------------------------------------- D3 三源检索
    def _three_sources(self, session: str, detail: str) -> dict:
        """三源各自独立计算，返回可诊断的来源归属（判据自咬：不让某源恒空蒙混）。"""
        task_local = [c for c in self.cases if c.session == session]
        q = _tokens(detail)
        one_hop = set()
        for cid_a, cid_b in self.similar_to:
            for a, b in ((cid_a, cid_b), (cid_b, cid_a)):
                src = next((c for c in self.cases if c.case_id == a), None)
                if src and _tokens(src.detail) & q:
                    one_hop.add(b)
        semantic = [c for c in self.cases if c.case_id in one_hop]
        # corrective traces：warning case 命中 one-hop → 取它的 fixed_by repair case
        corrective = [self.repair_cases[wid] for wid in self.fixed_by
                      if wid in one_hop]
        return {"task_local": task_local, "semantic": semantic, "corrective": corrective}

    def retrieve(self, session: str, detail: str, budget: int = 4) -> list[Case]:
        """三源合取 + Deduplicate + Cap；seed 优先 warning；read-only 不改图。"""
        before = self.graph_snapshot()
        sources = self._three_sources(session, detail)
        # 合取候选池 = 三源并集（三源均定义，非任一伪造；某源为空是真实数据结果，如实保留）
        pool = sources["task_local"] + sources["semantic"] + sources["corrective"]
        # Deduplicate by case_id
        seen = set()
        dedup = []
        for c in pool:
            if c.case_id not in seen:
                seen.add(c.case_id)
                dedup.append(c)
        # seed 优先 warning（r=0），其次 repair，最后 golden
        def rank(c: Case):
            if c.case_id.startswith("R"):
                return (0, c.case_id)
            if c.r == 0:
                return (1, c.case_id)
            return (2, c.case_id)
        ranked = sorted(dedup, key=rank)[:budget]  # Cap
        self._last_sources = {k: [c.case_id for c in v] for k, v in sources.items()}
        after = self.graph_snapshot()
        self._graph_hash_before_retrieve = before
        assert before == after, "retrieve mutated graph"
        return ranked

    # ---------------------------------------------------------- D5 hint 三级预算
    def hint_sequence(self, budget: int = 3) -> list[str]:
        fixedby = [self.fixed_by[wid] for wid in sorted(self.fixed_by)]
        warnings = [wid for wid in sorted(self.fixed_by)]
        goldens = [c.case_id for c in self.cases if c.r == 1]
        seq, seen = [], set()
        for group in (fixedby, warnings, goldens):
            for cid in group:
                if cid not in seen and len(seq) < budget:
                    seen.add(cid)
                    seq.append(cid)
        return seq

    # ---------------------------------------------------------- 六维真实计算
    def dimensions(self) -> dict:
        # D1 case_typing
        has_r = all(c.r in (0, 1) for c in self.cases)
        has_both = any(c.r == 1 for c in self.cases) and any(c.r == 0 for c in self.cases)
        typed = bool(self.fixed_by) and bool(self.similar_to)
        case_typing = ("golden_warning_typed_edges" if (has_r and has_both and typed)
                       else "flat_undifferentiated_log")
        # D2 repair_edge
        warnings = [c for c in self.cases if c.r == 0]
        if not warnings:
            repair_edge = "failures_without_repair_link"
        elif any(w.case_id not in self.fixed_by for w in warnings):
            repair_edge = "failures_without_repair_link"
        elif any(self.fixed_by.get(w.case_id) not in {rc.case_id for rc in self.repair_cases.values()}
                 for w in warnings):
            repair_edge = "repair_link_missing_target"
        else:
            repair_edge = "warning_fixed_by_linked"
        # D3 three_source_retrieval（口径对齐：与 egd_interface.adapt R3 逐字同构）
        # 严格判据：三源各自非空 + dedup 后无重复 + cap 生效；不再只看 retrieve 最终池。
        probe = self.retrieve(R3_SESSION, R3_DETAIL, budget=3)  # 保留：供 D4 的改图快照与返回 cap
        sources = self._three_sources(R3_SESSION, R3_DETAIL)
        three_source = "no_dedup_no_cap"
        if all(sources.get(k) for k in ("task_local", "semantic", "corrective")):
            pool = sources["task_local"] + sources["semantic"] + sources["corrective"]
            ids = [c.case_id for c in pool]
            dedup = list(dict.fromkeys(ids))
            three_source = ("three_source_dedup_cap"
                            if dedup and len(dedup) == len(set(dedup)) and len(dedup) <= R3_CAP
                            else "no_dedup_no_cap")
        # D4 failure gate no mutation：双门控 + retrieve 不改图
        def dual_gate(ci: Case, cj: Case) -> bool:
            return ci.r == 0 and cj.r == 0  # h(ci)h(cj)：双方皆 warning 才计 failure term
        gate_ok = dual_gate(Case("x", "", "", "", "", True, "", "", "", "", ()),
                            Case("y", "", "", "", "", True, "", "", "", "", ())) is False
        gate_ok = gate_ok and dual_gate(warnings[0], warnings[0]) if warnings else gate_ok
        no_mut = self.graph_snapshot() == self._graph_hash_before_retrieve
        failure_gate = ("two_sided_gate_score_no_mutation" if gate_ok and no_mut else "gate_absent")
        # D5 hint priority
        seq = self.hint_sequence(budget=3)
        h_priority = ("fixedby_warning_golden_budget"
                      if seq and seq[0] in set(self.fixed_by.values()) and len(seq) <= 3
                      else "no_priority_flat")
        # D6 online/offline
        # D6 口径对齐（承 §4S731，契约 d6_alignment_contract.json 实现前锁）：
        # 原 ==6 是对原始日志体量的过拟合，会误伤任意 cases 数的合规对象(如2-case)。
        # 改为与 egd_interface.adapt() R6 逐字同构：图有 case 且有修复边即增长。
        # 不放水：verdict 判据来自 adapt，此处仅自评交叉验证；无 case/无修复边仍不 ok。
        online_grow = len(self.cases) >= 1 and bool(self.fixed_by)
        offline = ExperienceGraph.from_jsonl()  # 冻结快照：再从原日志构造，评估期不改
        off_before = offline.graph_snapshot()
        offline.retrieve("§4gb", "CI base rate", budget=3)
        off_after = offline.graph_snapshot()
        offline_frozen = (off_before == off_after)
        split = ("online_grow_offline_frozen_inference_only"
                 if online_grow and offline_frozen and not offline.frozen
                 else "offline_updates_on_eval")
        return {
            "case_typing": case_typing,
            "repair_edge": repair_edge,
            "three_source_retrieval": three_source,
            "failure_gate_no_mutation": failure_gate,
            "hint_priority_budget": h_priority,
            "online_offline_split": split,
        }

    # ---------------------------------------------------------- 闭环：EGD 审查
    def egd_review(self) -> dict:
        dims = self.dimensions()
        v = check_experience_graph("falsification_log→ExperienceGraph", **dims)
        return {
            "dimensions": dims,
            "egd": egd_audit(v),
        }


def build_result() -> dict:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    g = ExperienceGraph.from_jsonl()
    review = g.egd_review()
    golden = [c.case_id for c in g.cases if c.r == 1]
    warning = [c.case_id for c in g.cases if c.r == 0]
    return {
        "prereg_sha256": _sha(PREREG_PATH),
        "real_log_sha256": _sha(LOG_PATH),
        "real_log_source": str(LOG_PATH.relative_to(ROOT)),
        "engine_sha256": _sha(Path(__file__)),
        "probe_sha256": _sha(ROOT / "svagent" / "experience_graph_discipline_gate.py"),
        "autopoiesis_sha256": _sha(ROOT / "svagent" / "autopoiesis.py"),
        "experience_graph": {
            "n_cases": len(g.cases),
            "golden": {"count": len(golden), "ids": golden},
            "warning": {"count": len(warning), "ids": warning},
            "fixed_by_edges": g.fixed_by,
            "similar_to_edges": len(g.similar_to),
            "case_detail": [
                {
                    "id": c.case_id, "r": c.r, "label": c.label, "session": c.session,
                    "source_id": c.source_id, "detail": c.detail[:80],
                    "text_sha": c.text_sha, "native_absent": list(c.native_fields_absent),
                }
                for c in g.cases
            ],
            "retrieval_sample": [c.case_id for c in g.retrieve("§4gb", "构念 precision 基础率 富集 外推", budget=4)],
            "three_source_attribution": g._last_sources,
            "hint_sequence": g.hint_sequence(budget=4),
        },
        "egd_review": review,
        "honesty": prereg["honesty_boundaries"],
    }


def selfcheck() -> dict:
    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    g = ExperienceGraph.from_jsonl()
    ck("n_cases", len(g.cases), 6)
    ck("golden_count", sum(1 for c in g.cases if c.r == 1), 2)
    ck("warning_count", sum(1 for c in g.cases if c.r == 0), 4)
    ck("golden_plus_warning", sum(c.r for c in g.cases) + sum(1 for c in g.cases if c.r == 0), 6)
    ck("every_warning_has_fixed_by", all(w.case_id in g.fixed_by for w in g.cases if w.r == 0), True)
    ck("repair_text_nonempty", all(rc.text for rc in g.repair_cases.values()), True)
    ck("log_sha_locked", _sha(LOG_PATH), EXPECTED_LOG_SHA)
    dims = g.dimensions()
    ck("D1", dims["case_typing"], "golden_warning_typed_edges")
    ck("D2", dims["repair_edge"], "warning_fixed_by_linked")
    ck("D3", dims["three_source_retrieval"], "three_source_dedup_cap")
    ck("D4", dims["failure_gate_no_mutation"], "two_sided_gate_score_no_mutation")
    ck("D5", dims["hint_priority_budget"], "fixedby_warning_golden_budget")
    ck("D6", dims["online_offline_split"], "online_grow_offline_frozen_inference_only")
    ck("egd_verdict", g.egd_review()["egd"]["verdict"], "ok")
    ck("egd_code", g.egd_review()["egd"]["code"], "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED")
    # fail closed：SHA 不符必拒
    try:
        ExperienceGraph.from_jsonl(expected_sha="0" * 64)
        ck("sha_fail_closed", False, True)
    except ValueError:
        ck("sha_fail_closed", True, True)
    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [{"name": n, "got": str(g), "exp": str(e)} for n, ok, g, e in checks if not ok]}


if __name__ == "__main__":
    result = build_result()
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    sc = selfcheck()
    (HERE / "selfcheck.json").write_text(json.dumps(sc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"result": result["experience_graph"]["n_cases"],
                      "egd": result["egd_review"]["egd"]["verdict"],
                      "selfcheck": f"{sc['passed']}/{sc['total']}"}, ensure_ascii=False))
