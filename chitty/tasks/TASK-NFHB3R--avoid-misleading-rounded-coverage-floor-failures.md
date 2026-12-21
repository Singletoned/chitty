---
title: Avoid misleading rounded coverage floor failures
status: dropped
created: 2026-12-21
provisional: true
---

## Description

On TASK-10542, make test passed 2098 tests and 769 subtests but failed the coverage floor at 93.54769865547414% versus 93.54861654456221%; both are displayed as 93.55%. Consider an actionable tolerance or reporting sufficient precision so tiny differences do not appear equal.

## Notes

### 2026-12-21T20:41:50Z quick-zinc-ibis

Suggestion origin: chitty

## Summary

Superseded by TASK-10522. The failure line already prints both totals at full precision; naming the lost lines is the useful fix.

## History

- 2026-12-21T20:41:50Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:50Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:56Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:56Z quick-zinc-ibis backlog → dropped
