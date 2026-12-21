---
title: 'Setup: make projects find `format_command`'
status: planning
priority: medium
created: 2026-12-21
provisional: true
---

## Description

Projects whose formatter rewrites files in place cannot put formatting in `check`: it would dirty the worktree. Chitty already handles this with the optional `format_command` setting (runs the formatter and commits tracked changes before the review check). But nothing points projects to it: `chitty guide setup` never names it; it appears only in `docs/plan/config.md` and `src/chitty/roles/work.md`.

Evidence (echonomicon, 2026-12-21): `check = "make lint test"` with formatting left out, `format_command` unset. Twenty unformatted files drifted onto `main`. Every `mate check` in every ticket worktree then rewrote them; reviewers reverted the changes because Chitty refuses `done` in a dirty worktree, and one agent blamed taidy. The project built its own `make check-format` workaround instead of setting `format_command`.

Need: a project setting up the runner learns about `format_command` when it needs it. Options for the planner:
- `chitty guide setup` names `format_command` next to `check`.
- `chitty check` (or `chitty run --check-setup`) warns when `format_command` is unset, saying what it is for.

Out of scope: a new landing step that refuses unformatted files (`format_command` already keeps branches formatted).

## Notes

### 2026-12-21T20:41:53Z quick-zinc-ibis

Suggestion origin: echonomicon

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:53Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:53Z quick-zinc-ibis backlog → dropped
- 2026-12-21T22:02:16Z quick-zinc-ibis: changed title, priority, description, summary
- 2026-12-21T22:02:16Z quick-zinc-ibis dropped → to-plan
- 2026-12-21T22:42:46Z plan-loop to-plan → planning
