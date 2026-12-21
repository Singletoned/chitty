---
title: 'Worker stall: retry once with `fallback_agent`'
status: dropped
labels:
  - epic:agent-refusals
priority: medium
depends_on:
  - TASK-10585
created: 2026-12-21
moved_from: TASK-JJ8H44
---

## Description

A work agent sometimes ends every session without finishing or changing the ticket's status, for example because its model's policy stops it doing the work. `chitty run` then moves the ticket to `error`, or stops the loop if the agent committed nothing. Another model could often do the work.

TASK-10585 adds the optional `fallback_agent` setting and uses it when a review stalls. Use it for work too. When a work agent stalls (`AgentStalled` in `src/chitty/run.py`), the runner starts a fresh work session with the fallback agent, in the same run and worktree. The worktree keeps whatever the first agent left, committed or not.

As in TASK-10585:

- the fallback follows the same session rules as the first agent, and the status it sets counts like any other;
- arguments forwarded after `--` are not passed to it;
- the ticket's History records its attempt;
- there is no second attempt when `fallback_agent` is unset or is the agent that just stalled.

If the fallback stalls or exits non-zero, the failure goes through the existing handler for a failed work agent in `_run_ticket_with_log`, whose rules do not change. Two things need care:

- The message gives the first agent's `Stopped because:` reason as well as the fallback's failure.
- The runner's own History commit for the fallback must not make the handler think an agent committed something.

Update the descriptions of `fallback_agent` in `docs/plan/config.md` and `docs/plan/next-action-and-runner.md`.

Out of scope: work agents that time out or exit non-zero on the first attempt; repair agents; a worker that sets `blocked` when it declines (TASK-10586).

No property test: the cases are a small fixed set and the behaviour is in external processes.

## Acceptance Criteria

- [ ] `tests/test_run_fallback.py::test_stalled_work_uses_fallback`, parametrized over a first agent that commits nothing, one that only adds a note, one that commits a file and one that leaves an uncommitted file, each then stalling: with `fallback_agent` set, a `todo` ticket ends the run in `review` when the fallback finishes it. History names both agents' attempts, the fallback can read any file the first agent left, and an argument forwarded after `--` reaches only the first agent.
- [ ] `tests/test_run_fallback.py::test_failed_work_fallback`, parametrized over a fallback that stalls with its own stop reason and one that prints a message and exits non-zero: when neither agent commits anything, the fallback was started, the run exits 1 with the ticket back in `todo`, and its error output contains the first agent's stop reason and the fallback's stop reason or message. When either agent (one case each) added a note, the ticket ends in `error` and its error note contains both.
- [ ] Regression tests: `tests/test_run_fallback.py::test_no_second_work_attempt` shows that a stalled work agent selected with `--agent` that is also the `fallback_agent` is not started again as a fallback. `tests/test_run_continue.py::test_stall_without_commits_stops_and_leaves_todo` and `tests/test_run_continue.py::test_notes_are_not_progress` still pass unchanged, with `fallback_agent` unset.

## Summary

When a work agent stops without finishing, for example because it declines the work, `chitty run` moves the ticket to `error` or stops the loop. The ticket then waits for a person, although another model could often do it.


When a work agent stalls, the runner starts one fresh work session with the `fallback_agent`, in the same run and worktree. If that fails too, the ticket is handled as a failed work agent is today, with both agents' reasons in the message.


Work carries on without a person, as the "Reviewer refusal" ticket (TASK-10585) does for reviews, and it uses the same setting.

Confirmed refusals by workers are rare: I found one in about 2,400 runner logs. The same retry also covers workers that give up for no good reason, which appears in about ten more logs, mostly from November. I rejected a separate setting for work, because nothing yet needs a different agent for each.

## History

- 2026-12-21T22:32:20Z plan-loop → planning
- 2026-12-21T22:33:07Z plan-loop planning → cold-read
- 2026-12-21T22:33:39Z plan-loop: cold read
- 2026-12-21T22:33:41Z plan-loop cold-read → planning
- 2026-12-21T22:33:56Z plan-loop: changed acceptance criteria
- 2026-12-21T22:34:03Z plan-loop planning → cold-read
- 2026-12-21T22:34:46Z plan-loop: cold read
- 2026-12-21T22:34:47Z plan-loop cold-read → planning
- 2026-12-21T22:34:56Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:34:57Z plan-loop planning → cold-read
- 2026-12-21T22:35:33Z plan-loop: cold read
- 2026-12-21T22:35:35Z plan-loop cold-read → planning
- 2026-12-21T22:35:40Z plan-loop: changed acceptance criteria
- 2026-12-21T22:35:43Z plan-loop planning → cold-read
- 2026-12-21T22:36:25Z plan-loop: cold read
- 2026-12-21T22:36:27Z plan-loop cold-read → planning
- 2026-12-21T22:36:37Z plan-loop planning → to-approve
- 2026-12-21T22:36:40Z plan-loop: renumbered from TASK-JJ8H44
- 2026-12-21T23:26:26Z human: changed summary
- 2026-12-21T23:26:26Z human to-approve → dropped
