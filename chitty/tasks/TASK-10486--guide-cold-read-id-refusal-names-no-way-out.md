---
title: '`guide cold-read <ID>`: refusal names no way out'
status: done
labels:
  - bug
priority: medium
created: 2026-12-12
moved_from: TASK-ZJA4N4
---

## Description

`chitty guide cold-read <ID>` prints the reader's guide. `chitty cold-read <ID>` moves the ticket to `cold-read`, passes that guide to the configured reader, then moves it back to `planning`. A planner who runs `chitty guide cold-read <ID>` by hand on a ticket in `planning` gets this refusal from `cold_read_checkout` in `src/chitty/store.py`:

`CIRCUIT-157 is planning in this checkout, not cold-read; run this in the checkout where it is being planned (see git worktree list)`

They are already in that checkout, so no checkout satisfies the message. The no-copy refusal in the same function has the same gap.

Change both refusals in `cold_read_checkout` to say: to cold-read the ticket, run `chitty cold-read <ID>` (with the real ID) in a checkout where it is in `planning`. That command accepts only `planning` or `cold-read` (`cold_read` in `src/chitty/run.py`), so the message must name `planning` as the prerequisite. Help text has no test (the repository does not test guide phrasing). Keep the existing start of each message (`<ID> is <status> in this checkout, not cold-read` and `<ID> has no copy in this checkout`). Also change the `chitty guide cold-read TASK-12` example line in both help texts in `src/chitty/cli.py` (`TICKETS_GUIDE_HELP` and the `guide_` docstring) so it says this is the reader's guide that `chitty cold-read` passes, not the way to cold-read a ticket.

Out of scope: letting `guide cold-read <ID>` run on a `planning` ticket. That would let a reader start without `chitty cold-read` setting the status and recording the read. The "multiple worktrees" refusal stays as it is.

## Acceptance Criteria

- [x] `tests/test_guide_cold_read.py::test_ticket_status` (Hypothesis, over every status in `STATUSES`) also asserts that for each status other than `cold-read`, stderr contains `chitty cold-read TASK-1` and `planning`.
- [x] `tests/test_guide_cold_read.py::test_finds_plan_worktree` also asserts that when no worktree holds the ticket in `cold-read`, stderr contains `chitty cold-read TASK-1` and `planning`, both with and without a copy in the main checkout.

## Plan

Extend the existing status and worktree tests to assert actionable cold-read guidance, verify they fail, then update both refusals and guide examples and run checks.

## Notes

### 2026-12-14T19:08:29Z open-indigo-otter

Before the fix, both targeted tests failed as expected: status backlog and no-copy worktree errors lacked the cold-read command.

### 2026-12-14T19:19:12Z zesty-jade-dormouse

Reviewed: Refusals and both help examples match the ticket; make check and make test pass (2012 tests).
1: pass - test_ticket_status passes in make test; with its changes applied to the merge base, pytest fails for backlog because stderr lacks chitty cold-read TASK-1.
2: pass - test_finds_plan_worktree passes in make test; with its changes applied to the merge base, pytest fails for no copy because stderr lacks chitty cold-read TASK-1. The generated cases cover both main checkout copy states.

## Summary

Cold-read guide refusals now give the command and planning prerequisite; help examples identify the reader guide. Extended property tests failed before the fix and pass afterwards; make check and make test pass.

## History

- 2026-12-12T11:17:54Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:54Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:10Z plucky-zinc-wren: changed title, labels, priority, notes
- 2026-12-12T11:20:10Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZJA4N4
- 2026-12-12T11:32:02Z plan-loop: changed owner
- 2026-12-12T11:32:02Z plan-loop to-plan → planning
- 2026-12-12T11:32:44Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T11:32:46Z plan-loop planning → cold-read
- 2026-12-12T11:33:15Z plan-loop: cold read
- 2026-12-12T11:33:16Z plan-loop cold-read → planning
- 2026-12-12T11:33:29Z plan-loop: changed description
- 2026-12-12T11:33:31Z plan-loop planning → cold-read
- 2026-12-12T11:33:54Z plan-loop: cold read
- 2026-12-12T11:33:55Z plan-loop cold-read → planning
- 2026-12-12T11:34:05Z plan-loop: changed description
- 2026-12-12T11:34:06Z plan-loop planning → cold-read
- 2026-12-12T11:34:26Z plan-loop: cold read
- 2026-12-12T11:34:27Z plan-loop cold-read → planning
- 2026-12-12T11:34:31Z plan-loop: changed acceptance criteria
- 2026-12-12T11:34:31Z plan-loop planning → to-approve
- 2026-12-12T19:56:50Z human to-approve → todo
- 2026-12-14T18:24:06Z zesty-ochre-toad: changed owner
- 2026-12-14T19:05:39Z open-indigo-otter todo → doing
- 2026-12-14T19:07:59Z open-indigo-otter: ran work with agent_command
- 2026-12-14T19:08:09Z open-indigo-otter: wrote the plan
- 2026-12-14T19:08:29Z open-indigo-otter: changed notes
- 2026-12-14T19:11:09Z open-indigo-otter: changed summary
- 2026-12-14T19:13:08Z open-indigo-otter: changed owner
- 2026-12-14T19:13:08Z open-indigo-otter doing → review
- 2026-12-14T19:16:17Z zesty-jade-dormouse: ran review with agent_command
- 2026-12-14T19:19:12Z zesty-jade-dormouse: changed notes; ticked acceptance criteria
- 2026-12-14T19:19:12Z zesty-jade-dormouse review → done
