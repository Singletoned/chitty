---
title: Start every `chitty run` agent in print mode, without the Pi extension
status: dropped
labels:
  - owner:plan-loop
created: 2026-11-11
---

## Description

- Decided with the human on 2026-11-10 and 2026-11-11: work, review and cold-read all start the agent the same way, as a plain command with the guide as `{prompt}`. Use plugins only for what must be in one.
- Pi and `claude` run in print mode. `chitty run` does not know where session files are; usage is a separate analysis of the session files.
- The `pi-print` trial in `chitty.toml` (TASK-243) worked, but showed only the final message and warned `cannot read usage file`.
- The children carry the work, smallest first.

## Summary

This is an epic ticket with no work of its own: its description says the children carry the work.
All eight children are `done`: agent output straight to a log file (TASK-276), stop reading a usage file (TASK-277), print-mode Pi as this repository's default (TASK-278), retire the Pi extension (TASK-279), remove the hidden `claude-usage-hook` (TASK-281), continue an unfinished session (TASK-288), accept native Pi identity (TASK-320) and stop `chitty init` managing the extension (TASK-321).
The code matches the goal: `chitty.toml` runs `pi -p --no-extensions` and `claude -p` with `{prompt}`, `cold_read_command` is a plain command, and `src/chitty` no longer reads a usage file or the `chitty.ts` extension.
Nothing is left to plan, so mark it `done` (or `dropped`) by hand.

## History

- 2026-11-11T13:21:31Z vivid-yellowhammer → backlog
- 2026-12-01T16:40:34Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:28:40Z plan-loop: changed owner
- 2026-12-01T22:28:40Z plan-loop to-plan → planning
- 2026-12-01T22:45:11Z human: changed summary
- 2026-12-01T22:45:11Z human planning → dropped
