---
title: Accept `--note-file` on `chitty note`, matching `edit` and `add`
status: backlog
created: 2026-11-28
---

## Description

A planner ran `chitty note TASK-591 --note-file -` and got "No such option --note-file. Did you mean --file?". `chitty edit` and `chitty add` both call the same option `--note-file`, so the name is easy to carry over. Accept `--note-file` on `chitty note` too (or rename `--file` to it), so one name works everywhere.

## Notes

Suggestion origin: chitty

## History

- 2026-11-28T13:02:01Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:01Z mellow-pearl-adder: changed notes
