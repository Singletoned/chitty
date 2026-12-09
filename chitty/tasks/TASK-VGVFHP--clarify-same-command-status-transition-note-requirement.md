---
title: Clarify same-command status transition note requirement
status: dropped
created: 2026-12-09
provisional: true
---

## Description

A worker recorded a note explaining a ticket planning blocker, then ran chitty edit TASK-42 -s to-plan; the command rejected the transition because the note must be provided in the same command. The work guide says to write a note and set the status but does not make the same-command requirement clear, causing an extra command and duplicate note. Document the requirement in the guide or accept an immediately preceding note.

## Notes

### 2026-12-09T21:08:16Z quick-white-gannet

Suggestion origin: shelfpath

## Summary

Duplicate of TASK-10411 (edit help names the status changes that need --note).

## History

- 2026-12-09T21:08:16Z quick-white-gannet → backlog
- 2026-12-09T21:08:16Z quick-white-gannet: changed notes
- 2026-12-09T21:18:13Z quick-white-gannet: changed summary
- 2026-12-09T21:18:13Z quick-white-gannet backlog → dropped
