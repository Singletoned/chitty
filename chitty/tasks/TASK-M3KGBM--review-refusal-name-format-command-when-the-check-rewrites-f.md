---
title: 'Review refusal: name `format_command` when the check rewrites files'
status: done
priority: medium
created: 2026-12-21
provisional: true
---

## Description

A project whose formatter rewrites files needs the optional setting `format_command`: before the review check, Chitty runs it and commits the tracked files it changed. Projects do not find the setting when they need it.

The need shows when `chitty edit <ID> -s review` runs `check`, and `check` exits 0 but rewrites files. `Repo.edit` in `src/chitty/store.py` then refuses:

> cannot move TASK-1 to review; the check command changed files: `a.py`. They are probably unformatted or generated on main; fix them there.

Change: when `format_command` is not set, add this sentence straight after that text:

> If a formatter changed them, set `format_command` in the main checkout's Chitty configuration; Chitty then formats and commits before the check.

When `format_command` is set, the message stays as it is today.

Only projects with the problem see this message. A `chitty check` warning whenever the setting is unset would also nag projects that have no formatter.

Out of scope: other refusals, including a check that exits non-zero, and the setup guide (TASK-10612).

## Acceptance Criteria

- [x] New test `tests/test_review_check.py::test_check_changes_files_names_format_command`: with a check that rewrites a tracked file and exits 0, `chitty edit 1 -s review` is refused with today's text. With `format_command` unset, the new sentence follows that text; with it set to a command that changes nothing, the sentence is absent. Two fixed cases, so no property test.

## Plan

Add a parametrized CLI regression test for checks rewriting a tracked file with and without format_command, confirm the unset case fails, then conditionally append the prescribed guidance and run checks.

## Notes

### 2026-12-22T13:44:33Z able-hazel-jay

Regression test before fix: unset format command fails because guidance is absent; configured case passes (1 failed, 1 passed).

### 2026-12-22T14:02:42Z sunny-yellow-toad

Reviewed: formatter guidance meets the requested behaviour.
1: pass - `make check` passed; `pytest -q tests/test_review_check.py::test_check_changes_files_names_format_command` passed both cases. Applying the test to the merge base and running it with the base `src` on `PYTHONPATH` gave 1 failed, 1 passed: the unset case lacked the guidance.

## Summary

Review refusal now suggests format_command only when unset. Added two CLI regression cases; the unset case failed before the fix. make check and make test passed.

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:53Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:53Z quick-zinc-ibis backlog → dropped
- 2026-12-21T22:02:16Z quick-zinc-ibis: changed title, priority, description, summary
- 2026-12-21T22:02:16Z quick-zinc-ibis dropped → to-plan
- 2026-12-21T22:42:46Z plan-loop to-plan → planning
- 2026-12-21T22:43:45Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T22:44:07Z plan-loop planning → cold-read
- 2026-12-21T22:44:42Z plan-loop: cold read
- 2026-12-21T22:44:49Z plan-loop cold-read → planning
- 2026-12-21T22:45:04Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:45:16Z plan-loop planning → cold-read
- 2026-12-21T22:46:00Z plan-loop: cold read
- 2026-12-21T22:46:05Z plan-loop cold-read → planning
- 2026-12-21T22:46:18Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:46:21Z plan-loop planning → cold-read
- 2026-12-21T22:46:41Z plan-loop: cold read
- 2026-12-21T22:46:43Z plan-loop cold-read → planning
- 2026-12-21T22:46:55Z plan-loop planning → to-approve
- 2026-12-21T23:26:52Z human to-approve → todo
- 2026-12-22T13:37:57Z able-hazel-jay todo → doing
- 2026-12-22T13:43:55Z able-hazel-jay: ran work with agent_command
- 2026-12-22T13:44:05Z able-hazel-jay: wrote the plan
- 2026-12-22T13:44:33Z able-hazel-jay: changed notes
- 2026-12-22T13:49:50Z able-hazel-jay: changed summary
- 2026-12-22T13:54:28Z able-hazel-jay: changed owner
- 2026-12-22T13:54:28Z able-hazel-jay doing → review
- 2026-12-22T14:01:04Z sunny-yellow-toad: ran review with agent_command
- 2026-12-22T14:02:42Z sunny-yellow-toad: changed notes; ticked acceptance criteria
- 2026-12-22T14:02:42Z sunny-yellow-toad review → done
