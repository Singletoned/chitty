---
title: 'Runs: record the agent in History'
status: planning
labels:
  - epic:owner-labels
owner: plan-loop
created: 2026-12-07
moved_from: TASK-K585V9
---

## Description

A ticket is the record of what happened. History names the session (`quick-silver-raven todo → doing`) but not which configured agent ran it, so `chitty join` cannot tell whose session to resume once the owner is cleared. Record it on the ticket.

- When `chitty run` starts a work or review attempt (`_run_ticket` in `src/chitty/run.py`; repair is work on an `error` ticket), it adds one History entry per attempt, before the first agent session starts, with `Task.with_history_event` (`model.py:551`): `<actor>: ran <work|review> with <agent>`. `<agent>` is the command actually used after all routing: `agent_commands.<name>` for a named agent, or `agent_command` for the plain setting, so the two cannot collide.
- Write it in the checkout where the runner records that attempt's status change: the ticket worktree for work, the main checkout for review.
- Add a pure function in `src/chitty/model.py`, `last_agent(task, mode) -> str | None`, that returns the `<agent>` of the newest such entry for `work` or `review`, or `None`.

Out of scope: planning sessions (started from `plan_commands` in `planning.py`), continuation and rebase sessions within an attempt, changing `chitty join` (`TASK-10387`), and sessions started by hand. No new frontmatter field; if History grows too large, a separate metadata file can come later.

## Acceptance Criteria

- [ ] `tests/test_run_agent_history.py::test_run_records_agent`: `chitty run` on a `todo` ticket with `--agent writer` (a fake agent script that copies the ticket file when it starts) leaves a History entry `ran work with agent_commands.writer`, already present in the copy; without `--agent` the entry names `agent_command`.
- [ ] A Hypothesis property test in `tests/test_run_agent_history.py` calling `last_agent` directly: for any sequence of History entries mixing agent entries for several modes with other entries, it returns the agent of the newest entry for the asked mode, or `None` when there is none.

## Notes

### 2026-12-07T21:18:07Z quick-hazel-otter

The review checkout requirement is based on an outdated runner design: `src/chitty/run.py` records review outcomes with `branch_repo` or `work_repo`, and `_prepare_review` / `_fail_review` edit the ticket worktree. `docs/plan/next-action-and-runner.md` says ticket files change only on their branch. Main can still have the old `todo` ticket, so writing the review event there would fork History and cause conflicts or lose the event on landing. Decide whether to record review attempts on the ticket branch instead (recommended, matching current status changes), and update the requirement and review test accordingly.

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
