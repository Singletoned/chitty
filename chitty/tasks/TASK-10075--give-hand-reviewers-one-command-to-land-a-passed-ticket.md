---
title: Give hand reviewers one command to land a passed ticket
status: planning
labels:
  - epic:TASK-10148
  - epic:TASK-10260
owner: plan-loop
created: 2026-11-27
---

## Description

`AGENTS.md` tells a reviewer started by hand to rebase the branch onto `main`, run the checks and fast-forward `main`. On 2026-11-26, while landing five reviewed `untestable` tickets by hand:

- `main` moved during the 4-minute `make check`, so `git merge --ff-only` failed. A pipe to `tail` hid the failure, and the script reported the ticket as landed when it was not.
- Two tickets (`TASK-A48DB7`, `TASK-HR7PKP`) landed with provisional IDs, because the by-hand steps do not include the renumbering that `chitty run` does before landing.
- `TASK-10033` and `TASK-HR7PKP` edited the same bullets; the second one needed a by-hand conflict fix after the first landed.

The reviewer had to write a retry script (rebase, check, ff, re-rebase if `main` moved). A `chitty` command that lands one passed branch the way the runner does (renumber, rebase, setup, checks, fast-forward, retry when `main` moves) would remove all of this, and `AGENTS.md` could point to it.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:14Z mellow-amber-wren → backlog
- 2026-11-27T08:49:15Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:18Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:03Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:23Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T17:14:28Z kind-ebony-gannet: changed labels
- 2026-12-03T10:43:57Z plan-loop: changed owner
- 2026-12-03T10:43:57Z plan-loop to-plan → planning
