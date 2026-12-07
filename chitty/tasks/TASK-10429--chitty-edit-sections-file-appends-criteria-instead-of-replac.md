---
title: '`chitty edit --sections-file` appends criteria instead of replacing them'
status: planning
created: 2026-12-07
moved_from: TASK-Y7ZVN2
---

## Description

`chitty edit TASK-X --sections-file f.md` with an `## Acceptance Criteria` section replaced the Description but appended the criteria to the existing list, doubling them (seen on TASK-D34KNJ and TASK-XY3D22, 2026-12-06). Also, `1. [ ] text` in a sections file is kept as literal text with only a warning, so a second edit produced `[ ] [ ]`. Either a sections file's criteria replace the list, as Description does, or the help says they append; and `[ ] ` at the start of a new criterion should be dropped, since it is the plain way people write criteria.

## Notes

### 2026-12-07T21:40:27Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-07T22:20:22Z kind-ochre-toad

Merged duplicates from triage on 2026-12-07: TASK-10401, TASK-10404, TASK-10420, TASK-10422 (six reports in two days). Two problems: (a) an `## Acceptance Criteria` section in `chitty edit --sections-file` appends to the criteria instead of replacing them, as `## Description` does; (b) a criterion written `- [ ] text` or `1. [ ] text` keeps `[ ]` as text, giving `- [ ] [ ] text` (also on `chitty add --sections-file`). Plan as two tickets.

## History

- 2026-12-07T21:40:27Z kind-ochre-toad → backlog
- 2026-12-07T21:40:27Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-Y7ZVN2
- 2026-12-07T22:20:22Z kind-ochre-toad: changed notes
- 2026-12-07T22:22:35Z kind-ochre-toad backlog → planning
