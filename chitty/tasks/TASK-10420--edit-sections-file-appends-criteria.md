---
title: '`edit --sections-file` appends criteria'
status: dropped
created: 2026-12-07
moved_from: TASK-SJ5YA7
---

## Description

Running `chitty edit TASK-10386 --sections-file -` with a full Description, Acceptance Criteria and Plan (criteria written as `1. [ ] ...`) replaced the description but appended the criteria to the existing three, giving six with doubled `[ ] [ ]` boxes. It only warned 'checkbox is kept as text'. Cost: two more edits (`--rm-ac`, `--set-ac-file`) to repair it. Expected: an Acceptance Criteria section in a sections file replaces the criteria, as the Description section does. Failing that, refuse it with a clear error.

## Notes

### 2026-12-07T21:40:14Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Duplicate of TASK-10429.

## History

- 2026-12-07T21:40:14Z kind-ochre-toad → backlog
- 2026-12-07T21:40:14Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-SJ5YA7
- 2026-12-07T22:17:40Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:40Z kind-ochre-toad backlog → dropped
