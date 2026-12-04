---
title: "No-`main` dependency test: use a real no-`main` repository"
status: todo
created: 2026-12-03
moved_from: TASK-WAZBBX
---

## Description

`tests/test_next.py::test_no_main_keeps_dependency_behavior_and_human_context_works` should test a Git repository with no `main` branch, but the test environment sets `init.defaultBranch=main`. Its last assertion compares two different IDs, so the dependency on a `human` ticket is never checked.

- Create the repository with `git init --quiet -b trunk`, leaving `main_branch` as `main`.
- After the commit, create the branch `task-99`. `Repo._ref_files` reads only the main branch and branches named after ticket IDs. Without one, this is the same case as no Git repository, which `test_selection_excludes_each_ineligible_ticket` already covers.
- Keep the `next_action` assertion. Replace the last assertion with a check that `ticket_action` accepts both `waiting` and `human_waiting`.

Change only this test. A fixed example, not a property: it checks one branch layout and two dependency contexts.

## Acceptance Criteria

- [ ] `tests/test_next.py::test_no_main_keeps_dependency_behavior_and_human_context_works` passes on unchanged source and fails with each of these temporary changes, made one at a time to `_dependency_is_done` in `src/chitty/store.py`: the condition `main_ref not in repo._ref_files()` becomes `not repo._ref_files()`; its first statement is `if str(dependency_id).startswith("HUMAN-"): return False`

## History

- 2026-12-03T23:15:05Z plan-loop → planning
- 2026-12-03T23:16:29Z plan-loop planning → cold-read
- 2026-12-03T23:18:00Z plan-loop: changed acceptance criteria
- 2026-12-03T23:18:00Z plan-loop cold-read → planning
- 2026-12-03T23:18:14Z plan-loop planning → to-approve
- 2026-12-03T23:18:25Z plan-loop: renumbered from TASK-WAZBBX
- 2026-12-04T11:15:27Z human: changed owner
- 2026-12-04T11:15:27Z human to-approve → todo
