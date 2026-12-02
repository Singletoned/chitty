---
title: Explain transition note requirement before separate note
status: dropped
created: 2026-12-02
---

## Description

A work guide asks for a note then a status change, but moving doing to to-plan rejects an earlier note and requires it in the same command. Clarify this requirement in the guide.

## Notes

### 2026-12-02T15:48:35Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:35Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:35Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:54Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:54Z kind-ebony-gannet backlog → dropped
