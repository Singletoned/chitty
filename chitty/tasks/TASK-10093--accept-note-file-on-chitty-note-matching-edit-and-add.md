---
title: Accept `--note-file` on `chitty note`, matching `edit` and `add`
status: dropped
created: 2026-11-28
---

## Description

A planner ran `chitty note TASK-591 --note-file -` and got "No such option --note-file. Did you mean --file?". `chitty edit` and `chitty add` both call the same option `--note-file`, so the name is easy to carry over. Accept `--note-file` on `chitty note` too (or rename `--file` to it), so one name works everywhere.

## Notes

Suggestion origin: chitty

## Summary

Fixed directly on a hotfix branch (`9edd329c7` on `main`), so no ticket work is needed.

## History

- 2026-11-28T13:02:01Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:01Z mellow-pearl-adder: changed notes
- 2026-11-28T13:13:59Z mellow-pearl-adder: changed summary
- 2026-11-28T13:13:59Z mellow-pearl-adder backlog → dropped
