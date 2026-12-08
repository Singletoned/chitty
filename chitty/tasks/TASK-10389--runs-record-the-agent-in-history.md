---
title: 'Runs: record the agent in History'
status: done
labels:
  - epic:owner-labels
created: 2026-12-07
moved_from: TASK-K585V9
---

## Description

A ticket is the record of what happened. History names the session (`quick-silver-raven todo → doing`) but not which configured agent ran it, so `chitty join` cannot tell whose session to resume once the owner is cleared. Record it on the ticket.

- Add an internal `Edit` field in `src/chitty/store.py`, `event: str | None = None`, like `cold_read`: not in the CLI or MCP. `_history_action` appends it to the edit's History event. In `Repo._edit_stored`, the condition `edit.cold_read or task.render() != stored.task.render()` must also accept `edit.event`, or an event-only edit is silently dropped.
- Add a helper in `src/chitty/run.py`, called once per work or review attempt (repair is work on an `error` ticket) from `_run_ticket_with_log` after the `old_status != expected` check and before `head` is read. It edits the ticket with only `event="ran <work|review> with <agent>"`, `skip_verdicts=True` and `skip_current_version=True`, through `Repo(worktree, main_repo.config)`: the ticket worktree, where the runner already records that attempt's status changes, since ticket files change only on their branch.
- `<agent>` is the setting name `_agent_setting` returns: `agent_commands.<name>` with `--agent <name>`, `agent_command` without it, so the two cannot collide.
- Add a pure function in `src/chitty/model.py`, `last_agent(task: Task, mode: str) -> str | None`, that parses History with `HISTORY_EVENT_RE` and returns the `<agent>` of the newest event whose whole action is `ran <mode> with <agent>`, or `None`.

Out of scope: planning sessions (`plan_commands` in `planning.py`), continuation and rebase sessions within an attempt, changing `chitty join` (`TASK-10387`), and sessions started by hand. No new frontmatter field.

## Acceptance Criteria

- [ ] `tests/test_run_agent_history.py::test_run_records_agent` runs `chitty run` twice on `todo` tickets, using a fake agent script (as in `tests/test_run_model_defaults.py`) that copies its ticket file when it starts: with `--agent writer` the copy already contains a History event `ran work with agent_commands.writer`; without `--agent` it contains `ran work with agent_command`.
- [ ] `tests/test_run_agent_history.py::test_review_records_agent`: `chitty run` on a `review` ticket commits `ran review with agent_command` to the ticket file on the ticket branch, and the fake agent's copy taken at start already contains it.
- [ ] A Hypothesis property test in `tests/test_run_agent_history.py` calling `last_agent` directly: for any sequence of History lines mixing `ran work with <agent>` and `ran review with <agent>` events, status transitions and other events, it returns the setting name (for example `agent_commands.writer`) from the newest event for the asked mode, never one for the other mode, or `None` when there is none.

## Plan

Record an event-only edit in the ticket worktree before each work or review agent starts; parse the latest matching History event in the model. Add runner integration tests and a History property test, verify failure before implementing, then run checks and tests.

## Notes

### 2026-12-08T09:51:22Z youthful-jade-wren

Attempt events add a branch commit before agent startup, including failed starts. This also makes an uncommitted repair status visible on its branch; the existing empty-repair check still blocks it. Updated the affected runner tests. The new integration tests failed before the fix because the events were absent; the property test failed because last_agent did not exist.

### 2026-12-08T10:00:12Z friendly-fawn-falcon

Reviewed: Complete diff inspected; make check and make test passed (1819 tests).
1: pass - test_run_records_agent passed; on the merge base it failed because the work event was absent.
2: pass - test_review_records_agent passed; on the merge base it failed because the review event was absent.
3: pass - test_last_agent_history passed; on the merge base it failed with AttributeError because last_agent was absent. Baseline command: .venv/bin/python -m pytest tests/test_run_agent_history.py -q in a detached merge-base worktree with the new test file copied in.

## Summary

Recorded the configured agent in branch History before each work or review attempt, and added latest-agent lookup plus integration and property tests. make check and make test pass (1819 tests).

## History

- 2026-12-07T21:11:02Z plucky-ebony-falcon → planning
- 2026-12-07T21:11:50Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:13:58Z plucky-ebony-falcon: changed description
- 2026-12-07T21:13:58Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:14:01Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:14:36Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:14:53Z plucky-ebony-falcon: renumbered from TASK-K585V9
- 2026-12-07T21:15:24Z quick-hazel-otter todo → doing
- 2026-12-07T21:18:07Z quick-hazel-otter: changed owner, notes
- 2026-12-07T21:18:07Z quick-hazel-otter doing → to-plan
- 2026-12-07T21:18:32Z plan-loop: changed owner
- 2026-12-07T21:18:32Z plan-loop to-plan → planning
- 2026-12-07T21:19:32Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-07T21:19:36Z plan-loop planning → cold-read
- 2026-12-07T21:20:00Z plan-loop: changed acceptance criteria
- 2026-12-07T21:20:06Z plan-loop: changed acceptance criteria
- 2026-12-07T21:22:13Z plan-loop: changed description, acceptance criteria
- 2026-12-07T21:22:13Z plan-loop cold-read → planning
- 2026-12-07T21:22:27Z plan-loop planning → to-approve
- 2026-12-08T09:40:18Z human: changed owner
- 2026-12-08T09:40:18Z human to-approve → todo
- 2026-12-08T09:40:42Z youthful-jade-wren todo → doing
- 2026-12-08T09:43:00Z youthful-jade-wren: wrote the plan
- 2026-12-08T09:51:22Z youthful-jade-wren: changed notes, summary
- 2026-12-08T09:53:46Z youthful-jade-wren: changed owner
- 2026-12-08T09:53:46Z youthful-jade-wren doing → review
- 2026-12-08T10:00:12Z friendly-fawn-falcon: changed notes
- 2026-12-08T10:00:12Z friendly-fawn-falcon review → done
