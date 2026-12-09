---
title: edit --sections-file appends criteria, mangles numbered checkboxes
status: dropped
created: 2026-12-09
provisional: true
---

## Description

Seen in taidy while planning `TASK-40` (2026-12-07). `chitty edit TASK-40 --sections-file -` with a `## Acceptance Criteria` section containing `1. [ ] text` lines:

1. Appended the criteria to the existing ones instead of replacing them, although `## Description` in the same file replaced the description. The ticket ended up with four criteria, two duplicated.
2. Stored each line as `- [ ] [ ] text` and printed "warning: checkbox is kept as text; tick a criterion with --check", twice.

Cost: `chitty check` reported 637 words instead of about 500, so I had to inspect the file and repair it with `--rm-ac 3 --rm-ac 4 --set-ac-file 1 ... --set-ac-file 2 ...`.

Suggested fix: make `--sections-file` replace each section it names, including Acceptance Criteria, and accept `N. [ ] text` / `- [ ] text` / `N. text` as one criterion each, without a doubled checkbox. If appending is intended, say so in `--help` and refuse a criteria section when criteria already exist.

## Notes

### 2026-12-09T21:08:24Z quick-white-gannet

Suggestion origin: taidy

## Summary

Fixed on main by TASK-10429 (criteria replace the list) and TASK-10439 (leading [ ] stripped); ships in the next release after v0.12.0.

## History

- 2026-12-09T21:08:23Z quick-white-gannet → backlog
- 2026-12-09T21:08:24Z quick-white-gannet: changed notes
- 2026-12-09T21:17:50Z quick-white-gannet: changed summary
- 2026-12-09T21:17:50Z quick-white-gannet backlog → dropped
