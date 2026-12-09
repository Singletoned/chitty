---
title: '`edit --sections-file` appends criteria instead of replacing'
status: dropped
created: 2026-12-09
provisional: true
---

## Description

On TASK-10438, `chitty edit --sections-file -` with an `## Acceptance Criteria` section appended the criteria to the existing ones instead of replacing them, while the Description section was replaced. The first pass used `1. [ ] text`, which became `- [ ] [ ] text` with only a warning ("checkbox is kept as text"). Cost: two extra edits and a `--rm-ac` cleanup. Either replace the criteria list when the section is given (matching Description), or refuse with a clear error naming `--set-ac`/`--rm-ac`; and strip or refuse a leading `[ ]` rather than doubling it.

## Notes

### 2026-12-09T21:08:21Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:21Z quick-white-gannet → backlog
- 2026-12-09T21:08:21Z quick-white-gannet: changed notes
- 2026-12-09T21:18:03Z quick-white-gannet: changed summary
- 2026-12-09T21:18:03Z quick-white-gannet backlog → dropped
