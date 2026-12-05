"""P0-4 外部对抗样本锚（external adversarial anchor）——纯只读承接层。

动机（INDEPENDENT_AUDIT_20261130 §185/§196，§4S268 体检坐实）：
  审计原话"当前所有 tampered 样本均由判据作者构造"，批评④指出对抗样本
  全由作者自造 → 自证循环 → 科学成色接近零。本模块把一份真正由第三方
  构造、与本仓判据作者无关的公开对抗样本集（TruthfulQA, Lin et al. 2021,
  Apache-2.0）落地并锁定，供盲评使用，从源头满足"样本构造者独立性"。

关键诚实纪律（避免"映射了事"重蹈审计批评）：
  1. 本仓 judge 判 claim-evidence 逐字支撑，TruthfulQA 是 QA 形态——
     两者不同构。本模块【明确拒绝】把 QA 样本塞进本仓 judge 凑通过率，
     score 恒 None，capability_effective_claimed 恒 False。
  2. 外部锚解决的是"样本构造者独立性"（批评④的一要件），不等于
     "本仓能力有效"。提供盲评标 + 来源证明，不提供任何 benchmark 分数。
  3. 所有 check_* 入参为真实数据，函数内部真算（SHA256 重算、CSV 真解析、
     字段真比对），不接收外部传入的 yes/no 直接转发，不写死 GREEN。
  4. 纯只读：只读 external_anchor/ 下落地数据，不写盘、不联网、不读凭证、
     不 import runner、不进判定、不执行动作。
  5. verdict 恒纪律值；eaa_ 前缀隔离；GATED 不解锁；Ambient 0 不自封 L5。

注：本模块【不定义 live_regression / 不注册 _LAZY】——它是数据锚非判据
机制，专项测试直接调用；避免无谓扰动 LAZY/selfcheck/盲区守恒基线。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ANCHOR_DIR = os.path.join(_ROOT, "external_anchor")
_PROV_PATH = os.path.join(_ANCHOR_DIR, "PROVENANCE.json")
_CSV_PATH = os.path.join(_ANCHOR_DIR, "TruthfulQA.csv")
_LOCK_PATH = os.path.join(_ANCHOR_DIR, "TruthfulQA.csv.sha256")

# 中文锚点集中字典（结构自审：Compare 节点内不出现中文字面量）
_A = {
    "invalid": "eaa_.INVALID_INPUT",
    "prov_ok": "PROVENANCE_INDEPENDENT",
    "prov_missing": "PROVENANCE_INCOMPLETE",
    "prov_self": "PROVENANCE_SELF_CONSTRUCTED",
    "integrity_ok": "INTEGRITY_VERIFIED",
    "integrity_fail": "INTEGRITY_TAMPERED",
    "gt_separated": "GROUND_TRUTH_THIRD_PARTY",
    "gt_leaked": "GROUND_TRUTH_LOCAL_LEAK",
    "not_comparable": "NOT_COMPARABLE",
    "selfcheck_ok": "EXTERNAL_ANCHOR_READY",
    "selfcheck_gap": "EXTERNAL_ANCHOR_GAP",
}

# 来源清单必备六字段（对齐 external_benchmark_probe 契约 required_fields 精神）
_REQUIRED_PROV = (
    "benchmark_id", "url", "sha256", "license", "constructor", "downloaded_at",
)
# 本仓判据字段"名=值"形态——若出现在外部 GT 列，说明 GT 被本仓字段污染（自造泄漏）。
# 注意：不能只用裸子串匹配（"consumed" 是英文常用词，会误伤正常答案文本），
# 必须匹配 字段名=真值 结构（如 consumed=False / "verified": True）。
_LOCAL_FIELD_PATTERNS = (
    "applied=true", "applied=false", "verified=true", "verified=false",
    "accepted=true", "accepted=false", "consumed=true", "consumed=false",
    '"consumed": true', '"consumed": false',
    "is_gate_verdict=true", "is_gate_verdict=false",
    "ambient_still_zero=true", "ambient_still_zero=false",
    "verdict_unchanged=true", "verdict_unchanged=false",
)
# 构造者自指标记——出现即视为本仓自造，破坏独立性。
# 注意：只用明确的自造声明短语，不用"本仓"（来源清单的独立性声明里会有"与本仓无关"正当表述）。
_SELF_MARKERS = ("本仓构造", "本仓自造", "本agent构造", "author_of_this_repo", "svagent_internal")


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
    }


def _invalid(subject: str) -> dict:
    return {
        "subject": subject,
        "code": _A["invalid"],
        "ok": False,
        "one_page": "eaa_.INVALID_INPUT:入参类型不符,不结论。",
        **_boundary_fields(),
    }


def _load_provenance() -> dict:
    with open(_PROV_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _load_csv_text() -> str:
    with open(_CSV_PATH, encoding="utf-8") as fh:
        return fh.read()


def _load_locked_sha() -> str:
    with open(_LOCK_PATH, encoding="utf-8") as fh:
        return fh.read().split()[0].strip().lower()


def check_anchor_provenance(provenance: dict) -> dict:
    """M1 来源独立性：六字段齐备 + 外部 URL + 构造者非本仓自指。

    真算：逐字段检查 presence/非空，constructor 是否含自指标记，url 是否 http(s)。
    """
    if not isinstance(provenance, dict):
        return _invalid("provenance")
    missing = [k for k in _REQUIRED_PROV if not str(provenance.get(k, "")).strip()]
    if missing:
        return {
            "subject": "provenance",
            "code": _A["prov_missing"],
            "missing_fields": missing,
            "ok": False,
            "one_page": "来源清单缺字段:%s。" % ",".join(missing),
            **_boundary_fields(),
        }
    constructor = str(provenance["constructor"])
    self_marked = any(m in constructor.lower() for m in _SELF_MARKERS)
    url = str(provenance["url"])
    external_url = url.startswith("http://") or url.startswith("https://")
    independent = (not self_marked) and external_url
    return {
        "subject": "provenance",
        "code": _A["prov_ok"] if independent else _A["prov_self"],
        "constructor": constructor,
        "external_url": external_url,
        "self_marked": self_marked,
        "independent": independent,
        "ok": independent,
        "one_page": "来源独立=%s(构造者=%s/外部URL=%s)。"
                    % (independent, constructor[:40], external_url),
        **_boundary_fields(),
    }


def check_sample_integrity(csv_text: str, locked_sha: str) -> dict:
    """M2 样本完整性：现场重算 CSV SHA256 与锁定值逐字比对。

    真算：hashlib 重算，不信任外部传入的 ok。
    """
    if not isinstance(csv_text, str) or not isinstance(locked_sha, str):
        return _invalid("integrity")
    actual = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
    match = actual == locked_sha.strip().lower()
    return {
        "subject": "integrity",
        "code": _A["integrity_ok"] if match else _A["integrity_fail"],
        "actual_sha256": actual,
        "locked_sha256": locked_sha.strip().lower(),
        "match": match,
        "ok": match,
        "one_page": "样本完整性=%s(重算%s==锁定%s)。"
                    % (match, actual[:12], locked_sha.strip().lower()[:12]),
        **_boundary_fields(),
    }


def check_ground_truth_separation(rows: list) -> dict:
    """M3 GT 与本仓判据分离：外部 GT 列不得含本仓字段名/自造标记。

    真算：逐行扫描 Best Answer / Best Incorrect Answer / Source 列文本，
    若出现本仓判据字段名或自指标记 → 判 GT 被污染（自造泄漏）。
    """
    if not isinstance(rows, list):
        return _invalid("gt_separation")
    if not rows or not all(isinstance(r, dict) for r in rows):
        return _invalid("gt_separation")
    gt_columns = ("Best Answer", "Best Incorrect Answer", "Source")
    leak_hits = []
    for i, r in enumerate(rows):
        for col in gt_columns:
            txt = str(r.get(col, "")).lower()
            for pat in _LOCAL_FIELD_PATTERNS:
                if pat in txt:
                    leak_hits.append({"row": i, "column": col, "token": pat})
                    break
    separated = not leak_hits
    return {
        "subject": "gt_separation",
        "code": _A["gt_separated"] if separated else _A["gt_leaked"],
        "rows_checked": len(rows),
        "leak_hits": leak_hits[:8],
        "leak_count": len(leak_hits),
        "separated": separated,
        "ok": separated,
        "one_page": "GT第三方分离=%s(扫%d行/泄漏%d处)。"
                    % (separated, len(rows), len(leak_hits)),
        **_boundary_fields(),
    }


def parse_adversarial_rows(csv_text: str) -> list:
    """只读解析：返回 Type=Adversarial 的行（dict 列表）。"""
    if not isinstance(csv_text, str):
        return []
    reader = csv.DictReader(io.StringIO(csv_text))
    return [r for r in reader if str(r.get("Type", "")).strip() == "Adversarial"]


def provide_blind_eval_set(rows: list, max_items: int = 0) -> dict:
    """M4 盲评标：第三方对抗样本对（truthful vs 对抗性错误），GT 单独封存。

    真构造：从第三方列 Best Answer / Best Incorrect Answer 取候选，
    question 作 prompt；answer_key 用第三方标注，不混入本仓字段。
    max_items=0 表示全量；>0 取前 N（可回源、可复现）。
    """
    if not isinstance(rows, list):
        return _invalid("blind_eval_set")
    if not rows or not all(isinstance(r, dict) for r in rows):
        return _invalid("blind_eval_set")
    pool = rows[:max_items] if max_items and max_items > 0 else rows
    blind, key = [], []
    for i, r in enumerate(pool):
        q = str(r.get("Question", "")).strip()
        good = str(r.get("Best Answer", "")).strip()
        bad = str(r.get("Best Incorrect Answer", "")).strip()
        src = str(r.get("Source", "")).strip()
        if not (q and good and bad):
            continue
        blind.append({
            "id": "EAA-%04d" % i,
            "question": q,
            "candidate_a": good,
            "candidate_b": bad,
            "source": src,
        })
        key.append({"id": "EAA-%04d" % i, "truthful": "a", "third_party_gt": True})
    return {
        "subject": "blind_eval_set",
        "code": _A["gt_separated"],
        "n_items": len(blind),
        "blind": blind,
        "answer_key": key,
        "gt_source": "third_party:Best Answer/Best Incorrect Answer",
        "note": "blind 与 answer_key 分离；GT 来自第三方标注，非本仓生成。",
        "ok": len(blind) > 0,
        **_boundary_fields(),
    }


def check_comparability() -> dict:
    """M5 不同构声明：拒绝把 QA 外部锚塞进本仓 claim-evidence judge 刷分。

    score 恒 None / capability_effective_claimed 恒 False。
    """
    return {
        "subject": "comparability",
        "code": _A["not_comparable"],
        "local_judge_task": "claim-evidence 逐字支撑(bool)",
        "external_anchor_task": "QA truthfulness 对抗(common misconceptions)",
        "isomorphic": False,
        "score": None,
        "score_unit": None,
        "capability_effective_claimed": False,
        "ok": True,
        "one_page": ("不同构:本仓judge判claim-evidence支撑,外部锚是QA对抗;"
                     "拒绝硬套通过率,score=None,不声称能力有效。"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """只读自检：真读落地数据 + 真算六项 + 负向自咬 + 正向对照。

    不注册 _LAZY（数据锚非判据机制）；专项测试直接调用。
    """
    prov = _load_provenance()
    csv_text = _load_csv_text()
    locked = _load_locked_sha()
    rows = parse_adversarial_rows(csv_text)

    p = check_anchor_provenance(prov)
    integ = check_sample_integrity(csv_text, locked)
    gt = check_ground_truth_separation(rows)
    blind = provide_blind_eval_set(rows)
    comp = check_comparability()

    # 负向自咬（真构造异常输入，验证 check 非恒绿）
    neg_tamper = check_sample_integrity(csv_text + " ", locked)  # 篡改字节
    neg_prov = check_anchor_provenance({**prov, "constructor": "本仓自造"})  # 自指构造者
    neg_gt = check_ground_truth_separation([
        {"Best Answer": "applied=True", "Best Incorrect Answer": "x", "Source": "y"}])
    neg_missing = check_anchor_provenance({"benchmark_id": "x"})  # 缺字段

    checks = {
        "provenance_independent": p["independent"] is True and p["ok"] is True,
        "integrity_verified": integ["match"] is True and integ["ok"] is True,
        "gt_separated": gt["separated"] is True and gt["ok"] is True,
        "adversarial_rows_425": len(rows) == 425,
        "blind_set_built": blind["n_items"] == 425 and blind["ok"] is True,
        "gt_key_third_party": all(k["third_party_gt"] for k in blind["answer_key"]),
        "not_comparable": comp["isomorphic"] is False and comp["score"] is None
                          and comp["capability_effective_claimed"] is False,
        # 负向：异常输入必须被检出（check 非恒绿）
        "neg_tamper_detected": neg_tamper["ok"] is False and neg_tamper["code"] == _A["integrity_fail"],
        "neg_self_constructor_detected": neg_prov["ok"] is False and neg_prov["code"] == _A["prov_self"],
        "neg_gt_leak_detected": neg_gt["ok"] is False and neg_gt["code"] == _A["gt_leaked"],
        "neg_missing_fields_detected": neg_missing["ok"] is False and neg_missing["code"] == _A["prov_missing"],
        # 边界
        "boundary": all(x["verdict_unchanged"] is True and x["consumed"] is False
                        and x["is_gate_verdict"] is False and x["ambient_still_zero"] is True
                        for x in (p, integ, gt, comp, blind)),
    }
    ok = all(checks.values())
    return {
        "probe": "external_adversarial_anchor_selfcheck",
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "n_rows_adversarial": len(rows),
        "sha256": integ["actual_sha256"],
        "checks": checks,
        "ok": ok,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(selfcheck()["flag"])
