---
title: Keep or delete `scripts/retro.py`
status: planning
owner: plan-loop
created: 2026-12-03
moved_from: TASK-H6JTJY
---

## Description

Nothing runs `scripts/retro.py` automatically; a person or agent runs it by hand for a retro. Decide whether retros still use it.

If not, delete `scripts/retro.py`, `tests/test_retro.py` and the `# Retro numbers` section of `scripts/README.md`. If so, drop this ticket; `TASK-10287` decides where the script's logic lives.

Out of scope: the retro process in `docs/plan/pipeline-and-feedback.md`, and `scripts/test_timings.py`.

## Questions

- [ ] Do retros still use `scripts/retro.py`: keep it, or delete it with its tests?

## History

- 2026-12-03T20:30:32Z plan-loop → planning
- 2026-12-03T20:30:37Z plan-loop: changed questions
- 2026-12-03T21:23:40Z plan-loop: renumbered from TASK-H6JTJY
