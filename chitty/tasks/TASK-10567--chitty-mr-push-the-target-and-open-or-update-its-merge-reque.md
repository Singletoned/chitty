---
title: '`chitty mr`: push the target and open or update its merge request'
status: planning
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10563
created: 2026-12-19
moved_from: TASK-NJSM3H
---

## Description

Design: `docs/plan/merge-requests.md`. `chitty mr` pushes the recorded target branch (from `chitty target`) to its remote and opens a merge request into the configured `main_branch`, or updates the existing one. It picks `gh` or `glab` from the remote URL and fails clearly for other hosts. It drafts the title and description from the tickets that landed on the target since `main_branch`. This is the one command that pushes; the guides should say agents run it only when the person or a ticket explicitly says to. To settle in planning: which remote (the target's upstream, else `origin`), and whether the draft can be edited before opening.

## History

- 2026-12-19T20:52:48Z witty-umber-adder → to-plan
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-NJSM3H
- 2026-12-20T09:38:53Z plan-loop to-plan → planning
