---
title: '`chitty list`: drop the inbox notice'
status: done
labels:
  - bug
priority: medium
created: 2026-12-16
moved_from: TASK-DMQPW9
---

## Description

`chitty list` prints `suggestions waiting: run chitty inbox --pull in a plan worktree` on stderr whenever the project's inbox holds suggestions. Agents run `chitty list` often and almost never act on this line, so it is noise in their context. Remove it.

Scope: the notice in `list_` in `src/chitty/cli.py`, and any import that becomes unused. `chitty list` output is otherwise unchanged.

Out of scope: `chitty inbox` and its own messages, such as `no suggestions waiting`.

## Acceptance Criteria

- [x] A test in `tests/test_inbox.py` puts a suggestion in the project's inbox, runs `chitty list`, and shows that it succeeds and that neither stdout nor stderr contains `suggestions waiting`.

## Plan

Add an inbox-backed CLI regression test and confirm it fails, then remove only the list notice and any now-unused import. Run formatting, checks and tests, commit, and send for review.

## Notes

### 2026-12-17T21:32:50Z eager-lilac-vole

Regression test failed before the fix: stderr contained the suggestions waiting notice. Initial test setup also exposed that the fixture has no project name; configured one in the test.

### 2026-12-17T22:18:52Z friendly-lilac-crane

Reviewed: The notice is removed without changing inbox messages or other list output.
1: pass - make check and make test passed (2080 tests); the new inbox-backed test failed on the merge base with stderr containing suggestions waiting, using python -m pytest tests/test_inbox.py::test_list_does_not_report_waiting_suggestions -q, and passed on the branch.

## Summary

Removed the list inbox notice and its unused import. Added an inbox-backed regression test; it failed on the original notice and passes after the fix. make check and tests/test_inbox.py pass.

## History

- 2026-12-16T20:54:58Z golden-white-urchin → backlog
- 2026-12-16T20:54:59Z golden-white-urchin: changed notes
- 2026-12-16T20:59:05Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:05Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-DMQPW9
- 2026-12-17T11:10:41Z plan-loop: changed owner
- 2026-12-17T11:10:41Z plan-loop to-plan → planning
- 2026-12-17T17:32:16Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T17:32:22Z plan-loop planning → cold-read
- 2026-12-17T17:32:40Z plan-loop: cold read
- 2026-12-17T17:32:42Z plan-loop cold-read → planning
- 2026-12-17T17:32:47Z plan-loop: changed acceptance criteria
- 2026-12-17T17:32:49Z plan-loop planning → cold-read
- 2026-12-17T17:33:06Z plan-loop: cold read
- 2026-12-17T17:33:08Z plan-loop cold-read → planning
- 2026-12-17T17:33:15Z plan-loop planning → to-approve
- 2026-12-17T17:33:30Z plan-loop: changed owner
- 2026-12-17T17:36:01Z human to-approve → todo
- 2026-12-17T21:28:02Z eager-lilac-vole todo → doing
- 2026-12-17T21:32:07Z eager-lilac-vole: ran work with agent_command
- 2026-12-17T21:32:19Z eager-lilac-vole: wrote the plan
- 2026-12-17T21:32:50Z eager-lilac-vole: changed notes
- 2026-12-17T21:40:42Z eager-lilac-vole: changed owner, summary
- 2026-12-17T21:40:42Z eager-lilac-vole doing → review
- 2026-12-17T22:12:39Z friendly-lilac-crane: ran review with agent_command
- 2026-12-17T22:18:52Z friendly-lilac-crane: changed notes; ticked acceptance criteria
- 2026-12-17T22:18:52Z friendly-lilac-crane review → done
