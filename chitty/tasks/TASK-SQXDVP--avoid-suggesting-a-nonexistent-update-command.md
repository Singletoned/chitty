---
title: Avoid suggesting a nonexistent update command
status: dropped
created: 2026-12-16
provisional: true
---

## Description

Running chitty update --help reports no command update; use chitty edit. This is confusing when looking for the task editing command; consider supporting update as an alias or improving command discovery.

## Notes

### 2026-12-16T20:54:41Z golden-white-urchin

Suggestion origin: echonomicon

## Summary

Already done: `chitty update` now fails with "no command 'update'; use `chitty edit`".

## History

- 2026-12-16T20:54:39Z golden-white-urchin → backlog
- 2026-12-16T20:54:41Z golden-white-urchin: changed notes
- 2026-12-16T20:58:20Z golden-white-urchin: changed summary
- 2026-12-16T20:58:20Z golden-white-urchin backlog → dropped
