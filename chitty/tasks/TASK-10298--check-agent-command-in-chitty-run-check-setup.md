---
title: "Check agent command: in `chitty run --check-setup`"
status: dropped
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10217
created: 2026-12-03
moved_from: TASK-CFCD6J
---

## Description

`chitty run --check-setup` (`TASK-10217`) runs `setup` and `check`, but a wrong agent command still fails only when a ticket is run. Make it validate the selected command too, as the runner does, before it creates the worktree.

In `src/chitty/run.py`, move the part of `_agent_command` that needs no ticket into a helper that takes the mode and returns the setting name and the split words, and call it from both `_agent_command` and `check_setup` (with `work`): `_agent_setting`, the `shlex` split, the rebase check, then the check for `{mode}` and `{id}`, or `{prompt}`, in that order. `_agent_command` keeps its behaviour. `check_setup` replaces its `_agent_setting` call with the helper, expands the words with `render_command(words, "work", "", "")` and calls `_resolve_argv`. Its success line on stdout also gives the resolved executable.

Only the first word is resolved, so `env pi ...` proves only that `env` exists.

No property: a small fixed set of cases.

Out of scope: checking later words or models; starting the agent.

## Acceptance Criteria

- [ ] New test `tests/test_check_setup.py::test_check_setup_validates_agent_command`, with cases for the default command: missing executable, first word a relative path containing `/`, no placeholders, and an unclosed quote; and, with `--agent`, an unknown name and a named command with a missing executable. Each exits non-zero, names the setting or agent name, runs neither `setup` nor `check`, and leaves `git worktree list` unchanged. A valid default and a valid named command each exit 0 and print the resolved executable.
- [ ] Regression tests: `.venv/bin/pytest tests/test_next.py` passes with its agent-command error tests unchanged.

## Summary

The person decided (2026-12-04) to remove `chitty run --check-setup` (TASK-10324), so this follow-on is not needed.

## History

- 2026-12-03T20:10:55Z plan-loop → planning
- 2026-12-03T20:10:58Z plan-loop planning → cold-read
- 2026-12-03T20:12:26Z plan-loop cold-read → planning
- 2026-12-03T20:12:29Z plan-loop: changed description
- 2026-12-03T20:12:33Z plan-loop planning → to-approve
- 2026-12-03T20:12:52Z plan-loop to-approve → planning
- 2026-12-03T20:12:54Z plan-loop planning → cold-read
- 2026-12-03T20:14:38Z plan-loop cold-read → planning
- 2026-12-03T20:14:42Z plan-loop: changed description
- 2026-12-03T20:14:46Z plan-loop planning → to-approve
- 2026-12-03T20:14:51Z plan-loop: renumbered from TASK-CFCD6J
- 2026-12-04T09:07:41Z human: changed owner
- 2026-12-04T09:07:41Z human to-approve → todo
- 2026-12-04T11:29:38Z plan-loop: changed summary
- 2026-12-04T11:29:38Z plan-loop todo → dropped
