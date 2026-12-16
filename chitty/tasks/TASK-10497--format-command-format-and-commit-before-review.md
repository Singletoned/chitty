---
title: '`format_command`: format and commit before review'
status: done
priority: low
created: 2026-12-12
moved_from: TASK-K6XD2H
---

## Description

After a project adopts or upgrades a formatter, its check fails on files the ticket did not touch, such as older tickets. A worker may not fix them by hand, and `chitty edit -s review` refuses while the check fails, so the ticket blocks until a person formats the repository. In taidy, TASK-33 (switch to mdformat) sat in `blocked` for a week this way.

Change: add an optional setting `format_command` (for example `"make format"`): the project's command that formats the whole repository, run with no arguments.

In `Repo.edit` in `src/chitty/store.py`, put the new step first inside the existing block that runs the check before review (`if entering_review and self.config.check and not skip_check:`, near line 1667). It adds no conditions of its own, so it runs exactly when the check does. The step:

1. Runs `format_command` in the repository root, the same way and with the same failure handling as the check (`commands.run_logged`, phase `format`, `command_timeout`). On a non-zero exit, refuse the move with a message naming the command and leave the worktree as the formatter left it; the check does not run.
2. If tracked files changed, commits them (`git add -u`) as one commit with the message ``Format with `<format_command>` ``, even with `autocommit = false` (the move refuses a dirty worktree anyway).
3. If that commit changed the ticket's own file, re-reads the ticket, so the edit applies to the formatted text instead of overwriting it.
4. Then the check runs as today. If it fails, the format commit stays; "Nothing from this edit was saved" still holds, as it refers to the ticket edit.

`autoformat` is unchanged: it formats only the task files Chitty writes.

Also document `format_command` in `docs/plan/config.md` beside `check`, and in `src/chitty/roles/work.md` change the handoff line about `chitty edit -s review` to say that, when `format_command` is set, it formats and commits before the check.

