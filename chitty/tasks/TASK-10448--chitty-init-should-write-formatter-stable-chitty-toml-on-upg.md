---
title: chitty init should write formatter-stable chitty.toml on upgrade
status: planning
labels:
  - owner:plan-loop
created: 2026-12-09
moved_from: TASK-A55A5C
---

## Description

`chitty init` (repository setup upgrade) rewrites `chitty.toml` in a layout that standard TOML formatters change. In circuitry, `taidy` formats TOML with `tombi`, which changes:

- aligned inline comments (`work_model = "..."   # default ...`) to two spaces before `#`
- `archive = "move"            # or "delete"...` likewise
- a double blank line under `[contexts.human]` to a single one

Effect: the project's `check` (`make check`, which runs the formatter) rewrites `chitty.toml` in every ticket worktree. Chitty then refuses the `doing -> review` transition because the worktree is dirty, and workers may not edit `chitty.toml`. On 2026-12-09 this blocked four finished tickets (CIRCUIT-149, 150, 152, 153). The project had fixed it once before (commit `0da4ac9` "Format chitty.toml so mate check leaves worktrees clean"), but the next `chitty init` upgrades (`2164531`, `ddbd391`) put the unformatted layout back. A hotfix that formats `chitty.toml` cannot land either: `chitty land` says only `chitty init` on the main checkout may change it.

Suggested fix: when `chitty init` upgrades `chitty.toml`, write it formatter-stable (single blank lines, two spaces before inline comments, no column alignment), or keep the existing file's layout and change only the values it needs to. Also worth considering: give the project a supported way to land a formatting-only change to `chitty.toml`.

## Notes

### 2026-12-09T21:08:23Z quick-white-gannet

Suggestion origin: circuitry

## History

- 2026-12-09T21:08:23Z quick-white-gannet → backlog
- 2026-12-09T21:08:23Z quick-white-gannet: changed notes
- 2026-12-09T21:18:32Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-A55A5C
- 2026-12-09T21:20:57Z plan-loop: changed owner
- 2026-12-09T21:20:57Z plan-loop to-plan → planning
