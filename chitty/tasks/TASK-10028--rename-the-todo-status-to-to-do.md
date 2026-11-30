---
title: Rename the `todo` status to `to-do`
status: dropped
labels:
  - needs-minor
  - epic:TASK-607
created: 2026-11-25
moved_from: TASK-KD5X8V
---

## Description

Decided with the person, 2026-11-25: rename the `todo` status to `to-do`, to match `to-plan` (`TASK-10026`), so the waiting statuses read alike: `to-plan` / `planning`, `to-do` / `doing`.

To settle while planning: `chitty fix` migrating existing ticket files in every repository that uses Chitty, whether `todo` is still read (and for how long) so tickets on unlanded branches and older Chitty versions keep working, the `-s` choices and help text, the guides, runner prompts and messages, and `chitty.toml` or MCP values that name statuses. Plan it with `TASK-10026` and `TASK-599`, which also change the status set, so the migration machinery is built once.

## Summary

Dropped by the person, Backlog triage, 2026-11-30: keep the `todo` status name.

## History

- 2026-11-25T23:00:35Z golden-coral-stoat → backlog
- 2026-11-25T23:00:53Z golden-coral-stoat: renumbered from TASK-KD5X8V
- 2026-11-30T20:31:01Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:36Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:40Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:37:55Z sunny-bronze-yellowhammer: replaced notes
- 2026-11-30T21:37:56Z sunny-bronze-yellowhammer: changed labels, summary
- 2026-11-30T21:37:56Z sunny-bronze-yellowhammer backlog → dropped
