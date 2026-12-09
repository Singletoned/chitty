---
title: Make edit --sections-file replace criteria, not append
status: dropped
created: 2026-12-09
provisional: true
---

## Description

While planning TASK-10398, `chitty edit --sections-file -` replaced the Description but appended the given Acceptance Criteria to the existing three, leaving six. I only noticed because `chitty check` warned about six criteria, and had to remove them with `--rm-ac`. A sections file reads like the full new text of each section it names, so it should replace Acceptance Criteria the same way it replaces Description, or else say clearly that it appended them.

## Notes

### 2026-12-09T21:08:19Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:19Z quick-white-gannet → backlog
- 2026-12-09T21:08:19Z quick-white-gannet: changed notes
- 2026-12-09T21:17:35Z quick-white-gannet: changed summary
- 2026-12-09T21:17:35Z quick-white-gannet backlog → dropped
