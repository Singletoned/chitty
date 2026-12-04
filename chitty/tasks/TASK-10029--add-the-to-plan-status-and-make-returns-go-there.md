---
title: Add the `to-plan` status and make returns go there
status: done
labels:
  - needs-minor
  - epic:TASK-10026
created: 2026-11-25
moved_from: TASK-B7CQGM
---

## Description

Part of `TASK-10026`. Today `planning` means both "waiting for a planner" and "a planner has it". This ticket adds `to-plan` for the first meaning and makes every return go there; `planning` is left for a planner's claim (enforced by `TASK-10032`). Guide, prompt and doc wording is `TASK-10030`.

Change:

- `src/chitty/model.py`: add `to-plan` to `STATUSES` after `backlog`, to `Frontmatter.status`, and first in `DEFAULT_LIST_STATUSES`. Glyph `📥`, label `plan`; `planning` keeps `📝` and its label becomes `plnng` (labels are padded to 5 in `chitty list`). Add `to-plan` to the `Status` literal in `src/chitty/mcp.py`; update the default-status lists in the `list` description in `mcp.py` and the `--status` help in `src/chitty/cli.py`.
- `check_edit` in `src/chitty/store.py`, replacing `planning` with `to-plan` as the return status in: `returning_to_planning` and its "requires --note" message; the `is_review_transition` set; the fail-verdict requirement in `_validate_review_verdict` (`edit.status in {"doing", "planning"}`); and the owner clearing and `PLANNING_RETURN_LIMIT` escalation. The return count adds `("doing", "to-plan")` and `("review", "to-plan")` and keeps the two `planning` pairs, so returns recorded before this change still count. `doing` or `review` → `planning` is refused: `` return <ID> to `to-plan`; `planning` means a planner has taken it ``. In `cli.py` `edit`, the `escalated` check uses `to-plan` instead of `planning`.
- `src/chitty/check.py`: the size and cold-read warnings that apply to `planning` also apply to `to-plan`.
- `scripts/retro.py`: add `to-plan` to `FAILED_REVIEW_TARGETS`.
- The status glyph and label rows in `README.md` and `docs/plan/cli.md` (`test_docs_list_both_statuses` in `tests/test_statuses_planning.py` reads them): add `📥 plan` for `to-plan` and change `planning` to `📝 plnng`, and update that test to match.

Out of scope: guides, prompts and docs (`TASK-10030`); refusing other actors' writes to a `planning` ticket; migrating existing `planning` tickets.

Tests: re-point the existing return tests (`tests/test_return_to_planning.py`, `tests/test_run_return_to_planning.py`, `test_planning_returns_escalate_since_last_block` in `tests/test_check_edit.py`, `test_third_planning_return_reports_escalation` in `tests/test_cli.py`, and other tests that return a ticket with `-s planning`) to `to-plan`, and update the `📝 plan` row expectations in `tests/test_cli.py` to the new labels. Add to `tests/test_return_to_planning.py` a property test, using Hypothesis as the file already does: for a previous status drawn from `doing` and `review`, any note text and any reviewer, an edit to `planning` raises `ChittyError` mentioning `to-plan`. Add one example where a history with one `doing → planning` and one `doing → to-plan` return makes the next `to-plan` return escalate (the count includes the current return, so this is the third). In `tests/test_statuses_planning.py`, with one `to-plan` and one `todo` ticket: `chitty list` with no status shows the `📥 plan` row, MCP `list` returns both, and `chitty next` picks the `todo` ticket.

## Acceptance Criteria

- [x] The new property test (an edit from `doing` or `review` to `planning` is refused) and the mixed-history escalation example pass, and each fails before the change. Regression tests: the re-pointed return and escalation tests named above
- [x] The `tests/test_statuses_planning.py` cases for a `to-plan` ticket pass, and fail before the change
- [x] `make check` passes

## Plan

Add failing tests for the new status, rejected direct planning returns and mixed historical escalation; then update status definitions, return validation and reporting, warnings, retro and specified documentation. Repoint existing return tests, run formatting and checks, and hand off for review.

## Notes

Before implementation, the new direct-return property, mixed-history escalation and to-plan interface tests each failed as expected (pytest: 3 failed).

Reviewed: Implementation and complete diff checked.
1: pass - make check passes the new and regression tests; applying the test diff at the merge base and running the two new TestReturnValidation tests yields 2 failures: direct return accepted and mixed history not escalated.
2: pass - make check passes TestPlanningStatuses; applying the test diff at the merge base and running test_to_plan_is_listed_but_not_selected_next fails because to-plan is not a valid status.
3: pass - make check: 1232 passed, 655 subtests passed.

## Summary

Added to-plan as the default-listed waiting status, routed returns and escalation through it while counting historical planning returns, and updated warnings, retro, labels and interface tests. The three new tests failed before implementation; make check passes (1229 tests).

## History

- 2026-11-25T23:05:55Z golden-coral-stoat → backlog
- 2026-11-25T23:06:21Z golden-coral-stoat: changed description, acceptance criteria
- 2026-11-25T23:09:23Z golden-coral-stoat: changed title, description
- 2026-11-25T23:09:25Z golden-coral-stoat: changed acceptance criteria
- 2026-11-25T23:09:42Z golden-coral-stoat: changed description
- 2026-11-25T23:10:53Z golden-coral-stoat: changed description
- 2026-11-25T23:12:14Z golden-coral-stoat: changed description
- 2026-11-25T23:12:19Z golden-coral-stoat backlog → todo
- 2026-11-25T23:12:53Z golden-coral-stoat: renumbered from TASK-B7CQGM
- 2026-11-26T01:53:54Z daring-ginger-ibis todo → doing
- 2026-11-26T01:57:55Z daring-ginger-ibis: wrote the plan
- 2026-11-26T01:58:30Z daring-ginger-ibis: changed notes
- 2026-11-26T02:08:17Z daring-ginger-ibis: changed summary
- 2026-11-26T02:10:36Z daring-ginger-ibis doing → review
- 2026-11-26T02:16:23Z nimble-coral-falcon: changed notes; ticked acceptance criteria
- 2026-11-26T02:16:23Z nimble-coral-falcon review → done
