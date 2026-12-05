"""语料完备性与写入并发守卫体检探针（CCG）—— 只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-04 一手精研 Anthropic knowledge-wiki，见 VERIFICATION_AGENT_QCP_
KBWIKI_DEEP_READ_20261204.md）：
- prompts/lead_system.md：某批抽取失败「ends the run before any later phase,
  because a wiki built from part of the corpus answers as if the missing documents
  said nothing」——缺批即整轮停，禁止用部分语料建库作答；失败后 runner-up 仅重试
  一次，resolver/organizer 失败只记录不重试；organizer 仅在≥1 analyzer 返回时启动。
- analyzer_system.md / organizer_system.md：write-read-back 三轮仍不落地则另档
  链接（facts never left only in summary）；每源文档 single-writer path；并发
  shared page 会丢写（仓库 README 承认约 5% 行丢失）；不支持格式要 loud fail，
  静默跳过的加载器会让 wiki「looks complete but is not」；不可删除/整文件重写
  （防并发丢写），合并与 MOVED TO stub 由 organizer 独占；SKILL.md frontmatter
  禁含 claude/anthropic 词（命名边界）；每个文件 <100KB。
- notebook cell7/cell19：normalize_any 每类型一分支，PDF/Word/Excel/PPT/邮件；
  对手方 Office 文件是 untrusted input，须在容器转换；build 期 25 extractor/
  25 analyzer/1 resolver/1 organizer；resolver RESOLVE_LIMIT=10，记录 resolved 9/
  confirmed unresolvable 1/left known gaps 303。
- Aria arXiv:2607.06341 safe_command hook：禁 build/rm，防 agent 自编译产生
  stale .vo/.glob/.vos 污染增量构建状态；harness 每轮已 type-check，agent 无需自己 build。
- CLEVER 审计 arXiv:2605.23772：对基准静态检查规格、排除空真、修复缺陷后重估上限。

本仓去重（全仓 grep 一手核验，见深读报告）：
  evidence_chain 管取证快照/路径 containment，非语料批次完备性；
  build 残留/token 红线由生产级审计流程管，非本探针语义；
  corpus_level_guard 存在但按命名与 prereg 属「语料级守卫」另一语义，本探针
  编译的是「知识库构建期批次完备性 + 并发写入落地 + 不支持格式大声失败」交接面，
  与之不重叠（见深读报告的逐条对照）；全仓 grep 'partial.*corpus'/'缺批' 零命中。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CCG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CCG_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM_FMT = frozenset({"supported", "unsupported"})

_A = {
    "invalid": ("CCG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag,不体检"),
    # C1 缺批终止
    "batch_closed": ("CCG.BATCH_CLOSED", "每批抽取成功或失败即整轮停——无缺页知识库冒充完整"),
    "partial_corpus_built": ("CCG.PARTIAL_CORPUS_BUILT", "有批失败仍继续建库/作答——部分语料冒充全量"),
    # C2 runner-up 重试纪律
    "retry_bounded": ("CCG.RETRY_BOUNDED", "抽取失败仅重试一次,resolver/organizer不重试——重试有界"),
    "retry_unbounded": ("CCG.RETRY_UNBOUNDED", "无限重试或失败阶段乱重试——掩盖真实失败"),
    # C3 大声失败
    "loud_fail": ("CCG.LOUD_FAIL", "不支持格式大声失败,不静默跳过——库不会看起来完整实缺"),
    "silent_skip": ("CCG.SILENT_SKIP", "不支持格式静默跳过——缺页被当空内容"),
    # C4 事实不只在摘要
    "facts_persisted": ("CCG.FACTS_PERSISTED", "事实落盘到文件,不只留摘要——写入可持久"),
    "facts_summary_only": ("CCG.FACTS_SUMMARY_ONLY", "事实只在agent摘要里——下一会话取不到"),
    # C5 并发单写者/读回合并
    "concurrent_safe": ("CCG.CONCURRENT_SAFE", "单写者路径+写后读回+覆盖merge+不成另档——并发不丢事实"),
    "concurrent_loss": ("CCG.CONCURRENT_LOSS", "共享页并发覆盖不读回不merge——静默丢写"),
    # C6 不删/不整文件重写
    "add_not_reshape": ("CCG.ADD_NOT_RESHAPE", "analyzer只加不改,合并/重命名由organizer独占——防并发丢写"),
    "reshaped_in_parallel": ("CCG.RESHAPED_IN_PARALLEL", "并发期删除/整文件重写/重命名——同伴工作被吞"),
    # C7 build 污染防护
    "build_isolated": ("CCG.BUILD_ISOLATED", "build/产物不入库,禁agent自编译——增量态不被污染"),
    "build_pollution": ("CCG.BUILD_POLLUTION", "构建产物/编译缓存污染交付——stale态冒充干净"),
    # C8 不可信输入转换隔离
    "untrusted_converted": ("CCG.UNTRUSTED_CONVERTED", "对手方Office文件按不可信输入容器转换——恶意文档不外溢"),
    "untrusted_raw": ("CCG.UNTRUSTED_RAW", "不可信文档直接解析——畸形文件可伤宿主"),
    # C9 命名/体积边界
    "naming_size_bound": ("CCG.NAMING_SIZE_BOUND", "节点名不用保留词,单文件有上限——可发现且不超限"),
    "naming_size_breach": ("CCG.NAMING_SIZE_BREACH", "保留词命名或单文件超限——不可发现/查询过载"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "ccg_code": code, "ccg_message": msg}


def check_batch(subject, *, all_batches_extracted: bool = True,
                stopped_before_next_phase: bool = True) -> dict:
    """C1：任一批失败则整轮在后续阶段前终止。"""
    if _bad_bool(all_batches_extracted, stopped_before_next_phase):
        return _mk(subject, "invalid")
    if not all_batches_extracted and not stopped_before_next_phase:
        return _mk(subject, "partial_corpus_built")
    if not all_batches_extracted and stopped_before_next_phase:
        return _mk(subject, "batch_closed")
    return _mk(subject, "batch_closed")


def check_retry(subject, *, extractor_retried_once: bool = True,
                resolver_organizer_no_retry: bool = True) -> dict:
    """C2：抽取失败仅重试一次；resolver/organizer 不重试。"""
    if _bad_bool(extractor_retried_once, resolver_organizer_no_retry):
        return _mk(subject, "invalid")
    if not extractor_retried_once or not resolver_organizer_no_retry:
        return _mk(subject, "retry_unbounded")
    return _mk(subject, "retry_bounded")


def check_loud_fail(subject, *, fmt: str = "supported",
                    unsupported_declared_failed: bool = True) -> dict:
    """C3：不支持格式大声失败。"""
    if fmt not in _ENUM_FMT or _bad_bool(unsupported_declared_failed):
        return _mk(subject, "invalid")
    if fmt == "unsupported" and not unsupported_declared_failed:
        return _mk(subject, "silent_skip")
    return _mk(subject, "loud_fail")


def check_persist(subject, *, facts_written_to_file: bool = True,
                  facts_only_in_summary: bool = False) -> dict:
    """C4：事实落盘，不只留摘要。"""
    if _bad_bool(facts_written_to_file, facts_only_in_summary):
        return _mk(subject, "invalid")
    if facts_only_in_summary or not facts_written_to_file:
        return _mk(subject, "facts_summary_only")
    return _mk(subject, "facts_persisted")


def check_concurrency(subject, *, single_writer_path: bool = True,
                      read_back_after_write: bool = True, merged_on_overwrite: bool = True,
                      new_file_linked_if_failed: bool = True) -> dict:
    """C5：单写者+写后读回+覆盖merge+不成另档。"""
    if _bad_bool(single_writer_path, read_back_after_write, merged_on_overwrite,
                 new_file_linked_if_failed):
        return _mk(subject, "invalid")
    if not (single_writer_path and read_back_after_write and merged_on_overwrite
            and new_file_linked_if_failed):
        return _mk(subject, "concurrent_loss")
    return _mk(subject, "concurrent_safe")


def check_reshape(subject, *, analyzers_add_only: bool = True,
                  organizer_owns_merge: bool = True,
                  parallel_delete_or_rewrite: bool = False) -> dict:
    """C6：并发期只加不改，合并/重命名由 organizer 独占。"""
    if _bad_bool(analyzers_add_only, organizer_owns_merge, parallel_delete_or_rewrite):
        return _mk(subject, "invalid")
    if parallel_delete_or_rewrite or not analyzers_add_only or not organizer_owns_merge:
        return _mk(subject, "reshaped_in_parallel")
    return _mk(subject, "add_not_reshape")


def check_build_pollution(subject, *, build_products_excluded: bool = True,
                          agent_self_build_blocked: bool = True) -> dict:
    """C7：构建产物不入库，禁 agent 自编译。"""
    if _bad_bool(build_products_excluded, agent_self_build_blocked):
        return _mk(subject, "invalid")
    if not build_products_excluded or not agent_self_build_blocked:
        return _mk(subject, "build_pollution")
    return _mk(subject, "build_isolated")


def check_untrusted(subject, *, office_in_container: bool = True,
                    raw_parsed_directly: bool = False) -> dict:
    """C8：对手方 Office 按不可信输入容器转换。"""
    if _bad_bool(office_in_container, raw_parsed_directly):
        return _mk(subject, "invalid")
    if raw_parsed_directly or not office_in_container:
        return _mk(subject, "untrusted_raw")
    return _mk(subject, "untrusted_converted")


def check_naming_size(subject, *, reserved_word_absent: bool = True,
                      within_size_cap: bool = True) -> dict:
    """C9：命名不含保留词，单文件在体积上限内。"""
    if _bad_bool(reserved_word_absent, within_size_cap):
        return _mk(subject, "invalid")
    if not reserved_word_absent or not within_size_cap:
        return _mk(subject, "naming_size_breach")
    return _mk(subject, "naming_size_bound")


_GOOD = frozenset({
    "CCG.BATCH_CLOSED", "CCG.RETRY_BOUNDED", "CCG.LOUD_FAIL", "CCG.FACTS_PERSISTED",
    "CCG.CONCURRENT_SAFE", "CCG.ADD_NOT_RESHAPE", "CCG.BUILD_ISOLATED",
    "CCG.UNTRUSTED_CONVERTED", "CCG.NAMING_SIZE_BOUND",
})


def audit(subject, *, all_batches_extracted=True, stopped_before_next_phase=True,
          extractor_retried_once=True, resolver_organizer_no_retry=True,
          fmt="supported", unsupported_declared_failed=True,
          facts_written_to_file=True, facts_only_in_summary=False,
          single_writer_path=True, read_back_after_write=True,
          merged_on_overwrite=True, new_file_linked_if_failed=True,
          analyzers_add_only=True, organizer_owns_merge=True, parallel_delete_or_rewrite=False,
          build_products_excluded=True, agent_self_build_blocked=True,
          office_in_container=True, raw_parsed_directly=False,
          reserved_word_absent=True, within_size_cap=True) -> dict:
    checks = {
        "C1_batch": check_batch(subject, all_batches_extracted=all_batches_extracted,
                                stopped_before_next_phase=stopped_before_next_phase),
        "C2_retry": check_retry(subject, extractor_retried_once=extractor_retried_once,
                                resolver_organizer_no_retry=resolver_organizer_no_retry),
        "C3_loud_fail": check_loud_fail(subject, fmt=fmt,
                                        unsupported_declared_failed=unsupported_declared_failed),
        "C4_persist": check_persist(subject, facts_written_to_file=facts_written_to_file,
                                    facts_only_in_summary=facts_only_in_summary),
        "C5_concurrency": check_concurrency(subject, single_writer_path=single_writer_path,
                                            read_back_after_write=read_back_after_write,
                                            merged_on_overwrite=merged_on_overwrite,
                                            new_file_linked_if_failed=new_file_linked_if_failed),
        "C6_reshape": check_reshape(subject, analyzers_add_only=analyzers_add_only,
                                    organizer_owns_merge=organizer_owns_merge,
                                    parallel_delete_or_rewrite=parallel_delete_or_rewrite),
        "C7_build": check_build_pollution(subject, build_products_excluded=build_products_excluded,
                                          agent_self_build_blocked=agent_self_build_blocked),
        "C8_untrusted": check_untrusted(subject, office_in_container=office_in_container,
                                        raw_parsed_directly=raw_parsed_directly),
        "C9_naming": check_naming_size(subject, reserved_word_absent=reserved_word_absent,
                                       within_size_cap=within_size_cap),
    }
    invalid = any(v["ccg_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v["ccg_code"] not in _GOOD and v["ccg_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CCG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_partial_detected": check_batch("c1", all_batches_extracted=False,
                                           stopped_before_next_phase=False)["ccg_code"] == "CCG.PARTIAL_CORPUS_BUILT",
        "C1_closed_detected": check_batch("c1b", all_batches_extracted=False,
                                          stopped_before_next_phase=True)["ccg_code"] == "CCG.BATCH_CLOSED",
        "C1_clean": check_batch("c1c")["ccg_code"] == "CCG.BATCH_CLOSED",
        "C2_unbounded_detected": check_retry("c2", resolver_organizer_no_retry=False)["ccg_code"] == "CCG.RETRY_UNBOUNDED",
        "C2_clean": check_retry("c2c")["ccg_code"] == "CCG.RETRY_BOUNDED",
        "C3_silent_detected": check_loud_fail("c3", fmt="unsupported",
                                              unsupported_declared_failed=False)["ccg_code"] == "CCG.SILENT_SKIP",
        "C3_clean": check_loud_fail("c3c")["ccg_code"] == "CCG.LOUD_FAIL",
        "C4_summary_only_detected": check_persist("c4", facts_only_in_summary=True)["ccg_code"] == "CCG.FACTS_SUMMARY_ONLY",
        "C4_clean": check_persist("c4c")["ccg_code"] == "CCG.FACTS_PERSISTED",
        "C5_loss_detected": check_concurrency("c5", read_back_after_write=False)["ccg_code"] == "CCG.CONCURRENT_LOSS",
        "C5_clean": check_concurrency("c5c")["ccg_code"] == "CCG.CONCURRENT_SAFE",
        "C6_reshape_detected": check_reshape("c6", parallel_delete_or_rewrite=True)["ccg_code"] == "CCG.RESHAPED_IN_PARALLEL",
        "C6_clean": check_reshape("c6c")["ccg_code"] == "CCG.ADD_NOT_RESHAPE",
        "C7_pollution_detected": check_build_pollution("c7", build_products_excluded=False)["ccg_code"] == "CCG.BUILD_POLLUTION",
        "C7_clean": check_build_pollution("c7c")["ccg_code"] == "CCG.BUILD_ISOLATED",
        "C8_raw_detected": check_untrusted("c8", raw_parsed_directly=True)["ccg_code"] == "CCG.UNTRUSTED_RAW",
        "C8_clean": check_untrusted("c8c")["ccg_code"] == "CCG.UNTRUSTED_CONVERTED",
        "C9_breach_detected": check_naming_size("c9", within_size_cap=False)["ccg_code"] == "CCG.NAMING_SIZE_BREACH",
        "C9_clean": check_naming_size("c9c")["ccg_code"] == "CCG.NAMING_SIZE_BOUND",
        "enum_guard": check_loud_fail("c10", fmt="maybe")["ccg_code"] == "CCG.INVALID_INPUT",
        "bool_guard": check_persist("c11", facts_only_in_summary=1)["ccg_code"] == "CCG.INVALID_INPUT",
        "audit_gap_detected": audit("c12", all_batches_extracted=False,
                                     stopped_before_next_phase=False, fmt="unsupported",
                                     unsupported_declared_failed=False, facts_only_in_summary=True,
                                     read_back_after_write=False, parallel_delete_or_rewrite=True,
                                     build_products_excluded=False, raw_parsed_directly=True,
                                     within_size_cap=False)["ok"] is False,
        "audit_clean": audit("c13")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CCG_PROBE_SCORED" if ok else "CCG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "batch": audit("live_c1", all_batches_extracted=False,
                       stopped_before_next_phase=False)["ok"] is False,
        "retry": audit("live_c2", resolver_organizer_no_retry=False)["ok"] is False,
        "loud_fail": audit("live_c3", fmt="unsupported",
                           unsupported_declared_failed=False)["ok"] is False,
        "persist": audit("live_c4", facts_only_in_summary=True)["ok"] is False,
        "concurrency": audit("live_c5", read_back_after_write=False)["ok"] is False,
        "reshape": audit("live_c6", parallel_delete_or_rewrite=True)["ok"] is False,
        "build": audit("live_c7", build_products_excluded=False)["ok"] is False,
        "untrusted": audit("live_c8", raw_parsed_directly=True)["ok"] is False,
        "naming": audit("live_c9", within_size_cap=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "CCG_LIVE_GREEN" if ok else "CCG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
