---
title: Explain same-command note requirement in status help
status: dropped
created: 2026-12-02
---

## Description

Moving a task from doing to to-plan rejects a previously recorded note and requires another note in the same command; explain this requirement in edit help or accept the existing note.

## Notes

### 2026-12-02T15:48:22Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:22Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:22Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:47Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:47Z kind-ebony-gannet backlog → dropped
