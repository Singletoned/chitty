---
title: '`--sections-file`: `- [ ]` criteria get a second checkbox'
status: dropped
created: 2026-12-07
moved_from: TASK-TEY6HT
---

## Description

`chitty add --sections-file -` with an `## Acceptance Criteria` section written as `- [ ] text` stored each criterion as `- [ ] [ ] text` and only warned "checkbox is kept as text; tick a criterion with --check". `- [ ]` is the obvious way to write a criterion in Markdown (it is how Chitty itself stores them), so the parser should accept it and store a single checkbox (unticked; `- [x]` could be refused or ticked).

Also, `chitty edit --sections-file` with an `## Acceptance Criteria` section appended the criteria instead of replacing the section, unlike `## Description`. If appending is intended, the help should say so; replacing seems more natural for a "sections" file.

Cost: a doubled-checkbox ticket, then two more edits (append, then `--rm-ac` x3) to repair it. Seen on 2026-12-07 while planning TASK-CVQV5V.

## Notes

### 2026-12-07T21:40:25Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Duplicate of TASK-10429.

## History

- 2026-12-07T21:40:24Z kind-ochre-toad → backlog
- 2026-12-07T21:40:25Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-TEY6HT
- 2026-12-07T22:17:44Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:44Z kind-ochre-toad backlog → dropped
