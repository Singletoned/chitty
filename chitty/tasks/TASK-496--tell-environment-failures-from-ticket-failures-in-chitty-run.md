---
title: Tell environment failures from ticket failures in `chitty run`
status: dropped
labels:
  - epic:TASK-10149
  - owner:plan-loop
priority: next
created: 2026-11-21
---

## Description

On 2026-11-20 the runner blamed healthy tickets for problems outside them three times. (1) Agent could not start: `--model gpt-6.2-terra` does not exist in Pi, and TASK-384 and TASK-474 went `doing` → `error`. (2) Flaky test on `main`: `tests/test_property_blockers.py` mutant 1 survived about one run in ten, so the pre-session `check` failed and TASK-384 went to `error` with no agent. (3) A landing rebase stopped on a ticket-file conflict and the loop exited, leaving the worktree mid-rebase. Each needed a person or planner agent to diagnose and reset. Suggest the runner classify each failure: ticket failures (the agent ran and the work is wrong, or check fails only on the ticket branch) are recorded on the ticket as today; environment failures (agent exits within seconds with no commits, unknown model, `check` also fails on `main`, a Git operation fails) leave the ticket status unchanged, are reported loudly, and pause the loop until fixed. A cheap discriminator for a failing pre-session check: run the same check on `main` (or reuse a cached result for the current `main` tip); if it fails there too, it is not this ticket. Related narrower suggestions filed the same day: agent start failures, and landing conflicts.

## Notes

Suggestion origin: chitty

## Summary

All three incidents this suggestion cites are already handled: agent start failures leave the ticket alone and stop the loop (TASK-486), a failing check on a `todo` ticket with no work is blamed on `main` (TASK-583), and a landing rebase conflict is now aborted instead of left half-done. Resolving ticket-file conflicts at landing has its own tickets (TASK-497, TASK-359).

No incident needs a general "environment or ticket" classifier. Each sibling under the parent can be planned as a small rule on its own, as TASK-486 and TASK-583 were. I suggest dropping this ticket and removing "plan TASK-496 first" from the parent's description (Stop the runner blaming tickets for problems outside them, TASK-10149).

## History

- 2026-11-21T07:57:59Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:01Z nimble-umber-gannet: changed notes
- 2026-11-30T20:29:21Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:24Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:28Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:05Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:33:55Z plan-loop: changed owner
- 2026-12-01T14:33:55Z plan-loop to-plan → planning
- 2026-12-01T14:52:58Z human: changed summary
- 2026-12-01T14:52:58Z human planning → dropped
