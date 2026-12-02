---
title: Explain transition note requirement before editing
status: dropped
created: 2026-12-02
---

## Description

The work guide directs agents to write a note and then set to-plan, but the transition rejects an earlier note and requires --note in the same command. Update the guide or accept the immediately preceding note.

## Notes

### 2026-12-02T15:48:27Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:27Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:27Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:52Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:52Z kind-ebony-gannet backlog → dropped
