---
title: Document blocked status note requirement in edit help
status: dropped
created: 2026-12-02
---

## Description

chitty edit --help does not say that setting blocked requires a note in the same command; the command fails after preparing a complete summary. Document the requirement in the status help.

## Notes

### 2026-12-02T15:48:35Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. A transition that needs a note now fails with "... in the same `chitty edit` command; an earlier note does not count" (`SAME_COMMAND` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:35Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:35Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:56Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:56Z kind-ebony-gannet backlog → dropped
