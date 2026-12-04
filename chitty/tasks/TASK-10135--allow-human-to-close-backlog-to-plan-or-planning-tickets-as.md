---
title: Allow `--human` to close `backlog`, `to-plan`, or `planning` tickets as `done` with `--summary`
status: done
created: 2026-11-28
---

## Description

### Why

When a small ticket is fixed directly on a `hotfix/` branch (or its work already landed on `main`), `chitty edit <ID> -s done` refuses with `setting status done requires -s review first`, even with `--human`. Closing it with `-s dropped` mislabels finished work as dropped. Allowing `--human` to close `backlog`, `to-plan`, or `planning` tickets as `done` with a non-blank `--summary` provides a clean path without opening a review bypass for agents.

### Change

In `src/chitty/store.py`:

- Add `HUMAN_DONE_SUMMARY_STATUSES = frozenset({"backlog", "to-plan", "planning"})`.
- Add pure helper `direct_done_refusal(previous_status: str, *, human: bool, has_note: bool, has_summary: bool) -> str | None` for moves to `done` from a status other than `review` or `done` in a review-required context:
  - `not human`: return `"setting status done requires -s review first"`.
  - `previous_status == "error"`: return `None` if `has_note`, else `"moving error → done requires --note with the reason" + SAME_COMMAND`.
  - `previous_status in HUMAN_DONE_SUMMARY_STATUSES`: return `None` if `has_summary`, else `` f"moving {previous_status} → done requires --summary with the reason in the same `chitty edit` command; an earlier summary does not count" ``.
  - Every other status (`cold-read`, `todo`, `doing`, `blocked`, `dropped`): return `"setting status done requires -s review first"`.
- Call `direct_done_refusal` from `Repo._edit_stored` (replacing the inline `error → done` check) with `has_note=any(note and note.strip() for note in (edit.note, *edit.notes))` and `has_summary=bool(edit.summary and edit.summary.strip())`, raising `ChittyError(refusal)` when non-`None`.
- Keep existing guards: random-ID contexts still require `chitty move`, `review = false` contexts keep allowing direct `done`, and non-human edits (including MCP `edit`) keep refusing direct `done`.

### Out of scope

Retiring or deleting a `task-<n>` branch (`TASK-10036`); direct `done` for `untestable` tickets (`TASK-10022`); guide wording changes.

## Acceptance Criteria

- [x] In `tests/test_check_edit.py::TestDirectDoneRefusal::test_direct_done_refusal_matrix`, a Hypothesis property test of `direct_done_refusal` draws `previous_status` from `chitty.model.STATUSES` excluding `"review"` and `"done"`, plus booleans `human`, `has_note`, and `has_summary`. Assert independently of `HUMAN_DONE_SUMMARY_STATUSES` that it returns `None` iff `human` and either `(previous_status == "error" and has_note)` or `(previous_status in {"backlog", "to-plan", "planning"} and has_summary)`, names `--note` or `--summary` + `previous_status` when missing, and otherwise returns `"setting status done requires -s review first"`. Fails without the change.
- [x] In `tests/test_edit_human.py::TestHumanEdit::test_human_direct_done_from_planning_statuses`, for each of `backlog`, `to-plan`, and `planning`, `chitty edit <ID> -s done --human --summary "Fixed in abc1234."` exits 0 (setting `status: done`, summary, and `human <status> → done`), while omitting `--human`, omitting `--summary`, passing `"   "`, or relying on an earlier `Summary` without `--summary` exits 1 without changing status. Fails without the change.
- [x] In `tests/test_edit_human.py::TestHumanEdit`, update `test_error_to_done_matrix` for the `--summary` refusal on `backlog`/`planning` with `--human`, and verify `cold-read`, `todo`, `doing`, `blocked`, and `dropped` still refuse `-s done --human --summary "Fixed."` with `setting status done requires -s review first`. Fails without the change. Regression tests: `tests/test_edit_human.py::TestHumanEdit::test_error_to_done_rejects_whitespace_note`, `tests/test_edit_human.py::TestHumanEdit::test_human_edit_writes_in_the_worktree`, and `tests/test_cli.py::TestReviewStatus::test_review_can_be_disabled` pass unchanged. `make check` passes.

## Plan

Add property and CLI transition tests first and verify failures against existing behavior. Implement the pure refusal helper and wire it into the review-required guard, preserving other guards. Format, run checks, commit, and hand off for review.

## Notes

Before the fix, the new property test failed because the helper does not exist, the human direct-done cases were refused, and the updated refusal matrix reported the old message. The initial run also exposed fixture setup mistakes, which were corrected.

Reviewed: implementation and complete diff checked; make check passed (1446 tests).
1: pass - property test passes; on merge-base with branch tests and PYTHONPATH set to its src, pytest fails with ImportError for direct_done_refusal.
2: pass - CLI matrix passes; the same merge-base pytest run fails all three successful transitions with "setting status done requires -s review first".
3: pass - updated matrix and other-status checks pass; on merge-base the updated matrix fails for backlog and planning with the old refusal. The other-status test passes on both, as expected for existing guards. All three named regression tests and make check pass.

## Summary

Humans can close backlog, to-plan, and planning tickets directly with a nonblank summary in the same edit. Other review gates remain unchanged. Property and CLI tests cover the transition matrix; make check passes.

## History

- 2026-11-28T19:56:27Z witty-white-ibis → backlog
- 2026-11-28T19:56:28Z witty-white-ibis: changed notes
- 2026-11-28T20:38:01Z witty-white-ibis backlog → planning
- 2026-11-28T20:38:58Z witty-white-ibis: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T20:38:58Z witty-white-ibis planning → cold-read
- 2026-11-28T20:40:37Z witty-white-ibis: changed description, acceptance criteria
- 2026-11-28T20:40:37Z witty-white-ibis cold-read → planning
- 2026-11-28T20:40:39Z witty-white-ibis planning → todo
- 2026-11-29T00:18:07Z daring-fawn-gannet todo → doing
- 2026-11-29T00:20:14Z daring-fawn-gannet: wrote the plan
- 2026-11-29T00:21:08Z daring-fawn-gannet: changed notes
- 2026-11-29T00:23:57Z daring-fawn-gannet: changed summary
- 2026-11-29T00:25:49Z daring-fawn-gannet doing → review
- 2026-11-29T00:31:54Z golden-silver-dormouse: changed notes; ticked acceptance criteria
- 2026-11-29T00:31:54Z golden-silver-dormouse review → done
