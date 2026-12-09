---
title: '`--sections-file` criteria: doubled checkbox and append'
status: dropped
created: 2026-12-09
provisional: true
---

## Description

While planning TASK-10432: `chitty edit <ID> --sections-file -` with `## Acceptance Criteria` then `1. [ ] text` (the form `chitty show` prints) stored `1. [ ] [ ] text`, with only the warning "checkbox is kept as text". A second `--sections-file` edit with `1. text` appended a criterion instead of replacing the section, unlike Description, which is replaced. Cost: two extra edits and a `--rm-ac`. Suggest: strip a leading `[ ]`/`[x]` from criteria read from a sections file (round trip with `show`), and make an Acceptance Criteria section replace the list, like other sections.

## Notes

### 2026-12-09T21:08:18Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:18Z quick-white-gannet → backlog
- 2026-12-09T21:08:18Z quick-white-gannet: changed notes
- 2026-12-09T21:17:19Z quick-white-gannet: changed summary
- 2026-12-09T21:17:19Z quick-white-gannet backlog → dropped
