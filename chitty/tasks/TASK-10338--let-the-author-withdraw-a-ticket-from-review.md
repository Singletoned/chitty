---
title: Let the author withdraw a ticket from `review`
status: done
created: 2026-12-04
---

## Description

The actor who moved a ticket to `review` cannot move it back to `doing` to fix it. Seen in shelfpath (2026-12-02): after the person changed two decisions, the worker's `chitty edit` to `doing` on shelfpath `TASK-1` was refused with "<actor> cannot review this task: wrote the plan, wrote the plan, moved the task to review". The worker was withdrawing its work, not giving a verdict. The only way round it, `--override-review-independence`, records a review override in History, which is misleading.

Change `check_edit` in `src/chitty/store.py`. When an edit moves a ticket from `review` to `doing` and the actor made the ticket's most recent move into `review`, it is a withdrawal: skip the independence check and `_validate_review_verdict` inside `check_edit` itself, without adding an `Edit` field (`skip_verdicts` stays for the runner). `--note` with the reason is still required. Add a pure helper `Task.review_submitter() -> str | None` in `src/chitty/model.py`, next to `review_work`, that returns the actor of the latest History transition into `review`. Scan History with `HISTORY_LINE_RE` as `review_work` does, not `attributed_transitions()`, and return `None` when that latest transition has no actor (a date-only line), so nobody can withdraw it. Every other review transition keeps its current checks.

Also list each kind of work once in the refusal (with `dict.fromkeys(work)`), so "wrote the plan" is not repeated.

Out of scope: escalation counting (a withdrawal still counts towards `REVIEW_FAILURE_LIMIT`), runner locks, and `review` → `done` or `to-plan`.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_check_edit.py::test_submitter_can_withdraw_from_review`: over tickets in `review` with at least one criterion and varied History (several actors, several moves into `review`, some date-only lines with no actor, and fewer than `REVIEW_FAILURE_LIMIT` earlier `review` → `doing` moves), `check_edit` does not raise for `Edit(status="doing", note=<a reason with no verdict lines>)` exactly when the actor made the latest move into `review`, and otherwise raises `ChittyError`.
- [x] New test `tests/test_check_edit.py::test_review_refusal_lists_each_work_once`: an actor whose History has two "wrote the plan" events, with the move into `review` made by someone else, is refused review → `done` (with a valid `Reviewed:` note and verdict lines), and the message contains "wrote the plan" once.

## Plan

Add explicit Hypothesis examples for matching submitter, another actor and a date-only latest transition, then verify the fixed-profile test fails against the original implementation and passes on this branch. Run formatting, checks and tests, commit, and return to review.

## Notes

### 2026-12-05T05:17:07Z intrepid-bronze-crane

Before the fix, both new tests failed: the submitter was refused for a missing verdict, and the refusal repeated wrote the plan twice.

### 2026-12-05T05:20:24Z intrepid-bronze-crane

Full suite exposed an existing manual review test using the submitter as reviewer; updated it to use a distinct reviewer on the ticket branch, preserving its verdict requirement.

### 2026-12-05T05:31:31Z lively-fawn-otter

Review failed (tests): The fixed-example check profile does not exercise a submitter withdrawing, so the normal test suite cannot catch the missing feature.
1: fail - Applying the new test to the merge-base and running `PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_check_edit.py::test_submitter_can_withdraw_from_review` with the checkout interpreter reported `1 passed` against the unfixed code. Ensure the default check profile deterministically exercises the matching-actor case (as well as the other cases). `TEST_TIER=thorough` does fail on the merge-base with missing verdict lines for alice, but that is not the normal fixed-example test run.
2: pass - The new refusal test fails on the merge-base with count 2 and passes on the branch. Both new tests and the adjusted manual-review test pass on the branch; `make check` passes.

### 2026-12-05T05:38:56Z tidy-zinc-crane

The fixed-profile property test now fails against the merge base on the explicit matching-submitter example (missing verdict) and passes on this branch. Explicit examples also cover a different submitter and a date-only latest transition.

### 2026-12-05T05:47:49Z mellow-ebony-wren

Reviewed: Withdrawal and deduplicated refusal verified; the prior fixed-profile test gap is resolved.
1: pass - test_submitter_can_withdraw_from_review passes on branch; on merge-base it fails with missing verdict 1 for the explicit submitter example. The property covers multiple and date-only transitions and requires a reason.
2: pass - test_review_refusal_lists_each_work_once passes on branch; on merge-base it fails with count 2. Ran both via pytest against the merge-base with branch tests applied; branch test_check_edit.py and test_review_merge.py: 50 passed. make check passed.

### 2026-12-05T07:05:26Z mellow-ebony-wren

Runner error (landing): landing check timed out after 3600 seconds; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10338`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10338-20261205054305496725Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-05T09:02:25Z human

Landing retry, 2026-12-05, with the person's agreement: the landing check timed out because OrbStack's VM was suspended while the Mac was in DarkWake, not because of this branch. Docker answers again; set back to `done` so the runner retries landing without another review.

## Summary

Review submitters can withdraw with a reason; refusal reasons are deduplicated. Fixed-profile examples exercise matching and nonmatching submitters and date-only history. make check and make test pass.

## History

- 2026-12-04T20:05:31Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:31Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:16Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:06:00Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:06:04Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:06:09Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:06:13Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:06:13Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:06:27Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:07:23Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:07:23Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:07:26Z sunny-fawn-kestrel planning → todo
- 2026-12-04T21:07:36Z sunny-fawn-kestrel: changed description
- 2026-12-05T05:13:07Z intrepid-bronze-crane todo → doing
- 2026-12-05T05:16:14Z intrepid-bronze-crane: wrote the plan
- 2026-12-05T05:17:07Z intrepid-bronze-crane: changed notes
- 2026-12-05T05:20:24Z intrepid-bronze-crane: changed notes
- 2026-12-05T05:23:19Z intrepid-bronze-crane: changed summary
- 2026-12-05T05:26:16Z intrepid-bronze-crane: changed owner
- 2026-12-05T05:26:16Z intrepid-bronze-crane doing → review
- 2026-12-05T05:31:31Z lively-fawn-otter: changed acceptance criteria, notes
- 2026-12-05T05:31:31Z lively-fawn-otter review → doing
- 2026-12-05T05:35:36Z tidy-zinc-crane: wrote the plan
- 2026-12-05T05:38:56Z tidy-zinc-crane: changed notes, summary
- 2026-12-05T05:41:56Z tidy-zinc-crane: changed owner
- 2026-12-05T05:41:56Z tidy-zinc-crane doing → review
- 2026-12-05T05:47:49Z mellow-ebony-wren: changed notes; ticked acceptance criteria
- 2026-12-05T05:47:49Z mellow-ebony-wren review → done
- 2026-12-05T07:05:26Z mellow-ebony-wren: changed notes
- 2026-12-05T07:05:26Z mellow-ebony-wren done → error
- 2026-12-05T09:02:25Z human: changed notes
- 2026-12-05T09:02:25Z human error → done
