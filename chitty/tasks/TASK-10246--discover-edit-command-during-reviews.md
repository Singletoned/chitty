---
title: Discover edit command during reviews
status: dropped
created: 2026-12-02
---

## Description

While recording a review I tried chitty update --help; the CLI reported the correct command is edit. Consider making update an alias or making the edit command more discoverable in the review guide.

## Notes

### 2026-12-02T15:48:33Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Junk: already fixed. `COMMAND_HINTS` in `src/chitty/cli.py` maps `update` to `edit`, so `chitty update` now says to use `chitty edit`.

## History

- 2026-12-02T15:48:32Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:33Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:25Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:25Z kind-ebony-gannet backlog → dropped
