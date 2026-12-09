---
title: edit --sections-file appends criteria, not replaces
status: dropped
created: 2026-12-09
provisional: true
---

## Description

`chitty edit <ID> --sections-file -` with an `## Acceptance Criteria` section appends the criteria to the existing list, while `## Description` in the same file replaces the description. Planning TASK-10415 on 2026-12-07, a second sections-file edit to reword criteria left 6 criteria (old 3 plus new 3); `chitty land` warned only after landing, and it took another edit (`--rm-ac 1 --rm-ac 2 --rm-ac 3`) and a second land to fix. `chitty edit --help` says only "Read sections from a file". Either replace the whole list (matching how other sections behave) or say "appends" in the help text.

## Notes

### 2026-12-09T21:08:20Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:19Z quick-white-gannet → backlog
- 2026-12-09T21:08:20Z quick-white-gannet: changed notes
- 2026-12-09T21:17:53Z quick-white-gannet: changed summary
- 2026-12-09T21:17:53Z quick-white-gannet backlog → dropped
