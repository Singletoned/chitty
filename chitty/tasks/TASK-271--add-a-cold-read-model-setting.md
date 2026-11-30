---
title: Add a `cold_read_model` setting
status: dropped
labels:
  - epic:TASK-259
depends_on:
  - TASK-272
created: 2026-11-11
---

## Description

- Like `work_model` and `review_model` (`src/chitty/config.py`, `_model_arguments` in `src/chitty/run.py`): the model passed to cold-read sessions when the command names none.
- Cold reads should run on a weak model (Haiku, Luna). This repository sets it once the setting lands, in the main checkout.

## Acceptance Criteria

- [ ] With `cold_read_model = "x"` and a command without `--model`, a cold-read session gets `--model x`; work and review sessions do not.

## Summary

Cold reads now run through chitty cold-read with a configured command (TASK-10079, TASK-10080), not as chitty run jobs. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T13:21:07Z vivid-yellowhammer → backlog
- 2026-11-11T13:39:44Z vivid-yellowhammer: changed dependencies, acceptance criteria
- 2026-11-30T19:13:24Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T19:13:24Z sunny-bronze-yellowhammer backlog → dropped
