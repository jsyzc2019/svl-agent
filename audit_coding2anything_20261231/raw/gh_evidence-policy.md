# Evidence policy

This is a curated companion to a structured narrative review. Each selected record reports its actual evidence depth; targeted manuscript checks and catalog evidence levels are maintained separately. Inclusion does not establish completeness, independent reproduction, or endorsement of a reported result.

## Record the actual check

Use exactly one `evidence_level` per entry:

| Value | Required check | What it supports |
| --- | --- | --- |
| `metadata_checked` | Match the title, identifier, date/version, and canonical source. | Bibliographic identity only; technical descriptions remain unverified. |
| `abstract_checked` | Complete the metadata check and read the abstract, or the official summary for a resource without an abstract. | A summary-supported description and provisional scope assignment. |
| `full_text_checked` | Check the full-text sections, tables, or appendices supporting the entry's technical claims and record their locations and conditions. For a tool without a paper, check the relevant official technical documentation. | Claims checked against their source, within the recorded scope. This does not mean the results were reproduced. |

Do not promote an entry because its identifier resolves, it appears in the bibliography, or another survey cites it. If the source does not support the proposed description, revise the description or keep the proposal out of the catalog until resolved.

## Review a contribution

1. **Identify and deduplicate.** Use the canonical paper or official resource, check the version, and match existing identifiers before adding an entry. Include code and venue information only when verified.
2. **Classify separately.** Assign resource type, primary domain, and `core_or_context=core|context` according to [scope.md](scope.md). Evidence depth is a separate decision: `core` entries can still be `abstract_checked`.
3. **Keep a traceable note.** Record the source URL, checked version/date, claims checked, and any uncertainty. Full-text checks also record section, page, table, or appendix locations and the reviewer. Update the evidence level only after completing that work.
4. **Review the wording.** Attribute results to their authors. Preserve task, model, budget, metric, and evaluation conditions for quantitative claims. Do not rank results obtained under incompatible conditions.

## Writing and maintenance rules

- Keep the one-line description within the evidence actually inspected; mark source claims and reviewer interpretations distinctly.
- Distinguish “not reported,” “not applicable,” and “not yet checked.” Missing code or results should remain absent, not be inferred.
- Treat vendor announcements and model cards as their stated source types. Publication status and evidence level are independent.
- Update source/version information when a work changes. Recheck affected claims before retaining a full-text status for the changed description.
- Record any reproduction separately, with configuration and results. Do not introduce a fourth `evidence_level` value or imply that `full_text_checked` means reproduced.

The [current manuscript methodology](https://arxiv.org/html/2612.11844v1#S2.SS7) documents the review's limitations. This policy guides further checks; it does not claim that those checks have already been completed.
