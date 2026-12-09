---
title: edit --sections-file appends criteria and doubles checkboxes
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Passing an `## Acceptance Criteria` section through `chitty edit <ID> --sections-file -` appended the criteria to the existing ones instead of replacing them, and criteria written as `1. [ ] text` were stored as `1. [ ] [ ] text`, with a "checkbox is kept as text" warning. Expected: either the section replaces the existing criteria (as Description does), or the command refuses clearly. It cost three extra edits (`--rm-ac`, `--set-ac`) while planning TASK-10433.

## Notes

### 2026-12-09T21:08:22Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:22Z quick-white-gannet → backlog
- 2026-12-09T21:08:22Z quick-white-gannet: changed notes
- 2026-12-09T21:17:56Z quick-white-gannet: changed summary
- 2026-12-09T21:17:56Z quick-white-gannet backlog → dropped
