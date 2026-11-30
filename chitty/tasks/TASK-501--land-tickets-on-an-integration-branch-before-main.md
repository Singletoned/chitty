---
title: Land tickets on an integration branch before `main`
status: dropped
labels:
  - epic:TASK-10154
created: 2026-11-21
---

## Description

Owner idea 2026-11-20, after a morning of half-states on `main`: the runner claimed tickets by committing on `main` while their branches already existed (`TASK-276` twice, `TASK-378`, `TASK-471`), so `main` held ticket states the branches lacked; reviews stopped on rebase conflicts in ticket files and workers were refused writes. A release or integration branch would gather landed tickets (and runner bookkeeping) before they reach `main`, so `main` only moves in checked batches. Questions to settle in planning: which branch the runner claims on and rebases onto, how `make release` relates to it, and whether `TASK-384` (claim on the ticket branch) and `TASK-370` (rebase before every work session) already remove most of the need.

## Notes

Suggestion origin: chitty

## Summary

Dropped by the person, 2026-11-30. Claiming tickets on their branch (TASK-384) and rebasing work worktrees onto main (TASK-370) fixed the half-states that prompted it; remaining landing problems are in TASK-10154.

## History

- 2026-11-21T07:58:06Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:07Z nimble-umber-gannet: changed notes
- 2026-11-30T20:29:42Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:38Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:30Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:47:59Z sunny-bronze-yellowhammer: changed labels, summary
- 2026-11-30T21:47:59Z sunny-bronze-yellowhammer backlog → dropped
