---
title: Fix note removal property test with unclosed code fence
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-12
moved_from: TASK-DDKC5X
---

## Description

During review of TASK-10481, `make thorough` failed in `tests/test_property_sections.py::test_without_note`: Hypothesis generated `writes=[('0', ' ```')]`, and `with_stamped_note` raised `TaskError: Notes text changed section boundaries; use ### for headings and close code fences`. The generated note contains an unclosed Markdown fence; investigate whether the generator should exclude invalid note text or the product should handle it. The run had 1978 passed and 759 subtests passed.

## History

- 2026-12-12T17:37:42Z plucky-white-heron → to-plan
- 2026-12-12T17:38:44Z plucky-white-heron: renumbered from TASK-DDKC5X
- 2026-12-12T20:00:11Z plan-loop: changed owner
- 2026-12-12T20:00:11Z plan-loop to-plan → planning
