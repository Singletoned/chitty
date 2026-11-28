---
title: "`renumber` misses references to a ticket from tickets renumbered earlier in the same run"
status: dropped
created: 2026-11-28
---

## Description

In circuitry on 2026-11-27, I renumbered three provisional tickets in order: K7FYQE to CIRCUIT-138, then YWYXE3 to 139, then TJY9C6 to 140. The description of 138 says "`CIRCUIT-YWYXE3` adds the screenshots", and that reference was not rewritten when YWYXE3 became 139. `depends_on` fields were rewritten correctly. `renumber --help` says references are rewritten for a unique ID. Expected: description references are rewritten in every ticket, including ones renumbered earlier in the run. Better: renumber all provisional tickets on a branch in one command, which also avoids passing paths: `renumber CIRCUIT-K7FYQE` failed with "not a task file", so a path from `chitty path` was needed.

## Notes

Suggestion origin: circuitry

## Summary

Duplicate of `TASK-10109`.

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:02Z mellow-pearl-adder: changed notes
- 2026-11-28T13:08:38Z mellow-pearl-adder: changed summary
- 2026-11-28T13:08:38Z mellow-pearl-adder backlog → dropped
