---
title: Coverage floor fails in-flight branches when main raises coverage
status: dropped
created: 2026-12-21
provisional: true
---

## Description

When another ticket lands on `main` and raises coverage while a worker branch is in flight, `chitty edit <ID> -s review` fails `make test` on `coverage_floor` even though the branch did not change coverage.

Evidence: while working on `TASK-10506` (docstring/guide-only changes), `TASK-10508` landed on `main` and raised `main`'s coverage from `93.48897%` to `93.49425%`. Running `chitty edit TASK-10506 -s review` then failed with `Coverage fell: 93.48896980081388 < 93.49425123187888` after all 2079 tests passed (338s lost), because `chitty_dev/coverage_floor.py` compares against `git log --first-parent main` instead of the branch's merge-base with `main`. Rebase onto `main` worked around it.

## Notes

### 2026-12-21T20:41:44Z quick-zinc-ibis

Suggestion origin: chitty

## Summary

Already fixed: `src/chitty_dev/coverage_floor.py` takes its baseline from `git merge-base HEAD main` (commit 541fc4da7).

## History

- 2026-12-21T20:41:43Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:44Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:48Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:48Z quick-zinc-ibis backlog → dropped
