---
title: edit --sections-file appends criteria and keeps checkbox markers
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Planning TASK-10412: `chitty edit <ID> --sections-file f` with a `## Acceptance Criteria` section of `- [ ] item` lines appended the items to the existing criteria (3 became 6) and stored them as `[ ] [ ] item`. `chitty check` then only warned about 6 criteria. Expected: --sections-file replaces the Acceptance Criteria section like other sections, and strips `- [ ]`/`- [x]` markers (or refuses them loudly). Cost: one extra edit round with --rm-ac x6 and --ac-file.

## Notes

### 2026-12-09T21:08:22Z quick-white-gannet

Suggestion origin: chitty

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:22Z quick-white-gannet → backlog
- 2026-12-09T21:08:22Z quick-white-gannet: changed notes
- 2026-12-09T21:17:02Z quick-white-gannet: changed summary
- 2026-12-09T21:17:02Z quick-white-gannet backlog → dropped
