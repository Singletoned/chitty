---
title: Numbered criteria in --sections-file get doubled checkboxes
status: dropped
created: 2026-12-09
provisional: true
---

## Description

In `chitty edit --sections-file`, criteria written as `1. [ ] text` became `- [ ] [ ] text`, with only the warning "checkbox is kept as text". A second `--sections-file` holding just `## Acceptance Criteria` appended the criteria instead of replacing them (6 criteria), which took three `--rm-ac` to fix. Either strip a leading `[ ]` from criteria, or refuse it with an error. Also make a sections-file criteria section replace the list, as the Description section does, or say in `--help` that it appends. Seen planning TASK-10419, 2026-12-07.

## Notes

### 2026-12-09T21:08:17Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:16Z quick-white-gannet → backlog
- 2026-12-09T21:08:17Z quick-white-gannet: changed notes
- 2026-12-09T21:16:45Z quick-white-gannet: changed summary
- 2026-12-09T21:16:45Z quick-white-gannet backlog → dropped
