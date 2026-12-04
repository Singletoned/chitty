---
title: Commands in a nested Git repo use the outer Chitty project
status: planning
created: 2026-12-04
---

## Description

While planning, I made a scratch Git repo in a plan worktree's ignored `tmp/repro` and ran `chitty init` there. It failed with `project 'repro' is registered to .../.worktrees/plan-loop-task-494/tmp/repro; choose explicit project = name`. That path is a scratch repo another session had already deleted, but the registry still held it. My script hid the error, and the next `chitty add` and `chitty edit` commands, run inside the nested repo, used the outer chitty worktree's project instead. They made three autocommits on the plan branch: they added a ticket and retitled archived `TASK-1`. I had to reset the branch.

Two possible fixes:

1. `find_root` should stop at the nearest Git top level, so commands in a nested repo never reach a parent project.
2. `init` should ignore or prune registry entries whose path no longer exists.

Workaround: set `CHITTY_ROOT` and `XDG_DATA_HOME`.

## Notes

### 2026-12-04T20:05:30Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:29Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:13Z sunny-fawn-kestrel backlog → planning
