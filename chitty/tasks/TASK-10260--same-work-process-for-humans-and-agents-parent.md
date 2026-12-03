---
title: Same work process for humans and agents (parent)
status: planning
labels:
  - parent
owner: plan-loop
created: 2026-12-02
moved_from: TASK-VQAEEE
---

## Description

The person decided (2026-12-02): the process of work should be as similar as possible for humans and agents. A command that does a step for a human can do it for an agent too. Order of preference: automation > agent > human.

Today several steps exist only as guide text or runner internals, so a human (or an agent started by hand) has to do them by hand. Example: TASK-10236 (hand-started work has no command to create the ticket worktree; the runner creates it internally).

Outcome: review every agent process (plan, cold read, work, review, land, inbox triage, runner setup) and list each step a human or hand-started agent does by hand or guesses, then ticket each as a command or automation shared by the runner and by hand. Candidates already in the backlog: TASK-10236 (`chitty start`), TASK-10217 (check runner setup), TASK-10075 (one command to land a passed ticket).

Out of scope: building the commands here; each gets its own ticket.

## History

- 2026-12-02T17:14:09Z kind-ebony-gannet → to-plan
- 2026-12-02T17:14:15Z kind-ebony-gannet: renumbered from TASK-VQAEEE
- 2026-12-03T20:23:56Z plan-loop: changed owner
- 2026-12-03T20:23:56Z plan-loop to-plan → planning
