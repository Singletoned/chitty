---
title: "Landed plan branches: remove worktree and branch"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-03
moved_from: TASK-JWS5BB
---

## Description

Found in the `TASK-10260` review (2026-12-03). Needs planning.

`land.land` (`src/chitty/land.py`) leaves the worktree and branch behind, unlike `_land_locked`. `_remove_merged_branches` (`src/chitty/run.py`) cleans up ticket branches only. On 2026-12-03 this repository had 117 local `plan/` branches, 114 already contained in `main`, and `AGENTS.md` asks people to clean up by hand.

To settle:

- `scripts/plan_loop.py` resumes a session in its plan worktree, also after `chitty land`, so removal must not break the resume command of a ticket still waiting for the person.
- A new branch has no commits of its own and looks merged. `AGENTS.md` waits 24 hours since the last commit.
- Remove on landing, at the start of `chitty run`, or both. The second also needs the branches left today.

Then delete the merged-branch part of the clean-up note in `AGENTS.md`.

## History

- 2026-12-03T20:26:15Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-JWS5BB
- 2026-12-04T09:20:36Z plan-loop: changed owner
- 2026-12-04T09:20:36Z plan-loop to-plan → planning
