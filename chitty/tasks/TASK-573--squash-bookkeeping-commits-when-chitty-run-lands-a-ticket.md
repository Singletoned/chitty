---
title: Squash bookkeeping commits when `chitty run` lands a ticket
status: planning
labels:
  - epic:TASK-10154
owner: plan-loop
depends_on:
  - TASK-339
  - TASK-574
created: 2026-11-22
---

## Description

After `TASK-339` lands (`git.squash_bookkeeping`), call it in `_land_locked` in `src/chitty/run.py` right after `git.add_task_trailers`, on every landing attempt, with the context directories relative to the main checkout. To be planned against what `TASK-339` lands.

## History

- 2026-11-22T10:10:57Z friendly-jade-stoat → todo
- 2026-11-22T10:11:46Z friendly-jade-stoat: changed description
- 2026-11-22T10:11:46Z friendly-jade-stoat todo → backlog
- 2026-11-22T10:14:11Z friendly-jade-stoat: changed dependencies
- 2026-11-30T20:29:44Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:40Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:41Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:36:46Z plan-loop: changed owner
- 2026-12-02T14:36:46Z plan-loop to-plan → planning
