---
title: 'Plan loop: say which to-plan tickets it skipped and why'
status: done
created: 2026-12-07
moved_from: TASK-FZ58HK
---

## Description

`chitty run --mode plan` prints `No unowned to-plan tickets.` even when `to-plan` tickets exist but all have an owner (for example `human` or `untestable`) or a branch. The person then thinks the planner missed work. Skipping them is correct (`choose_ticket` in `src/chitty/planning.py`); the message just does not say what it skipped.

Change: add a pure function `no_ticket_message(tickets)` in `src/chitty/planning.py`, and use it in `run_plan` where it raises `NoNextTicket("No unowned to-plan tickets.")`. `tickets` is the list from `chitty list -s to-plan --json`, every one of which `choose_ticket` rejected.

- Empty list: `No unowned to-plan tickets.` (unchanged).
- Otherwise: `No unowned to-plan tickets; skipped: TASK-411 (owner human), TASK-1 (branch task-1).` One entry per ticket, in list order, giving the owner if it has one, else the branch.

The CLI already prints the `NoNextTicket` message and writes it to the idle summary, so nothing else changes.

Out of scope: the existing `skipped <ID>: has branch <branch>` stderr lines, and any output when a ticket is chosen.

## Acceptance Criteria

- [x] `tests/test_planning.py::test_no_ticket_message` (Hypothesis): for lists of ticket dicts with unique IDs, each with a non-empty `owner` or `branch` (or both; text varies freely), the result equals `"No unowned to-plan tickets; skipped: " + ", ".join(entries) + "."`, where each entry is `<ID> (owner <owner>)` if the ticket has an owner, else `<ID> (branch <branch>)`, in list order; an empty list gives exactly `No unowned to-plan tickets.`
- [x] `tests/test_planning.py::test_run_plan_reports_skipped_owned_tickets`: in the `runner` repo, add `[plan_commands]` with `start` and `resume` set to any command (no session starts), create `TASK-1` in `to-plan` on `main` and run `chitty edit TASK-1 --owner human`; then `runner.run("run", "--mode", "plan", exit_code=NO_NEXT_TICKET_EXIT)` has stderr containing `TASK-1 (owner human)`.

## Plan

Add property and CLI regression tests, confirm they fail, then format skipped ticket reasons in a pure helper and use it for the plan loop idle message. Run checks and tests.

## Notes

### 2026-12-09T09:01:12Z honest-dusky-heron

Before the fix, the property test failed because the helper was absent and the CLI regression failed with the old idle message. Both pass after the fix.

### 2026-12-09T09:09:52Z tidy-lilac-falcon

Reviewed: implementation and full diff checked; make check and make test passed (1834 tests).
1: pass - test_no_ticket_message passes; on merge base with branch tests applied, pytest failed with AttributeError for missing no_ticket_message.
2: pass - test_run_plan_reports_skipped_owned_tickets passes; on merge base with branch tests applied, pytest failed because stderr was 'No unowned to-plan tickets.'

### 2026-12-09T09:10:54Z tidy-lilac-falcon

Review failed (integration): after rebasing onto `main`, the landing check failed: landing check exited with status 2; output in `.chitty/check.log`

