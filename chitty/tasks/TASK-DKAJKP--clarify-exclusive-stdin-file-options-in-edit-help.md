---
title: Clarify exclusive stdin file options in edit help
status: dropped
created: 2026-12-09
provisional: true
---

## Description

A worker passed --summary-file - and --note-file - together and only learned after failure that stdin can be used by one file option. Document this restriction in the edit help near the file options to avoid a failed invocation.

## Notes

### 2026-12-09T21:08:17Z quick-white-gannet

Suggestion origin: circuitry

## Summary

The error already says only one file option can read stdin; one failed command is not worth a help change.

## History

- 2026-12-09T21:08:17Z quick-white-gannet → backlog
- 2026-12-09T21:08:17Z quick-white-gannet: changed notes
- 2026-12-09T21:18:22Z quick-white-gannet: changed summary
- 2026-12-09T21:18:22Z quick-white-gannet backlog → dropped
