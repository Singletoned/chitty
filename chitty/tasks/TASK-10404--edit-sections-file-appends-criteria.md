---
title: edit --sections-file appends criteria
status: dropped
created: 2026-12-07
moved_from: TASK-JJBSJW
---

## Description

Planning TASK-10389: `chitty edit <ID> --sections-file -` with a `## Description` and a `## Acceptance Criteria` section replaced the description but appended the criteria to the existing ones, and stored `[ ] ` from `- [ ]`/numbered `[ ]` lines as literal text (only a warning: "checkbox is kept as text"). Result: 5 criteria, 3 starting `[ ] [ ]`; it took two more edits with `--rm-ac` to fix. Expected: a sections file replaces each section it names, criteria included (or refuses loudly), and a leading `[ ]` on a criterion line is stripped, not kept.

## Notes

### 2026-12-07T21:40:17Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Duplicate of TASK-10429.

## History

- 2026-12-07T21:40:17Z kind-ochre-toad → backlog
- 2026-12-07T21:40:17Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-JJBSJW
- 2026-12-07T22:17:37Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:37Z kind-ochre-toad backlog → dropped
