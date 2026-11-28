---
title: Keep the failing check output when `chitty run` says main fails the check
status: planning
created: 2026-11-28
---

## Description

In circuitry on 2026-11-28, `chitty run --loop` stopped at 13:02 with "main fails the check (check exited with status 2; output in `.chitty/check.log`)". When an agent went to diagnose it, the evidence was gone. The run log `.git/chitty/run/CIRCUIT-137-20261128130217529566Z.log` was 0 bytes, and `.chitty/check.log` sits in the ticket worktree (`.worktrees/circuit-137`), so the next run overwrote it at 16:16. The cause had to be inferred from git history: a date-dependent scraper test, fixed in `bdf8d8f`. Suggested fix: when the main check fails, copy the check output into the run log or a timestamped file under `.git/chitty/run/`, and print its absolute path and the last ~30 lines in the error. The error should also say which checkout `.chitty/check.log` is relative to.

## Notes

Suggestion origin: circuitry

## History

- 2026-11-28T19:56:23Z witty-white-ibis → backlog
- 2026-11-28T19:56:24Z witty-white-ibis: changed notes
- 2026-11-28T20:27:07Z witty-white-ibis backlog → planning