```text
E               AssertionError: process exited waiting for (PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw4/test_concurrent_reviewers_take0/logs/TASK-1.started'), PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw4/test_concurrent_reviewers_take0/logs/TASK-2.started'))
E               exit code: -9
E               stdout:
E
E               stderr:
E               kept merged branch task-1: TASK-1 is review
E               kept merged branch task-2: TASK-2 is review
E
E               exit code: 1
E               stdout:
E
E               stderr:
E               kept merged branch task-1: TASK-1 is review
E               kept merged branch task-2: TASK-2 is review
E               log: .git/chitty/run/TASK-1-20261209091032238504Z.log
E               Error: Preparing worktree (checking out 'task-1')
E               fatal: could not open '.git/worktrees/task-1/gitdir' for writing: No such file or directory

/home/node/work/tests/test_run_lock.py:99: AssertionError
=========================== short test summary info ============================
FAILED tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets - AssertionError: process exited waiting for (PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw4/test_concurrent_reviewers_take0/logs/TASK-1.started'), PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw4/test_concurrent_reviewers_take0/logs/TASK-2.started'))
exit code: -9
stdout:

stderr:
kept merged branch task-1: TASK-1 is review
kept merged branch task-2: TASK-2 is review

exit code: 1
stdout:

stderr:
kept merged branch task-1: TASK-1 is review
kept merged branch task-2: TASK-2 is review
log: .git/chitty/run/TASK-1-20261209091032238504Z.log
Error: Preparing worktree (checking out 'task-1')
fatal: could not open '.git/worktrees/task-1/gitdir' for writing: No such file or directory
1 failed, 1833 passed, 759 subtests passed in 38.22s
make: *** [Makefile:33: test] Error 1
# exit 2
```

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10402`

### 2026-12-09T09:17:28Z mellow-quartz-vole

Landing failed in an unrelated concurrent worktree test on Linux; current branch passes make check and make test (1834 passed, 759 subtests). Reported the worktree race separately for investigation.

### 2026-12-09T09:26:23Z rosy-indigo-dormouse

Reviewed: full diff inspected; make check and make test passed (1834 tests, 759 subtests). Prior Linux landing race was reported separately.
1: pass - test_no_ticket_message passes; pytest on merge base with branch tests applied failed with AttributeError for missing no_ticket_message.
2: pass - test_run_plan_reports_skipped_owned_tickets passes; pytest on merge base with branch tests applied failed with stderr No unowned to-plan tickets.

## Summary

Plan loop idle messages list skipped tickets and their owner or branch, preserving order and the empty-queue message. Regression tests previously verified against the unfixed code; make check and make test pass. Prior Linux landing failed in an unrelated concurrent worktree test; reported separately.

## History

- 2026-12-07T21:40:17Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FZ58HK
- 2026-12-07T22:20:56Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:02:29Z plan-loop: changed owner
- 2026-12-07T23:02:29Z plan-loop to-plan → planning
- 2026-12-07T23:03:16Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-07T23:03:40Z plan-loop: changed acceptance criteria
- 2026-12-07T23:03:49Z plan-loop: changed acceptance criteria
- 2026-12-07T23:03:57Z plan-loop planning → cold-read
- 2026-12-07T23:04:50Z plan-loop: changed acceptance criteria
- 2026-12-07T23:04:50Z plan-loop cold-read → planning
- 2026-12-07T23:04:57Z plan-loop planning → to-approve
- 2026-12-09T08:11:35Z human: changed owner
- 2026-12-09T08:11:35Z human to-approve → todo
- 2026-12-09T08:55:40Z honest-dusky-heron todo → doing
- 2026-12-09T08:57:57Z honest-dusky-heron: ran work with agent_command
- 2026-12-09T08:58:13Z honest-dusky-heron: wrote the plan
- 2026-12-09T09:01:12Z honest-dusky-heron: changed notes, summary
- 2026-12-09T09:03:30Z honest-dusky-heron: changed owner
- 2026-12-09T09:03:30Z honest-dusky-heron doing → review
- 2026-12-09T09:06:47Z tidy-lilac-falcon: ran review with agent_command
- 2026-12-09T09:09:52Z tidy-lilac-falcon: changed notes; ticked acceptance criteria
- 2026-12-09T09:09:52Z tidy-lilac-falcon review → done
- 2026-12-09T09:10:54Z tidy-lilac-falcon: changed notes
- 2026-12-09T09:10:54Z tidy-lilac-falcon done → doing
- 2026-12-09T09:14:33Z mellow-quartz-vole: ran work with agent_command
- 2026-12-09T09:17:28Z mellow-quartz-vole: changed notes, summary
- 2026-12-09T09:19:45Z mellow-quartz-vole: changed owner
- 2026-12-09T09:19:45Z mellow-quartz-vole doing → review
- 2026-12-09T09:23:11Z rosy-indigo-dormouse: ran review with agent_command
- 2026-12-09T09:26:23Z rosy-indigo-dormouse: changed notes
- 2026-12-09T09:26:23Z rosy-indigo-dormouse review → done
