---
title: "Review `defect: fail` line for a defect no criterion covers"
status: done
labels:
  - epic:TASK-10148
created: 2026-11-12
---

## Description

A reviewer may fail a ticket for a demonstrated defect (`chitty guide review`), but the gate in `_validate_review_verdict` (`src/chitty/store.py`) only counts `<number>: fail - <reason>` lines. When every criterion passes and the defect is one no criterion covers, Chitty refuses `review -> doing` with `requires at least one fail verdict`, so the reviewer has to block the ticket for a human. This happened on TASK-289: the description said every error after config load is reported, the reporter never ran, no criterion covered it, and a human had to add criterion 4.

Change: a note line matching `defect: fail - <reason>` (non-blank reason, same shape as `VERDICT_LINE_RE`) counts as a fail verdict. It does not replace any criterion line: every criterion still needs exactly one `<number>: pass|fail` line. Lines such as `defect: pass - x` stay ignored, as other non-matching lines are now.

Decided by the planner: a verdict line, not telling reviewers to add and fail a new criterion, because it needs no reviewer edits to the spec and the existing guide already allows failing for a demonstrated defect.

Scope: `_validate_review_verdict` and its refusal message in `src/chitty/store.py`, one bullet in `src/chitty/roles/review.md`. The CLI and MCP both reach this through `check_edit`, so neither changes.

Out of scope: tickets with no criteria (the gate skips them today; keep that); `src/chitty/guide-runner.md`, which reaches every repository's `AGENTS.md` and stays as it is; other verdict kinds (TASK-10115 handles incomplete reviews in guide text only).
Edits with `skip_verdicts=True` (runner-made) still skip the gate.

## Acceptance Criteria

- [x] Property test `tests/test_check_edit.py::TestCheckEdit::test_defect_line_counts_as_a_review_failure` (Hypothesis), modelled on `test_done_review_requires_reviewed_note_and_all_pass_verdicts` in the same class: a `review` task with 1-5 criteria and no owner, reviewer `fresh-reviewer`, default `Edit`; the note always has exactly one `<number>: pass|fail - x` line per criterion (verdict varied), plus 0-3 extra lines drawn from valid `defect: fail - <reason>` and invalid shapes (`defect: fail - ` with blank reason, `Defect: fail - x`, `defect: pass - x`); target status varies over `doing`, `to-plan`, `done` (the note starts `Reviewed:` for `done`). `check_edit` accepts exactly when the target is `doing` or `to-plan` and some criterion line is `fail` or some extra line is valid, or the target is `done` and no criterion line is `fail` and no extra line is valid.
- [x] Extend `tests/test_cli.py::TestReviewStatus::test_review_verdict_allows_a_failed_review_and_requires_a_failure`: the refusal for `1: pass - good` also contains `defect: fail - <reason>`, and `chitty edit 1 -s doing --note` with `1: pass - good` and `defect: fail - bad` lines moves the ticket to `doing`.
- [x] A reviewer reading `src/chitty/roles/review.md` finds, in the bullet listing the per-criterion lines, an instruction to add a `defect: fail - <reason>` line for a demonstrated defect no criterion covers.

## Plan

Add the specified property and CLI regression tests and verify they fail first; recognize valid defect failure lines alongside criterion verdicts, update the refusal and review guide, then format and run checks.

## Notes

### 2026-12-02T12:26:28Z able-hazel-kestrel

Before the fix, both targeted tests failed: the property exposed acceptance of done and refusal of doing with a valid defect line; the CLI refusal omitted the defect format.

### 2026-12-02T12:36:58Z rosy-teal-quail

Reviewed: implementation and complete diff checked; make check passed (1571 tests).
1: pass - Property test passes in make check; on merge base with branch tests applied, pytest exposed acceptance of done and refusal of doing for a valid defect line.
2: pass - CLI test passes in make check; on merge base with branch tests applied, pytest failed because the refusal omitted defect: fail - <reason>.
3: pass - src/chitty/roles/review.md instructs reviewers to add the defect line for demonstrated defects outside the criteria.

## Summary

Review verdicts now recognize demonstrated uncovered defects, while still requiring every criterion verdict. Added property and CLI coverage and updated the review guide; make check passed.

## History

- 2026-11-12T21:43:31Z kind-yellow-vole → backlog
- 2026-11-12T21:43:32Z kind-yellow-vole: changed notes
- 2026-11-30T20:30:12Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:09Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:46Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:58:22Z plan-loop: changed owner
- 2026-12-01T22:58:22Z plan-loop to-plan → planning
- 2026-12-01T22:59:27Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T22:59:32Z plan-loop planning → cold-read
- 2026-12-01T23:00:18Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:00:18Z plan-loop cold-read → planning
- 2026-12-01T23:00:21Z plan-loop planning → cold-read
- 2026-12-01T23:00:58Z plan-loop cold-read → planning
- 2026-12-01T23:01:01Z plan-loop planning → to-approve
- 2026-12-02T11:05:00Z human: changed owner
- 2026-12-02T11:05:00Z human to-approve → todo
- 2026-12-02T12:23:33Z able-hazel-kestrel todo → doing
- 2026-12-02T12:25:57Z able-hazel-kestrel: wrote the plan
- 2026-12-02T12:26:28Z able-hazel-kestrel: changed notes
- 2026-12-02T12:29:07Z able-hazel-kestrel: changed summary
- 2026-12-02T12:31:12Z able-hazel-kestrel doing → review
- 2026-12-02T12:36:58Z rosy-teal-quail: changed notes; ticked acceptance criteria
- 2026-12-02T12:36:58Z rosy-teal-quail review → done
