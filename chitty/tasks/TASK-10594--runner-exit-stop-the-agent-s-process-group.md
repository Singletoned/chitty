---
title: "Runner exit: stop the agent's process group"
status: planning
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-VDFD72
---

## Description

Need: ensure a `chitty run` exit/termination also stops its spawned agent process group (or prevents a new runner from reusing the worktree while the old agent is still alive).

Why: when a runner process exits while its child agent survives, the next `chitty run` sees the lock PID is dead, claims the same ticket and worktree, and both runs edit and test the same directory concurrently.

Evidence (2026-12-17, `TASK-10506`, `.worktrees/task-10506`):
- `honest-ochre-yellowhammer` (PID 29712) started `uv run --no-sync agy -p ...` (PID 10216, child `antigravity-cli` PID 10217) at 23:05:33.
- PID 29712 exited before 23:06:46, leaving PID 10216 orphaned (`PPID=1`) and still executing in `.worktrees/task-10506`.
- `golden-coral-gannet` (PID 14815) claimed `TASK-10506` at 23:06:46 and ran `make check test` in `.worktrees/task-10506`.
- Its `uv run coverage erase` ran mid-suite during the orphaned agent's `make test`, crashing pytest-xdist workers with `coverage.exceptions.DataError: ... no such table: context`, and the orphaned agent had already modified `src/chitty/guide.md`, `src/chitty/cli.py`, and `src/chitty/mcp.py` in the live worktree.

## Notes

### 2026-12-21T20:41:51Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:34Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:34Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-VDFD72
- 2026-12-21T21:23:08Z plan-loop to-plan → planning
