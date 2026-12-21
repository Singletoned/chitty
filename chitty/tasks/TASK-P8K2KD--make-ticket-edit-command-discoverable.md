---
title: Make ticket edit command discoverable
status: dropped
created: 2026-12-21
provisional: true
---

## Description

I tried chitty update after creating a ticket; the CLI corrected me to chitty edit. Consider exposing update as an alias or mentioning edit in add output.

## Notes

### 2026-12-21T20:41:52Z quick-zinc-ibis

Suggestion origin: sump

## Summary

Duplicate of TASK-10588. `chitty update` already says to use `chitty edit` (`COMMAND_HINTS` in `src/chitty/cli.py`).

## History

- 2026-12-21T20:41:52Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:52Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:47Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:47Z quick-zinc-ibis backlog → dropped
