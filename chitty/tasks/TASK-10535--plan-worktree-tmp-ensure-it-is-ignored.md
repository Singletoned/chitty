---
title: 'Plan worktree tmp/: ensure it is ignored'
status: done
labels:
  - bug
created: 2026-12-17
moved_from: TASK-DD6KHS
---

## Description

The plan-loop prompt (`src/chitty/plan_prompt.md`) tells planners to keep scratch files in the plan worktree's "ignored `tmp/`". Chitty does nothing to make that true. In a repository whose `.gitignore` does not ignore `tmp/` (reported from sump), scratch files there make `chitty land` refuse with `uncommitted changes: tmp/...`, and committing a `.gitignore` fix on the plan branch makes it refuse with "`plan/` branches land ticket files only".

Make `chitty worktree plan` add a `/tmp/` line to Git's shared exclude file (`git rev-parse --git-path info/exclude`), the same way `ignore_run_log` in `src/chitty/commands.py` adds `/.chitty/`. Keep exactly one `/tmp/` line and every other line in order; running it again changes nothing. Put the text update in a pure function tests can call (generalising `with_exclude_line` is fine).

The exclude file is shared by all worktrees, so `tmp/` becomes ignored in the main checkout and other worktrees too. That is intended: tracked files under `tmp/` are unaffected.

Out of scope: changing `chitty land`'s checks, other worktree kinds, the wording of the plan prompt, and repositories whose own ignore rules deliberately unignore `tmp/` (those rules win, and that is fine).

Regression tests: `tests/test_property_run_log_exclude.py::test_exclude_line_is_unique_and_idempotent` and the rest of `tests/test_worktree_command.py`.

## Acceptance Criteria

- [x] A new test in `tests/test_worktree_command.py` shows that, in a repository whose `.gitignore` does not ignore `tmp/`, after `chitty worktree plan <name>` and writing a file under the worktree's `tmp/`, `git status --porcelain` in the worktree prints nothing; and a second `chitty worktree plan` with another name leaves exactly one `/tmp/` line in the exclude file.
- [x] A Hypothesis property test in `tests/test_property_run_log_exclude.py` shows that for any existing exclude text, including missing or empty, the update gives exactly one `/tmp/` line, keeps all other lines in order, ends with a newline, and is unchanged by a second update.

## Plan

Generalise shared Git exclude updates, apply the tmp exclusion when creating plan worktrees, and cover the pure update and real worktree behavior with regression tests.

## Notes

### 2026-12-17T23:40:10Z brisk-bronze-zander

Before the fix, the new worktree regression failed with git status reporting ?? tmp/; the property test failed because the existing exclude updater does not accept a target line.

### 2026-12-17T23:47:10Z brisk-bronze-zander

Review check: all 2093 tests and 769 subtests passed, but make test rejected coverage 93.54402448572853% against the recorded 93.54723961297667% baseline. All lines and branches in the changed exclude and worktree code are covered. The first review attempt was interrupted by the command timeout; the second completed.

### 2026-12-18T08:53:52Z brisk-khaki-eel

Retry review: rebased onto main, which now takes the coverage-floor baseline from the merge base (TASK-10555); the earlier 0.003% shortfall came from a baseline newer than the branch.

### 2026-12-18T09:11:51Z calm-fawn-lapwing

Reviewed: make check and make test passed (2136 tests, 769 subtests).
1: pass - test_plan_worktrees_ignore_tmp passed; applying the test to the merge base and running with PYTHONPATH=src failed with git status reporting '?? tmp/'.
2: pass - test_tmp_exclude_line_is_unique_and_idempotent passed; applying the test to the merge base and running with PYTHONPATH=src failed with TypeError because the old updater has no exclusion argument.

## History

- 2026-12-17T20:20:47Z able-zinc-jay → backlog
- 2026-12-17T20:20:48Z able-zinc-jay: changed notes
- 2026-12-17T20:22:17Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DD6KHS
- 2026-12-17T20:29:41Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:20:41Z plan-loop: changed owner
- 2026-12-17T21:20:41Z plan-loop to-plan → planning
- 2026-12-17T21:21:50Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T21:21:59Z plan-loop planning → cold-read
- 2026-12-17T21:22:24Z plan-loop: cold read
- 2026-12-17T21:22:26Z plan-loop cold-read → planning
- 2026-12-17T21:22:37Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:22:40Z plan-loop planning → cold-read
- 2026-12-17T21:23:02Z plan-loop: cold read
- 2026-12-17T21:23:04Z plan-loop cold-read → planning
- 2026-12-17T21:23:08Z plan-loop planning → to-approve
- 2026-12-17T21:23:30Z plan-loop: changed owner
- 2026-12-17T23:12:09Z human to-approve → todo
- 2026-12-17T23:34:28Z brisk-bronze-zander todo → doing
- 2026-12-17T23:39:13Z brisk-bronze-zander: ran work with agent_command
- 2026-12-17T23:39:27Z brisk-bronze-zander: wrote the plan
- 2026-12-17T23:40:10Z brisk-bronze-zander: changed notes
- 2026-12-17T23:47:10Z brisk-bronze-zander: changed notes, summary
- 2026-12-17T23:47:10Z brisk-bronze-zander doing → blocked
- 2026-12-18T08:53:52Z brisk-khaki-eel: changed owner, notes
- 2026-12-18T08:53:52Z brisk-khaki-eel blocked → review
- 2026-12-18T09:08:12Z calm-fawn-lapwing: ran review with agent_command
- 2026-12-18T09:11:51Z calm-fawn-lapwing: changed notes, summary; ticked acceptance criteria
- 2026-12-18T09:11:51Z calm-fawn-lapwing review → done
