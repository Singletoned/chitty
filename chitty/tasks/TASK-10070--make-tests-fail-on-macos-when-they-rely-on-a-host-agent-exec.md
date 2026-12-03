---
title: Make tests fail on macOS when they rely on a host agent executable
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
created: 2026-11-27
---

## Description

`make release` stopped at 0.9.0 (2026-11-26) because `tests/test_next.py::TestNext::test_run_check_failure_names_uncommitted_worktree_changes` ran `chitty run` without a fake `pi`. On macOS it found the real `pi` on PATH and passed; in the Linux check (no `pi`) it failed with `agent_command executable is not on PATH: pi`. Fixed in d151c974e. The bug only showed up at release time.

Prevention: have the test base class (or a `conftest.py` autouse fixture) put a PATH without the configured agent executables (`pi`, `claude`) first, or point `agent_command` at a non-existent name by default, so any test that needs an agent must install a fake one. Tests that use `install_fake_pi` would be unaffected.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:07Z mellow-amber-wren → backlog
- 2026-11-27T08:49:09Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:04Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:01Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:21Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:40:36Z plan-loop: changed owner
- 2026-12-03T10:40:36Z plan-loop to-plan → planning
