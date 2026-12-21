---
title: 'Coverage floor: name the files and lines that lost coverage'
status: dropped
created: 2026-12-21
provisional: true
---

## Description

When `make test` fails the coverage floor (`src/chitty_dev/coverage_floor.py`), it prints only the two totals, e.g. `Coverage fell: 93.615 < 93.629`. On 2026-12-17/18 two work agents (TASK-10535, TASK-10550) set their tickets to `blocked` with "fix or refresh the coverage baseline" instead of finding the cause. For TASK-10550 the cause took one comparison to find: per-file `missing_lines` in `tmp/coverage.json` against the baseline run showed that only `src/chitty/inbox.py` differed (an unreachable branch, plus a fallback that had lost its only test). Coverage was otherwise deterministic: every other file matched exactly.

Proposal: record per-file missing lines and branches with the baseline totals, and on failure print the files whose coverage fell, with their newly missing line numbers. Agents can then fix the gap instead of blocking.

## Notes

### 2026-12-21T20:41:50Z quick-zinc-ibis

Suggestion origin: chitty

## Summary

Duplicate of TASK-10522 (save per-line coverage with each coverage-floor record, and name the lost lines on failure).

## History

- 2026-12-21T20:41:50Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:50Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:54Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:54Z quick-zinc-ibis backlog → dropped
