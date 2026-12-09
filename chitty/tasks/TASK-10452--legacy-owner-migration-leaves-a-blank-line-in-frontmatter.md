---
title: Legacy owner migration leaves a blank line in frontmatter
status: planning
created: 2026-12-09
moved_from: TASK-PWCBJB
---

## Description

`chitty fix` migrating a legacy `owner: human` key to an `owner:human` label (`owner_to_label`) leaves an empty line where the `owner:` key was, inside the YAML frontmatter. Seen in echonomicon on 18 files, e.g. TASK-17 and HUMAN-SBKC59. Had to strip the blank lines with a script before committing. Expected: the key's line is removed entirely.

Also: the only hint that `chitty fix` exists was `chitty --help`; `chitty list` and `chitty check` just print `unknown frontmatter key 'owner'`. Since `LegacyOwnerError` already identifies the case, the message should say "legacy owner key: run `chitty fix`".

## Notes

### 2026-12-09T21:08:22Z quick-white-gannet

Suggestion origin: echonomicon

## History

- 2026-12-09T21:08:22Z quick-white-gannet → backlog
- 2026-12-09T21:08:22Z quick-white-gannet: changed notes
- 2026-12-09T21:18:35Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-PWCBJB
- 2026-12-09T21:23:06Z quick-white-gannet to-plan → planning
