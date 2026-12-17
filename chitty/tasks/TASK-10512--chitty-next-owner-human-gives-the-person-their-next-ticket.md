---
title: '`chitty next --owner human` gives the person their next ticket'
status: planning
labels:
  - epic:TASK-10513
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-GZ36RP
---

## Description

A person asking for their next ticket ran `chitty next --owner human` and got `--owner must name an agent, not human or empty`. `next` answers "what do I do now?", and a person needs that answer as much as an agent does.

The refusal comes from "Reserve owned tickets for their agents" (8be465622). It makes sense in `chitty run` (`run.py` ~312): an agent cannot be launched as human. But it was copied into `next_queue` (`store.py` ~3759), where nothing is launched.

Fix: remove the human refusal from `next_queue`, keeping it in `run`. With `--owner human`, `next` picks from the tickets `selection.needs_human()` matches (`error`, `blocked`, `to-approve`, or owned by `human`), in the same order as `chitty list --needs-human`, with `--count` and `--json` working as they do now. Update the `--owner` help: "Choose tickets owned by this agent, or `human` for tickets waiting on the person." Keep refusing an empty owner.

## Notes

### 2026-12-16T20:54:52Z golden-white-urchin

Suggestion origin: chitty

## History

- 2026-12-16T20:54:50Z golden-white-urchin → backlog
- 2026-12-16T20:54:52Z golden-white-urchin: changed notes
- 2026-12-16T20:58:58Z golden-white-urchin: changed priority
- 2026-12-16T20:58:58Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-GZ36RP
- 2026-12-17T10:16:52Z golden-white-urchin: changed labels
- 2026-12-17T11:37:17Z plan-loop: changed owner
- 2026-12-17T11:37:17Z plan-loop to-plan → planning
