---
title: "Repair agent fails: block the ticket, keep `run --loop` going"
status: done
labels:
  - epic:TASK-10149
created: 2026-11-19
---

## Description

In echonomicon on 2026-11-19 (chitty 0.6.1), a repair agent under `chitty run --loop --errors` committed partial work and left TASK-161 in `error`. `chitty run` raised `repair agent left TASK-161 in invalid status error; expected review or blocked`, exited 1, and the loop stopped, so no later ticket ran. One misbehaving ticket should not halt the queue.

Change: in `_run_ticket_with_log` in `src/chitty/run.py`, at the two `RepairError` raises (repair agent left an invalid status; repair agent returned the ticket to `review` with no change beyond its ticket files), move the ticket to `blocked` on its ticket branch instead, with `Repo(worktree, main_repo.config).edit(action.id, Edit(status="blocked", note=..., skip_verdicts=True, skip_current_version=True))`. This commits on the ticket branch, where the existing repair `blocked` branch also writes. Build the note directly (not with `_runner_error_note`): it starts with the old `RepairError` message, then gives the worktree path, the branch `HEAD` read after the agent ran (`run_git(worktree, "rev-parse", "HEAD")`, not the saved `head`), and `run_log_path` (the log holds the agent's final message). Still call `report_error` with that message so the failure is captured. Then return a `RunResult` straight away, before the landing step, so `chitty run` exits 0; `loop_step` already keeps the loop going on exit 0, and `--errors` does not select `blocked` tickets, so the loop does not retry this one.

`RepairError` then has no users: remove it, and make `except (RepairError, AgentStartFailed)` catch only `AgentStartFailed`.

Out of scope: why the agent could not set the status (TASK-492), the repair prompt in `src/chitty/roles/repair.md`, and work or review runs.

## Acceptance Criteria

- [x] `tests/test_repair_requires_work.py::TestRepairRequiresWork::test_repair_requires_committed_work_outside_ticket_directories`: the `uncommitted` and `edit` subtests expect `chitty run --errors` to exit 0, `self.json("show", ticket)` to give `status` `blocked`, and its last `notes` entry to contain the old error message (`repair agent left <ID> in invalid status error; expected review or blocked` and `repair agent returned <ID> to review with no change beyond its ticket files`). Regression tests: the `code` and `blocked` subtests keep passing.
- [x] `tests/test_next.py::TestNext::test_run_cases` passes after updating its `invalid = self.run_cli("run", "--errors", exit_code=1)` step to expect exit 0 and stdout `TASK-1: error → blocked`; the test then runs `chitty edit TASK-1 -s error` inside `.worktrees/task-1` (committing on `task-1`) so the later `PI_EXIT` steps run as before.
- [x] `make check` passes.

## Plan

Update repair failure tests first and confirm they fail; block invalid repair outcomes on the ticket branch with diagnostic context, report the error, then run formatting and checks.

## Notes

### 2026-12-02T13:36:25Z eager-ochre-newt

Before the fix, both repair failure subtests and test_run_cases failed with exit 1 as expected; code and blocked regression subtests passed.

### 2026-12-02T13:37:06Z eager-ochre-newt

Decided: JSON notes is a Markdown string, not a list -> inspect its last heading-delimited entry, because show returns the entire Notes section as text.

### 2026-12-02T13:41:06Z eager-ochre-newt

The full check found a further repair regression expectation in test_run_work_rebases: the unresolved rebase repair now blocks instead of exiting 1. Updated that test while retaining its rebase-prompt assertion.

### 2026-12-02T13:51:40Z rosy-pearl-badger

Reviewed: Repair failures block on the ticket branch and preserve diagnostic context.
1: pass - make check passes the repair subtests; applying the updated tests at the merge base and running pytest on test_repair_requires_committed_work_outside_ticket_directories failed for both edit and uncommitted with exit 1 instead of 0; code and blocked passed.
2: pass - make check passes test_run_cases; the updated test at the merge base failed with exit 1 instead of 0 at the invalid repair step.
3: pass - make check: 1580 passed, 873 subtests passed.

## Summary

Repair failures now block the ticket on its branch, record the agent HEAD, worktree and run log, and report the error without stopping the queue. Updated repair and rebase regression tests; make check passes.

## History

- 2026-11-19T20:55:29Z sunny-white-dormouse → backlog
- 2026-11-19T20:55:30Z sunny-white-dormouse: changed notes
- 2026-11-30T20:29:24Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:20Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:07Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:44:00Z plan-loop: changed owner
- 2026-12-01T23:44:00Z plan-loop to-plan → planning
- 2026-12-01T23:45:24Z plan-loop: replaced notes; changed title, description
- 2026-12-01T23:45:34Z plan-loop: changed acceptance criteria
- 2026-12-01T23:45:34Z plan-loop planning → cold-read
- 2026-12-01T23:46:33Z plan-loop: changed description
- 2026-12-01T23:46:36Z plan-loop: changed acceptance criteria
- 2026-12-01T23:46:47Z plan-loop: changed acceptance criteria
- 2026-12-01T23:46:49Z plan-loop: changed acceptance criteria
- 2026-12-01T23:46:51Z plan-loop: changed acceptance criteria
- 2026-12-01T23:47:47Z plan-loop: changed description
- 2026-12-01T23:47:48Z plan-loop: changed acceptance criteria
- 2026-12-01T23:47:50Z plan-loop: changed acceptance criteria
- 2026-12-01T23:47:52Z plan-loop: changed acceptance criteria
- 2026-12-01T23:47:57Z plan-loop cold-read → planning
- 2026-12-01T23:47:58Z plan-loop planning → to-approve
- 2026-12-02T11:20:16Z human: changed owner
- 2026-12-02T11:20:16Z human to-approve → todo
- 2026-12-02T13:33:24Z eager-ochre-newt todo → doing
- 2026-12-02T13:35:48Z eager-ochre-newt: wrote the plan
- 2026-12-02T13:36:25Z eager-ochre-newt: changed notes
- 2026-12-02T13:37:06Z eager-ochre-newt: changed notes
- 2026-12-02T13:41:06Z eager-ochre-newt: changed notes
- 2026-12-02T13:43:21Z eager-ochre-newt: changed summary
- 2026-12-02T13:45:28Z eager-ochre-newt doing → review
- 2026-12-02T13:51:40Z rosy-pearl-badger: changed notes; ticked acceptance criteria
- 2026-12-02T13:51:40Z rosy-pearl-badger review → done
