---
title: '`make thorough`: two property test generators fail'
status: planning
labels:
  - bug
  - epic:TASK-10152
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-MZRRKH
---

## Description

`make thorough` on `main` at `27a30c5b4` (2026-12-12) failed two property tests, both look like generator or oracle bugs rather than product bugs:

- `tests/test_formatters.py::test_mdformat_leaves_generated_tickets_unchanged`: generator produced label `'##x'`, which `parse_label` (`src/chitty/model.py`) rightly rejects with `TaskError: invalid label '##x'`. The strategy should not generate labels that start with `##`/`#@`/`@#`/`@@`.
- `tests/test_property_next.py::test_empty_queue_summary_properties`: a `review` ticket with `owner='untestable'` and `owner=None` filter. Expected `1 untestable`, got `1 owned`. The oracle seems to confuse an owner named `untestable` with the `untestable` label category; owners should not be drawn from words that collide with summary labels, or the oracle should key on the label, not the owner text.

Full log was in the plan worktree's `tmp/thorough.log` (temporary).

## Notes

### 2026-12-12T11:17:57Z plucky-zinc-wren

Suggestion origin: chitty

## History

- 2026-12-12T11:17:57Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:57Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:17Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:17Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-MZRRKH
- 2026-12-12T11:22:53Z plan-loop: changed owner
- 2026-12-12T11:22:53Z plan-loop to-plan → planning
