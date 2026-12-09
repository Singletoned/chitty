---
title: Criteria in --sections-file are appended, not replaced
status: dropped
created: 2026-12-09
provisional: true
---

## Description

While planning TASK-10402, `chitty edit <ID> --sections-file -` with an `## Acceptance Criteria` section added to the existing criteria instead of replacing them, while `## Description` in the same file replaced. Items written as `- [ ] text` got a second checkbox (`- [ ] [ ] text`), with only a warning. I had to clean up with `--rm-ac`, which took two extra edits. Expected: a section in `--sections-file` replaces that section, and a leading `[ ]` is removed instead of kept as text.

## Notes

### 2026-12-09T21:08:19Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:19Z quick-white-gannet → backlog
- 2026-12-09T21:08:19Z quick-white-gannet: changed notes
- 2026-12-09T21:17:44Z quick-white-gannet: changed summary
- 2026-12-09T21:17:44Z quick-white-gannet backlog → dropped
