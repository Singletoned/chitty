---
title: Coverage floor can reject fully covered changes
status: dropped
created: 2026-12-21
provisional: true
---

## Description

On TASK-10535, all 2093 tests and 769 subtests passed and all changed production lines and branches were covered, but make test rejected 93.54402448572853% against the recorded 93.54723961297667% baseline. Consider avoiding false failures caused by tiny baseline differences while preserving meaningful coverage enforcement.

## Notes

### 2026-12-21T20:41:45Z quick-zinc-ibis

Suggestion origin: chitty

## Summary

Superseded by TASK-10522. Tiny drops come from flaky coverage; naming the lost lines finds the cause, where a tolerance would hide real losses.

## History

- 2026-12-21T20:41:45Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:45Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:55Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:55Z quick-zinc-ibis backlog → dropped
