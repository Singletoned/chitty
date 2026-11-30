---
title: Stop the runner blaming tickets for problems outside them (parent)
status: backlog
labels:
  - parent
created: 2026-11-30
moved_from: TASK-EDDJVK
---

## Description

Parent, grouped in backlog triage 2026-11-30. The runner sends healthy tickets to error or repair when the real cause is outside the ticket: a missing model, a flaky test on main, a dirty worktree, a stray lock file, an agent that exits without working. TASK-496 classifies failures as environment or ticket; the other children become small rules on top of that classification, so plan TASK-496 first.

## History

- 2026-11-30T20:28:55Z sunny-bronze-yellowhammer → backlog
- 2026-11-30T20:36:01Z sunny-bronze-yellowhammer: renumbered from TASK-EDDJVK
