---
title: Test that protected, config and conflict landing failures end in `error`
status: done
labels:
  - epic:TASK-10154
depends_on:
  - TASK-609
created: 2026-11-23
---

## Description

TASK-609 sends a failed landing check to `doing`. Every other landing failure must still end in `error`, but no `chitty run` test checks that routing for three of them. The existing tests call `_land` directly and only check that it raises: `test_landing_refuses_protected_change_without_moving_main` (`tests/test_protected_paths.py`) and `test_merge_conflict_keeps_main_unchanged_and_worktree_present` (`tests/test_landing.py`). A change that widened the `except LandingCheckFailed` handler in `_run_ticket_with_log` (`src/chitty/run.py`, about line 894) would pass them.

Add three run-level tests to `tests/test_review_merge.py`, driven by `chitty run --mode review` with the `review_repo` fixture (`tests/conftest.py`). Each must show `done → error` in stdout, a `Runner error (landing)` note on the `task-1` branch copy of the ticket, `main` unchanged, and the worktree still present.

These failures reach landing only if they appear while the reviewer runs. Before review, the runner already sends a branch that changes protected files or `chitty.toml` to `doing` (`_fail_review`, about `run.py:1321-1342`). So the fake reviewer must make the change during its session. The fixture's fake agent already advances `main` during review when `logs/advance_main` exists. Add one more optional hook in the same style, for example a script path in a `logs` file that the agent runs in the worktree after it marks the ticket `done`, and use it for the first two cases:

- Protected file: `protected_paths` covers a file (set it before `branch_for_review`, as `tests/test_protected_paths.py` does), and the reviewer commits a change to it. Landing raises `the branch changes protected files` (about `run.py:1557`).
- Config: the reviewer commits a change to `chitty.toml`. Landing raises `the branch changes `chitty.toml\`\` from the check before the rebase (about `run.py:1523`). The matching check after the rebase (about `run.py:1552`) only differs from the first one in edge cases, so this ticket does not need to reach it.
- Conflict: the branch adds `main-late.txt` with content other than the hook's `main advanced during review`, and `logs/advance_main` makes the reviewer commit `main-late.txt` to `main`. The landing rebase conflicts (`conflicts in `main-late.txt\`\`).

No property test: these are fixed integration cases around external Git processes, with no pure core.

Out of scope: changing any landing behaviour, including whether conflicts should go to `doing` (see TASK-679 and TASK-359). Do not change the existing `_land`-level tests.

## Acceptance Criteria

- [x] Regression tests: `tests/test_review_merge.py::test_protected_change_during_review_ends_in_landing_error`, `tests/test_review_merge.py::test_config_change_during_review_ends_in_landing_error` and `tests/test_review_merge.py::test_main_conflict_during_review_ends_in_landing_error` pass, each with the assertions in the description.

## Plan

Extend the fake reviewer with an optional worktree script, then exercise protected-file, config and late main conflict landing failures through the review runner. Assert the error note, preserved worktree and unchanged main relative to the deliberate main advance. Run focused tests and project checks.

## Notes

### 2026-12-03T11:30:28Z upbeat-teal-quail

Decided: compare main with the reviewer-advanced commit in the conflict case, because the test deliberately moves main before landing. The protected-path setup runs init in the fixture repository first so automatic setup upgrades do not move main during the assertion.

### 2026-12-03T11:36:01Z able-amber-zander

Reviewed:
1: pass - The three named regression tests passed with .venv/bin/pytest; each checks the landing error, cause, main commit and preserved worktree. make check passed.

## Summary

Added three review-runner regression tests for protected-file, config and rebase-conflict landing errors, with an optional fake-reviewer hook. Verified all 33 review-merge tests and make check.

## History

- 2026-11-23T10:42:57Z witty-russet-gannet → backlog
- 2026-11-30T20:29:45Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:50Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:05Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T07:44:04Z plan-loop: changed owner
- 2026-12-03T07:44:04Z plan-loop to-plan → planning
- 2026-12-03T07:45:09Z plan-loop: changed title, description
- 2026-12-03T07:45:20Z plan-loop: changed acceptance criteria
- 2026-12-03T07:45:20Z plan-loop planning → cold-read
- 2026-12-03T07:46:17Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:46:17Z plan-loop cold-read → planning
- 2026-12-03T07:46:22Z plan-loop planning → to-approve
- 2026-12-03T10:51:14Z human: changed owner
- 2026-12-03T10:51:14Z human to-approve → todo
- 2026-12-03T11:25:47Z upbeat-teal-quail todo → doing
- 2026-12-03T11:27:55Z upbeat-teal-quail: wrote the plan
- 2026-12-03T11:30:28Z upbeat-teal-quail: changed notes, summary
- 2026-12-03T11:32:28Z upbeat-teal-quail doing → review
- 2026-12-03T11:36:01Z able-amber-zander: changed notes; ticked acceptance criteria
- 2026-12-03T11:36:01Z able-amber-zander review → done
