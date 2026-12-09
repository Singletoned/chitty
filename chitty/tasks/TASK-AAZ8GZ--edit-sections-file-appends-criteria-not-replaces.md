---
title: edit --sections-file appends criteria, not replaces
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Seen while planning TASK-10403: `chitty edit <ID> --sections-file -` with a `## Acceptance Criteria` section replaced `## Description` but appended the criteria to the existing list, leaving every criterion twice. The cold reader flagged it as a blocker. `--help` says only "Read sections from a file", so a planner expects whole-section replacement, the same as for Description. Fix: replace the criteria list when the section is given (or document and warn). Cost: one extra cold-read round, plus `--rm-ac` cleanup.

## Notes

### 2026-12-09T21:08:20Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:20Z quick-white-gannet → backlog
- 2026-12-09T21:08:20Z quick-white-gannet: changed notes
- 2026-12-09T21:16:09Z quick-white-gannet: changed summary
- 2026-12-09T21:16:09Z quick-white-gannet backlog → dropped
