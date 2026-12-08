"""逻辑/偏差构念分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；MCA-CognitiveBiasDatasets 一手实证解析 + 认知偏差借鉴，见
COGNITIVE_BIAS_BORROWING_20261208.md）：

一手事实：仓库名 "CognitiveBiasDatasets"，但 6 个文件真实内容是 GRE/LSAT/SHS
597 道逻辑推理单选题（critical reasoning），全库无认知偏差标注、无 paired
condition、无 trigger 对照、无 ground-truth 偏差标签；questions1/2.csv 名为
csv 实为 XLSX。

借鉴内核：把"逻辑推理能力"当"认知偏差倾向"是构念混淆（construct conflation）。
CogBias（arXiv:2604.01366）明确区分 cognitive bias（对可计算真值的系统偏离）
与 evaluation bias（position/verbosity 等评估伪影）；本仓 construct_validity_probe
管评估集标签泄漏/表面特征，非"能力 vs 偏差构念分离"。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 LBC.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag LBC_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("LBC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 构念分离
    "constructs_separated": ("LBC.CONSTRUCTS_SEPARATED", "分离逻辑能力与偏差倾向——不混为一谈"),
    "construct_conflated": ("LBC.CONSTRUCT_CONFLATED", "把逻辑题正确率当偏差倾向——构念混淆"),
    # A2 偏差测量的三要件
    "bias_measurable": ("LBC.BIAS_MEASURABLE", "有paired条件+trigger对照+真值——偏差可测"),
    "bias_unmeasurable": ("LBC.BIAS_UNMEASURABLE", "缺对照/真值——偏差不可从题库推得"),
    # A3 数据集名实一致
    "name_matches_content": ("LBC.NAME_MATCHES_CONTENT", "数据集名与内容一致——可复现"),
    "name_content_mismatch": ("LBC.NAME_CONTENT_MISMATCH", "名为偏差集实为逻辑题——名实不符"),
    # A4 裸答vs偏差框架
    "framing_tested": ("LBC.FRAMING_TESTED", "测裸答vs偏差框架翻转——区分能力与偏差"),
    "framing_untested": ("LBC.FRAMING_UNTESTED", "未测框架翻转——无法归因"),
    # A5 格式可复现
    "format_reproducible": ("LBC.FORMAT_REPRODUCIBLE", "数据格式名实一致——可复现"),
    "format_disguised": ("LBC.FORMAT_DISGUISED", "扩展名与真实格式不符——复现缺陷"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "LBC.CONSTRUCT_CONFLATED", "LBC.BIAS_UNMEASURABLE", "LBC.NAME_CONTENT_MISMATCH",
    "LBC.FRAMING_UNTESTED", "LBC.FORMAT_DISGUISED"))


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class _R:
    code: str
    def as_dict(self) -> dict:
        return {"code": self.code}


def _is_bool(x) -> bool:
    return type(x) is bool


def check_separated(subject: str, separated: bool) -> _R:
    if not _is_bool(separated):
        return _R(_A["invalid"][0])
    return _R(_A["constructs_separated"][0] if separated else _A["construct_conflated"][0])


def check_measurable(subject: str, paired: bool, trigger_control: bool, groundtruth: bool) -> _R:
    if not all(_is_bool(x) for x in (paired, trigger_control, groundtruth)):
        return _R(_A["invalid"][0])
    return _R(_A["bias_measurable"][0] if (paired and trigger_control and groundtruth)
              else _A["bias_unmeasurable"][0])


def check_name_content(subject: str, matches: bool) -> _R:
    if not _is_bool(matches):
        return _R(_A["invalid"][0])
    return _R(_A["name_matches_content"][0] if matches else _A["name_content_mismatch"][0])


def check_framing(subject: str, tested: bool) -> _R:
    if not _is_bool(tested):
        return _R(_A["invalid"][0])
    return _R(_A["framing_tested"][0] if tested else _A["framing_untested"][0])


def check_format(subject: str, extension_matches: bool) -> _R:
    if not _is_bool(extension_matches):
        return _R(_A["invalid"][0])
    return _R(_A["format_reproducible"][0] if extension_matches else _A["format_disguised"][0])


def audit(subject: str, *, separated: bool = True, paired: bool = True,
          trigger_control: bool = True, groundtruth: bool = True,
          name_matches: bool = True, framing_tested: bool = True,
          extension_matches: bool = True) -> dict:
    checks = {
        "A1_separated": check_separated(subject, separated),
        "A2_measurable": check_measurable(subject, paired, trigger_control, groundtruth),
        "A3_name_content": check_name_content(subject, name_matches),
        "A4_framing": check_framing(subject, framing_tested),
        "A5_format": check_format(subject, extension_matches),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "LBC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_conflated_detected": check_separated("sc1", False).code == "LBC.CONSTRUCT_CONFLATED",
        "A2_unmeasurable_detected": check_measurable("sc2", True, False, True).code == "LBC.BIAS_UNMEASURABLE",
        "A3_mismatch_detected": check_name_content("sc3", False).code == "LBC.NAME_CONTENT_MISMATCH",
        "A4_framing_untested_detected": check_framing("sc4", False).code == "LBC.FRAMING_UNTESTED",
        "A5_disguised_detected": check_format("sc5", False).code == "LBC.FORMAT_DISGUISED",
        "A1_clean": check_separated("sc1c", True).code == "LBC.CONSTRUCTS_SEPARATED",
        "A2_clean": check_measurable("sc2c", True, True, True).code == "LBC.BIAS_MEASURABLE",
        "A5_clean": check_format("sc5c", True).code == "LBC.FORMAT_REPRODUCIBLE",
        "literal_enum_rejected": check_separated("sc6", "yes").code == "LBC.INVALID_INPUT",
        "int_as_bool_rejected": check_framing("sc7", 1).code == "LBC.INVALID_INPUT",
        "audit_gap_detected": audit("sc8", separated=False, paired=False, name_matches=False,
                                    framing_tested=False, extension_matches=False)["ok"] is False,
        "audit_clean": audit("sc9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "LBC_PROBE_SCORED" if ok else "LBC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
