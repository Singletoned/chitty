---
title: chitty list prints a notice on stdout that breaks scripts
status: planning
labels:
  - bug
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-DMQPW9
---

## Description

In echonomicon, `chitty list` adds a line "suggestions waiting: run chitty inbox --pull in a plan worktree" to its output. I parsed IDs with `chitty list | grep ... | awk`, and the extra line came out as an empty ID, so a following `chitty edit --depends-on` failed with "requires an argument". Suggest printing such notices on stderr, or adding `--ids`/`--json` to `list` for scripting.

## Notes

### 2026-12-16T20:54:59Z golden-white-urchin

Suggestion origin: echonomicon

## History

- 2026-12-16T20:54:58Z golden-white-urchin → backlog
- 2026-12-16T20:54:59Z golden-white-urchin: changed notes
- 2026-12-16T20:59:05Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:05Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-DMQPW9
- 2026-12-17T11:10:41Z plan-loop: changed owner
- 2026-12-17T11:10:41Z plan-loop to-plan → planning
