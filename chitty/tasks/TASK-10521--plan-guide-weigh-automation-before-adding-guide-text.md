---
title: 'Plan guide: weigh automation before adding guide text'
status: todo
labels:
  - untestable
  - owner:agy
priority: medium
created: 2026-12-16
moved_from: TASK-WG4BKZ
---

## Description

The person asked that any ticket adding guide or prompt text show it considered automating the step instead.

Today `src/chitty/roles/plan.md` already tells planners to prefer automation over agents over humans for every ticket; this ticket leaves that line alone. The guide also says a ticket adding guide or prompt text must say what it cuts to make room, or why the guides should grow. It never asks the planner to check whether a command, check, or code change could do the step instead of guide text. So planners add guide rules that a tool could enforce, and every agent in every repository then reads them each session.

### Change

Extend the existing guide-text rule in `src/chitty/roles/plan.md` (the paragraph about the `untestable` label): a ticket adding guide or prompt text must also say why a command, check, or code change cannot do the step instead. If a tool could do it, the planner plans the tool instead of the guide text.

Keep the addition to about one sentence, folded into the existing rule rather than a new bullet. It grows the plan guide slightly; that is justified because it should stop larger guide additions in other tickets. Leave the exact wording to the worker.

### Out of scope

- The general "prefer automation" line, and tickets that add no guide or prompt text.
- The cold-read, review and work guides. Cold readers already flag gaps in a ticket.
- Moving existing guide rules into code (tracked in separate tickets).
- Any code or `chitty check` warning.

## History

- 2026-12-16T20:54:28Z golden-white-urchin → backlog
- 2026-12-16T20:54:30Z golden-white-urchin: changed notes
- 2026-12-16T20:59:28Z golden-white-urchin: changed title, labels, priority
- 2026-12-16T20:59:28Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-WG4BKZ
- 2026-12-17T12:58:10Z plan-loop: changed owner
- 2026-12-17T12:58:10Z plan-loop to-plan → planning
- 2026-12-17T12:59:38Z plan-loop: replaced notes; changed description
- 2026-12-17T12:59:41Z plan-loop planning → cold-read
- 2026-12-17T13:00:01Z plan-loop: cold read
- 2026-12-17T13:00:02Z plan-loop cold-read → planning
- 2026-12-17T13:00:09Z plan-loop: changed description
- 2026-12-17T13:00:11Z plan-loop planning → cold-read
- 2026-12-17T13:00:27Z plan-loop: cold read
- 2026-12-17T13:00:30Z plan-loop cold-read → planning
- 2026-12-17T13:00:35Z plan-loop planning → to-approve
- 2026-12-17T13:01:32Z plan-loop: changed owner
- 2026-12-17T17:34:27Z human: changed owner
- 2026-12-17T17:34:27Z human to-approve → todo
