---
title: '`chitty join`: resume the untestable worker'
status: done
labels:
  - epic:empty-queue
depends_on:
  - TASK-10376
created: 2026-12-06
moved_from: TASK-YKJGS8
---

## Description

The review page for untestable tickets (TASK-10382) offers `chitty join <ID>`, so the person can talk to the agent that did the work, in that agent's own session. Today `join_session` (`src/chitty/planning.py`) only resumes planning sessions, from a planning record.

Add an optional `chitty.toml` table `[join_commands]`, keyed by `[agent_commands]` names; each value is the interactive command that continues that agent's latest session in the current directory (for `agy`, `agy -c`; check `agy --help`). In `src/chitty/config.py`, merge it from machine and repo config as `[agent_commands]` is merged, reject blank values, and refuse a key that names no `[agent_commands]` entry.

`chitty join <ID>` then works in this order:

1. If the planning record `<plan directory>/<ID>.yaml` exists, behave exactly as now. Check for the record before the `plan_commands.join` check, which today runs first.
2. Otherwise, for an `untestable` ticket: run `join_commands[untestable_agent]` with the terminal attached, in the ticket's worktree from `create_worktree(repo, "task", ...)` in `src/chitty/run.py`, which creates or reuses it. Missing `untestable_agent` or a missing `join_commands` entry is an error naming the key. If a runner holds the ticket's run lock, the error from `create_worktree` stands.
3. Any other ticket: refuse with a clear error.

Keep the logic in `planning.py` or `run.py`; `cli.py` stays thin. Document `[join_commands]` in `docs/plan/config.md`, including whether `agy -c` picks the session from the working directory (if it does not, say so).

Out of scope: joining tickets not worked by `untestable_agent`; recording which agent worked a ticket.

## Acceptance Criteria

- [ ] A new test `tests/test_join_work.py::test_join_resumes_untestable_worker` checks that `chitty join <ID>` on an `untestable` ticket in `review`, with no planning record, runs the `[join_commands]` entry for `untestable_agent` in the ticket's worktree, using a fake agent script that records its argv and working directory.
- [ ] A new test `tests/test_join_work.py::test_join_refuses_without_join_command` checks that with no `[join_commands]` entry for `untestable_agent`, `chitty join <ID>` fails with an error naming the missing `join_commands` key; and a test in `tests/test_config.py` checks that a `[join_commands]` key with no matching `[agent_commands]` entry fails at config load.
- [ ] Regression tests: `tests/test_planning.py::test_join_command` and `tests/test_planning.py::test_join_session_cli` pass unchanged.

## Plan

Merge and validate named join commands in configuration, preserve planning-session precedence, and resume untestable workers in their ticket worktree. Add CLI and configuration tests and document the setting.

## Notes

### 2026-12-06T16:53:09Z vivid-russet-adder

The two new join tests fail against the original code: both report Missing plan_commands.join instead of resuming or naming the missing join_commands.writer.

### 2026-12-06T16:57:06Z vivid-russet-adder

Decided: untestable means either the untestable label or legacy untestable owner, because runner selection recognises both. agy --help says continue the most recent conversation but does not state whether it is scoped to the working directory; documented the uncertainty rather than asserting an unverified guarantee.

### 2026-12-06T17:03:14Z eager-amber-marten

Reviewed: implementation and complete diff checked.
1: pass - test_join_resumes_untestable_worker passes; on the merge base with branch tests and PYTHONPATH set to its src, it fails with Missing plan_commands.join.
2: pass - test_join_refuses_without_join_command and test_join_commands_merge_and_validate pass; on the merge base they fail respectively with Missing plan_commands.join and an unrecognised join_commands configuration key.
3: pass - pytest tests/test_planning.py::test_join_command tests/test_planning.py::test_join_session_cli passes unchanged.

## Summary

Added merged, validated join commands and interactive continuation of untestable workers in their ticket worktree, preserving planning record precedence. Added CLI and configuration tests; make check and make test pass. agy help does not specify whether continuation is directory-scoped.

## History

- 2026-12-06T12:11:06Z calm-indigo-vole → planning
- 2026-12-06T12:11:30Z calm-indigo-vole planning → cold-read
- 2026-12-06T12:12:26Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T12:12:26Z calm-indigo-vole cold-read → planning
- 2026-12-06T12:12:32Z calm-indigo-vole planning → todo
- 2026-12-06T12:12:35Z calm-indigo-vole: renumbered from TASK-YKJGS8
- 2026-12-06T16:50:05Z vivid-russet-adder todo → doing
- 2026-12-06T16:52:29Z vivid-russet-adder: wrote the plan
- 2026-12-06T16:53:09Z vivid-russet-adder: changed notes
- 2026-12-06T16:57:06Z vivid-russet-adder: changed notes
- 2026-12-06T16:57:09Z vivid-russet-adder: changed summary
- 2026-12-06T16:59:03Z vivid-russet-adder: changed owner
- 2026-12-06T16:59:03Z vivid-russet-adder doing → review
- 2026-12-06T17:03:14Z eager-amber-marten: changed notes
- 2026-12-06T17:03:14Z eager-amber-marten review → done
