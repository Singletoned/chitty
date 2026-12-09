---
title: '`edit --sections-file` appends criteria'
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Planning TASK-10444: `chitty edit TASK-10444 --sections-file -` with an `## Acceptance Criteria` section holding numbered items `1. [ ] text` appended the new criteria after the existing ones instead of replacing them, and kept `[ ]` as literal text, giving `- [ ] [ ] text` (only a 'checkbox is kept as text' warning). The duplicate cost a cold-read round. Expected: a sections file replaces the section it names (as for Description), and `1. [ ]`/`- [ ]` prefixes are parsed as criteria markers, or the edit is refused with a clear error.

## Notes

### 2026-12-09T21:08:21Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:21Z quick-white-gannet → backlog
- 2026-12-09T21:08:21Z quick-white-gannet: changed notes
- 2026-12-09T21:16:28Z quick-white-gannet: changed summary
- 2026-12-09T21:16:28Z quick-white-gannet backlog → dropped
