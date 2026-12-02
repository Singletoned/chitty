---
title: Explain same-command note requirement in edit help
status: dropped
created: 2026-12-02
---

## Description

Moving a task from doing to to-plan failed after adding the reason in a separate edit, because the transition requires a note in the same command. Show that requirement in edit help and transition guidance.

## Notes

### 2026-12-02T15:48:38Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:38Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:59Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:59Z kind-ebony-gannet backlog → dropped
