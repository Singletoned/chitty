---
title: '`edit --sections-file` appends criteria instead of replacing'
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Planning TASK-10414: `chitty edit ID --sections-file f` replaced Description but appended the file's `## Acceptance Criteria` items to the existing ones, giving 6 criteria and duplicates; it also kept `- [ ] 1.` text literally as `[ ] 1.` inside a new checkbox (only a warning). Cost: two extra edits and `--rm-ac` cleanup. Expected: a section in `--sections-file` replaces that section, like Description does; or refuse with an error saying to use `--ac`/`--rm-ac`. Also `## Criteria` was refused, which is fine.

## Notes

### 2026-12-09T21:08:23Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:23Z quick-white-gannet → backlog
- 2026-12-09T21:08:23Z quick-white-gannet: changed notes
- 2026-12-09T21:18:00Z quick-white-gannet: changed summary
- 2026-12-09T21:18:00Z quick-white-gannet backlog → dropped
