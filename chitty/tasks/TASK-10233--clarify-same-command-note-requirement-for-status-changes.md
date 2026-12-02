---
title: Clarify same-command note requirement for status changes
status: dropped
created: 2026-12-02
---

## Description

Moving a ticket to to-plan after recording a note failed because the note must be supplied in the same edit command; the work guide does not say this. Document the requirement in the guide.

## Notes

### 2026-12-02T15:48:26Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:26Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:26Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:49Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:49Z kind-ebony-gannet backlog → dropped
