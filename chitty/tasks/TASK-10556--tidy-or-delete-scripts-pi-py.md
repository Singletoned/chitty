---
title: Tidy or delete `scripts/pi_*.py`
status: planning
labels:
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-VBBK9P
---

## Description

Check whether the eight `scripts/pi_*.py` session-analysis scripts (`pi_calls.py`, `pi_capture_prompt.py`, `pi_check.py`, `pi_coldstart.py`, `pi_commands.py`, `pi_reads.py`, `pi_tokens.py`, `pi_usage.py`) are still needed or can be deleted.

Check references across the repository (including `scripts/README.md`, `docs/pi-token-usage.md`, `docs/reference.md`, and tests). Delete any scripts that are no longer used, and if any must stay, consider grouping them under `scripts/pi/` so the top level of `scripts/` stays tidy.

## History

- 2026-12-17T23:26:02Z eager-white-puffin → to-plan
- 2026-12-17T23:26:25Z eager-white-puffin: renumbered from TASK-VBBK9P
- 2026-12-18T09:10:49Z plan-loop: changed owner
- 2026-12-18T09:10:49Z plan-loop to-plan → planning