Out of scope: formatting at landing; the `chitty init` template; formatter changes to `chitty.toml` or Chitty's block in `AGENTS.md`, which `review_refusal` in `src/chitty/run.py` still fails loudly (Chitty writes both in a stable form: TASK-10448, TASK-10409).

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed`: with `autocommit` drawn true or false, `format_command` is a script that rewrites the body text of a generated subset (possibly empty) of tracked files, which may include the ticket being moved, and the check fails unless every file in that subset was rewritten. `chitty edit <ID> -s review` succeeds. No format commit exists when the subset is empty; otherwise exactly one commit has the message ``Format with `<format_command>` `` and changes exactly that subset, and if the subset includes the ticket, its rewritten text is still in the file after the move.
- [x] New test `tests/test_review_check.py::test_format_command_failures`: (a) a `format_command` that rewrites a tracked file and exits non-zero makes the move fail with a message naming the command; the rewritten contents remain uncommitted, no commit is added, the ticket stays `doing`, and the check does not run (it would write a marker file). (b) A `format_command` that rewrites a file and succeeds, followed by a failing check: the move fails, the ticket stays `doing`, and the format commit remains.
- [x] New test `tests/test_review_check.py::test_format_command_skipped_with_check`: in the runner workflow with HEAD already on main (the case `test_runner_main_skips_check` sets up), a `format_command` that would write a marker file does not run.

## Plan

Add optional formatter configuration and run it before review checks, committing tracked changes and reloading the ticket; cover generated subsets, failures, and skipped checks, then update guides.

## Notes

### 2026-12-12T21:48:23Z golden-jade-jay

Suggestion origin: taidy

### 2026-12-16T21:20:19Z zesty-white-dormouse

Before implementation, formatter failure test failed because review succeeded without running the formatter. The initial property test also exposed its own dirty-worktree reset bug; correcting its isolation before verification.

### 2026-12-16T21:21:26Z zesty-white-dormouse

Verified the isolated property against the unfixed store: autocommit=false and subset={0} failed because the check saw the original file. The full review-check tests pass with the fix.

### 2026-12-16T21:43:43Z upbeat-zinc-ibis

Reviewed: implementation and complete diff inspected; make check and make test passed (2030 tests).
1: pass - thorough property passes; on the merge-base with branch tests, HYPOTHESIS_PROFILE=thorough TEST_TIER=thorough pytest failed for autocommit=False, subset={0}, because the review check failed before formatting. The regular check profile exercises only the empty subset; filed a suggestion to strengthen it.
2: pass - test_format_command_failures passes; on the merge-base it failed because the formatter was not run and the move succeeded instead of failing.
3: pass - test_format_command_skipped_with_check passes; a detached HEAD mutant that removed the skip_check condition failed with marker.exists() == True.

## Summary

Added optional format_command before review checks, committing tracked formatting changes and reloading the ticket. Covered subsets, failure handling, timeouts, and skipped checks; make check and make test pass.

## History

- 2026-12-12T21:48:22Z golden-jade-jay → backlog
- 2026-12-12T21:48:23Z golden-jade-jay: changed notes
- 2026-12-12T21:50:46Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:46Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-K6XD2H
- 2026-12-12T23:12:45Z plan-loop: changed owner
- 2026-12-12T23:12:45Z plan-loop to-plan → planning
- 2026-12-12T23:14:51Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-12T23:14:56Z plan-loop planning → cold-read
- 2026-12-12T23:15:24Z plan-loop: cold read
- 2026-12-12T23:15:25Z plan-loop cold-read → planning
- 2026-12-12T23:15:36Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:15:37Z plan-loop planning → cold-read
- 2026-12-12T23:15:58Z plan-loop: cold read
- 2026-12-12T23:15:59Z plan-loop cold-read → planning
- 2026-12-12T23:16:04Z plan-loop planning → to-approve
- 2026-12-14T18:24:17Z zesty-ochre-toad: changed owner
- 2026-12-14T21:15:23Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-14T21:15:23Z plan-loop to-approve → planning
- 2026-12-14T21:15:25Z plan-loop planning → cold-read
- 2026-12-14T21:15:51Z plan-loop: cold read
- 2026-12-14T21:15:52Z plan-loop cold-read → planning
- 2026-12-14T21:16:13Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:16:14Z plan-loop planning → cold-read
- 2026-12-14T21:16:37Z plan-loop: cold read
- 2026-12-14T21:16:38Z plan-loop cold-read → planning
- 2026-12-14T21:16:57Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:16:59Z plan-loop planning → cold-read
- 2026-12-14T21:17:20Z plan-loop: cold read
- 2026-12-14T21:17:21Z plan-loop cold-read → planning
- 2026-12-14T21:17:32Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:17:33Z plan-loop planning → cold-read
- 2026-12-14T21:18:05Z plan-loop: cold read
- 2026-12-14T21:18:06Z plan-loop cold-read → planning
- 2026-12-14T21:18:32Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:18:33Z plan-loop planning → cold-read
- 2026-12-14T21:18:50Z plan-loop: cold read
- 2026-12-14T21:18:51Z plan-loop cold-read → planning
- 2026-12-14T21:19:01Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:19:03Z plan-loop planning → cold-read
- 2026-12-14T21:19:35Z plan-loop: cold read
- 2026-12-14T21:19:36Z plan-loop cold-read → planning
- 2026-12-14T21:19:48Z plan-loop planning → to-approve
- 2026-12-14T21:39:25Z human to-approve → todo
- 2026-12-16T21:16:43Z zesty-white-dormouse todo → doing
- 2026-12-16T21:19:13Z zesty-white-dormouse: ran work with agent_command
- 2026-12-16T21:19:25Z zesty-white-dormouse: wrote the plan
- 2026-12-16T21:20:19Z zesty-white-dormouse: changed notes
- 2026-12-16T21:21:26Z zesty-white-dormouse: changed notes
- 2026-12-16T21:32:36Z zesty-white-dormouse: changed summary
- 2026-12-16T21:35:09Z zesty-white-dormouse: changed owner
- 2026-12-16T21:35:09Z zesty-white-dormouse doing → review
- 2026-12-16T21:38:47Z upbeat-zinc-ibis: ran review with agent_command
- 2026-12-16T21:43:43Z upbeat-zinc-ibis: changed notes; ticked acceptance criteria
- 2026-12-16T21:43:43Z upbeat-zinc-ibis review → done
