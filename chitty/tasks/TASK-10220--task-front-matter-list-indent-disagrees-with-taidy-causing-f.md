---
title: Task front matter list indent disagrees with taidy, causing format churn
status: dropped
created: 2026-12-02
---

## Description

In circuitry, `chitty edit` writes YAML front matter lists indented by 4 spaces (e.g. '    - epic:grow'), but `make check` runs `taidy`, which rewrites them to 2 spaces. Seen on 2026-12-01: after `chitty edit CIRCUIT-V4X43W` landed on main, running `make check` in the `circuit-b65vbr` worktree left CIRCUIT-V4X43W modified with only that indent change, which then needed a separate commit. Both styles now exist in `chitty/tasks/` (116 files with 2 spaces, others with 4). Fix: have chitty emit 2-space list indentation (the common YAML formatter default), or preserve the file's existing indentation, so a formatter never rewrites a file chitty just wrote.

## Notes

### 2026-12-02T15:48:20Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: withdrawn by its author (TASK-10228). The churn came from prettier reading a user `~/.editorconfig`, fixed in circuitry.

## History

- 2026-12-02T15:48:19Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:20Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:38Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:38Z kind-ebony-gannet backlog → dropped
