---
title: 'Plan guide: weigh automation before adding guide text'
status: done
labels:
  - untestable
  - owner:human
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

## Plan

Extend the `untestable` / guide-text paragraph in `src/chitty/roles/plan.md` by adding one concise sentence requiring planners to plan a command, check, or code change instead when one can do the step, and otherwise state in the ticket why not. Leave the general "prefer automation" line, other guides, and code untouched. Verify with `make check` and `make test`, then move to `review`.

## Notes

### 2026-12-18T14:55:22Z lively-quartz-puffin

Reviewed: the person approved the one-sentence addition to `src/chitty/roles/plan.md`.

## Summary

Extended the guide-text rule in the `untestable` paragraph of `src/chitty/roles/plan.md` by one sentence (+18 words, +1 wrapped line):

> If a command, check, or code change can do the step, plan it instead; otherwise say why not.

Left the general "prefer automation" line, other guides, and code untouched.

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
- 2026-12-18T01:51:18Z able-bronze-quail: changed owner
- 2026-12-18T01:51:18Z able-bronze-quail todo → doing
- 2026-12-18T01:55:26Z able-bronze-quail: ran work with agent_commands.agy
- 2026-12-18T01:57:05Z able-bronze-quail: wrote the plan
- 2026-12-18T02:00:17Z able-bronze-quail: changed owner, summary
- 2026-12-18T02:00:17Z able-bronze-quail doing → review
- 2026-12-18T14:55:22Z lively-quartz-puffin: changed notes
- 2026-12-18T14:55:22Z lively-quartz-puffin review → done
