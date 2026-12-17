---
title: Throwaway `chitty init` registers a project
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-X7PC33
---

## Description

While planning TASK-10511 I ran `chitty init` in scratch Git repos under `tmp/` to see the generated `chitty.toml`. Each run registered a project in `~/.local/share/chitty/shared/projects/` and created an inbox, so `chitty check` in the real repo then warned "prefix TASK is also used by initt-25079, ...". I had to find and delete the JSON and inbox files by hand. Suggest: a way to preview the config init would write (for example `chitty init --dry-run` printing it) or a `chitty forget <project>` command, and/or say in the init output that it registered the project globally.

## Notes

### 2026-12-17T20:20:50Z able-zinc-jay

Suggestion origin: chitty

### 2026-12-17T20:22:30Z able-zinc-jay

Related: TASK-310 stopped tests doing this; this case is an agent running init by hand.

## History

- 2026-12-17T20:20:49Z able-zinc-jay → backlog
- 2026-12-17T20:20:50Z able-zinc-jay: changed notes
- 2026-12-17T20:22:26Z able-zinc-jay: changed labels
- 2026-12-17T20:22:30Z able-zinc-jay: changed title, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-X7PC33
- 2026-12-17T20:30:17Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:50:39Z plan-loop: changed owner
- 2026-12-17T21:50:39Z plan-loop to-plan → planning
