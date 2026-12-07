---
title: Edit `--sections-file` appends criteria
status: dropped
created: 2026-12-07
moved_from: TASK-FXJAFD
---

## Description

While re-planning TASK-10330, `chitty edit TASK-10330 --sections-file f.md` with a file holding `## Description` and `## Acceptance Criteria` replaced the Description but appended the new criteria after the old ones (2 old + 2 new = 4; a second run gave 6). It also kept `[ ]` as literal text when criteria were written as `1. [ ] text`, warning "checkbox is kept as text", giving `[ ] [ ]`. Expected: a section given in the file replaces that section, criteria included, as Description does; or the help says it appends. Cost: two extra edits and `--rm-ac` cleanup.

## Notes

### 2026-12-07T21:40:24Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Duplicate of TASK-10429.

## History

- 2026-12-07T21:40:24Z kind-ochre-toad → backlog
- 2026-12-07T21:40:24Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FXJAFD
- 2026-12-07T22:17:33Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:33Z kind-ochre-toad backlog → dropped
