---
title: Accept task IDs in chitty check
status: dropped
created: 2026-12-02
---

## Description

Ran 'chitty check TASK-209' expecting it to work like 'chitty show TASK-209' and 'chitty edit TASK-209', and got 'TASK-209: not a task file in any chitty context'. Accepting task IDs as well as file paths in 'chitty check' (or hinting to pass a path) would prevent this slip.

## Notes

### 2026-12-02T15:48:13Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Junk: duplicate of TASK-10219 (`chitty check` should accept a ticket ID).

## History

- 2026-12-02T15:48:12Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:13Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:13Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:13Z kind-ebony-gannet backlog → dropped
