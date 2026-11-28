---
title: Allow multiple file options from stdin
status: dropped
created: 2026-11-28
---

## Description

Attempting to supply both summary and note through stdin to chitty edit fails; supporting separate stdin documents or explaining the limitation in help would prevent this slip.

## Notes

Suggestion origin: circuitry

## Summary

Already handled: `chitty edit --summary-file - --note-file -` exits 2 with "only one file option can read stdin: --note-file, --summary-file" (checked 2026-11-28 on `main`). Put the other texts in files.

## History

- 2026-11-28T13:02:09Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:09Z mellow-pearl-adder: changed notes
- 2026-11-28T20:11:24Z mellow-pearl-adder: changed summary
- 2026-11-28T20:11:24Z mellow-pearl-adder backlog → dropped
