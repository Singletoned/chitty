---
title: 'Land: no call log warning after removing worktree'
status: planning
created: 2026-12-09
moved_from: TASK-MWZPBR
---

## Description

`chitty land` in a plan worktree prints `warning: cannot write call log: [Errno 2] No such file or directory` after landing, probably because landing has just removed the worktree the call log path points into. Seen four times (chitty observations 2026-12-08, echonomicon 2026-12-09, and in the report behind TASK-10453). The warning is noise after a successful land and makes agents investigate. Write the call log somewhere that still exists, or resolve its path before the worktree is removed.

## History

- 2026-12-09T21:18:43Z quick-white-gannet → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-MWZPBR
- 2026-12-09T21:25:00Z quick-white-gannet to-plan → planning
