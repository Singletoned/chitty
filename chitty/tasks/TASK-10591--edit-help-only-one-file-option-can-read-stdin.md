---
title: 'Edit help: only one file option can read stdin'
status: planning
priority: low
created: 2026-12-21
moved_from: TASK-RRNHFN
---

## Description

While planning TASK-39, using --plan-file - and --note-file - with one heredoc failed because only one file option can read stdin. The error explains the restriction, but the edit help does not mention it; document the restriction next to the file options to avoid a failed command.

## Notes

### 2026-12-21T20:41:47Z quick-zinc-ibis

Suggestion origin: sump

## History

- 2026-12-21T20:41:46Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:47Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:54Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:54Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-RRNHFN
- 2026-12-22T15:54:48Z plan-loop to-plan → planning
