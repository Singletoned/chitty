---
title: 'Plan guide: how to write a parent ticket'
status: to-approve
labels:
  - untestable
  - guide
priority: medium
depends_on:
  - TASK-10580
created: 2026-12-21
moved_from: TASK-NXFV7T
---

## Description

After `TASK-10580`, `chitty run` closes a parent ticket when its children finish, but only if the ticket has the label `parent`, lists its children in `depends_on` and has no acceptance criteria. No guide says this, so planners will keep writing closing instructions by hand, or link children only with an `epic:` label and leave the parent open.

In `src/chitty/roles/plan.md`, next to the advice on grouping tickets with an `epic:<name>` label, tell planners that:

- a ticket that only groups others gets the label `parent`, a `depends_on` entry for every child (including any added later), and no acceptance criteria;
- it then waits in `backlog` with no owner, and `chitty run` can close it automatically once every child is `done` or `dropped`, so its description needs no closing instructions.

Keep it to about two sentences. The planner controls only these settings, so leave out the runner's other conditions (held, archived, has a branch, `--ticket`). The guide grows because no command can tell that a ticket only groups others: the planner has to say so.

Out of scope: other guides, and changing existing parent tickets.

## History

- 2026-12-21T22:17:08Z plan-loop → planning
- 2026-12-21T22:17:22Z plan-loop planning → cold-read
- 2026-12-21T22:17:48Z plan-loop: cold read
- 2026-12-21T22:17:50Z plan-loop cold-read → planning
- 2026-12-21T22:18:18Z plan-loop: changed description
- 2026-12-21T22:18:20Z plan-loop planning → cold-read
- 2026-12-21T22:18:47Z plan-loop: cold read
- 2026-12-21T22:18:49Z plan-loop cold-read → planning
- 2026-12-21T22:19:11Z plan-loop: changed description
- 2026-12-21T22:19:13Z plan-loop planning → cold-read
- 2026-12-21T22:19:33Z plan-loop: cold read
- 2026-12-21T22:19:35Z plan-loop cold-read → planning
- 2026-12-21T22:19:58Z plan-loop planning → to-approve
- 2026-12-21T22:22:07Z plan-loop: renumbered from TASK-NXFV7T
