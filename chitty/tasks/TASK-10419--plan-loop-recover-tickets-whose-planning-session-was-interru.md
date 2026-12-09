---
title: 'Plan loop: recover tickets whose planning session was interrupted'
status: done
created: 2026-12-07
moved_from: TASK-S2MWJJ
---

## Description

If `chitty run --mode plan` (or its `--loop`) is stopped mid-session, the agent dies with it, and nothing cleans up. The ticket stays in `planning` (or `cold-read`), owned by `plan-loop`, with no record in `.git/chitty/plan/`. The page never shows it, `resume_answered` never resumes it, and the loop never takes it again. The failed-session cleanup in `run_plan` (`src/chitty/planning.py`) only runs when the loop sees the agent exit. Seen with `TASK-310` and `TASK-558`: stalled 3–4 days, found only by asking (both since finished by hand).

Change `src/chitty/planning.py`:

- `run_plan` deletes any old `<ID>.session` in the plan directory before it claims a ticket. Once it holds the session lock, and before starting the agent, it writes `<ID>.session`: YAML with `session` and `cwd` (the worktree).
- New pure function `interrupted_ids(tickets, record_ids)`: from `chitty list --json` items, the IDs whose status is `planning` or `cold-read`, owner is `plan-loop` and ID is not in `record_ids`, in input order.
- After `resume_answered` returns `False`, `run_plan` lists `planning` and `cold-read` tickets and checks each interrupted ID whose session lock it can take (a held lock means a live session; skip it). Under the lock, skip it if its record now exists:
  - With `<ID>.session`: recreate a missing `cwd` with `restore_cwd`, then run `plan_commands.resume` with the saved session, `check=True` and a prompt saying the session stopped before writing its record, so finish planning and write the record at `<record path>`. Then `read_record` and `check_new_record` against the saved session and `cwd`, and return. One resume per run.
  - Without it: print one stderr line naming the ticket and saying it has no saved session, so release it by hand. Go on.
- Update the `--mode plan` bullet in `docs/plan/next-action-and-runner.md`.

Out of scope: releasing or deleting interrupted work automatically, removing `.lock` or `.session` files, and skipping stale answered records (`TASK-10432`).

Property test with Hypothesis for `interrupted_ids`. The rest is fixed cases using an external agent process, tested like `test_run_plan_starts_and_resumes`.

Regression tests: `tests/test_planning.py::test_run_plan_starts_and_resumes`, `tests/test_planning.py::test_run_plan_skips_missing_legacy_worktree`.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_interrupted_ids` passes: for generated tickets (any status, owner `plan-loop`, another or none) and record ID sets, the result is exactly the IDs with status `planning` or `cold-read`, owner `plan-loop` and no record, in input order.
- [ ] `tests/test_planning.py::test_run_plan_resumes_interrupted_session` passes: a fake start agent commits in its worktree and exits 1 without a record; the next `chitty run --mode plan` runs the resume command once, in that worktree, with the same session and a prompt naming the record path; the agent writes a valid record and the run exits 0.
- [ ] `tests/test_planning.py::test_run_plan_reports_interrupted_without_session` passes: a `planning` ticket owned by `plan-loop` with no record and no `.session` file gives a stderr line naming it, starts no agent, and the run exits 3 when nothing is `to-plan`; with its session lock held instead, there is no such line.

## Plan

Save session metadata before starting the agent, then detect and resume unlocked interrupted sessions before selecting new work. Add property and external-process regression tests and update the runner design.

## Notes

### 2026-12-09T10:45:18Z daring-fawn-adder

Before the fix, all three new tests failed: missing interrupted_ids, stale session metadata, and no interrupted-ticket warning. After the fix, all three and both named regression tests pass.

### 2026-12-09T10:54:31Z tidy-yellow-raven

Reviewed: Checks and named regression tests pass.
1: pass - test_interrupted_ids passes; on the merge base it fails with missing interrupted_ids.
2: pass - test_run_plan_resumes_interrupted_session passes; on the merge base it fails because stale session metadata remains.
3: pass - test_run_plan_reports_interrupted_without_session passes; on the merge base it fails because no warning is emitted.
Verification: make check and pytest for the three criteria and both named regression tests passed; the same three criterion tests failed against the merge base with the branch test changes applied.

## Summary

Saved planning session metadata and resume interrupted unlocked sessions before claiming new work; warn when metadata is missing. Added property and external-agent tests. make check and make test pass (1845 tests).

## History

- 2026-12-07T21:40:16Z kind-ochre-toad → backlog
- 2026-12-07T21:40:16Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-S2MWJJ
- 2026-12-07T22:20:51Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:39:48Z plan-loop: changed owner
- 2026-12-07T23:39:48Z plan-loop to-plan → planning
- 2026-12-07T23:41:40Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-07T23:41:51Z plan-loop: changed acceptance criteria
- 2026-12-07T23:42:03Z plan-loop: changed acceptance criteria
- 2026-12-07T23:42:13Z plan-loop planning → cold-read
- 2026-12-07T23:42:42Z plan-loop: cold read
- 2026-12-07T23:42:46Z plan-loop cold-read → planning
- 2026-12-07T23:43:03Z plan-loop: changed description
- 2026-12-07T23:43:14Z plan-loop planning → to-approve
- 2026-12-09T09:22:21Z human: changed owner
- 2026-12-09T09:22:21Z human to-approve → todo
- 2026-12-09T10:41:32Z daring-fawn-adder todo → doing
- 2026-12-09T10:44:06Z daring-fawn-adder: ran work with agent_command
- 2026-12-09T10:44:19Z daring-fawn-adder: wrote the plan
- 2026-12-09T10:45:18Z daring-fawn-adder: changed notes
- 2026-12-09T10:47:58Z daring-fawn-adder: changed summary
- 2026-12-09T10:50:07Z daring-fawn-adder: changed owner
- 2026-12-09T10:50:07Z daring-fawn-adder doing → review
- 2026-12-09T10:53:25Z tidy-yellow-raven: ran review with agent_command
- 2026-12-09T10:54:31Z tidy-yellow-raven: changed notes
- 2026-12-09T10:54:31Z tidy-yellow-raven review → done
