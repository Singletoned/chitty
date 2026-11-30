---
title: Capture chitty run failures in Sump
status: backlog
labels:
  - epic:TASK-10153
priority: next
created: 2026-11-27
---

## Description

Unattended `chitty run` failures (the configured check failing, a ticket moving to `error`, the runner itself crashing) are only in `.git/chitty/run/*.log` and ticket notes, spread across checkouts.

`chitty run` already calls a configured `error_reporter` command (`TASK-289`; example in `docs/plan/config.md`). Decided by the person, 2026-11-30: Chitty must not depend on Sump or any particular error tracker. Other repositories may use another tracker, and production projects may use Sentry. Sump is only this repository's choice.

To plan: check which of the failures above reach `error_reporter` today and route the missing ones through it, with the ticket ID, log path and log tail as context; then set `error_reporter` to Sump in this repository's `chitty.toml`.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:48:56Z mellow-amber-wren → backlog
- 2026-11-27T08:48:57Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:46Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:58Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:06Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T21:38:27Z sunny-bronze-yellowhammer: changed priority
