---
title: '`chitty init` moves tickets from old folders into `chitty/tasks/`'
status: todo
labels:
  - needs-minor
created: 2026-12-21
moved_from: TASK-H66BJF
---

## Description

Repositories set up before contexts were removed (`TASK-262`) keep tickets in old folders such as `chitty/human/` and `chitty/backlog/`. `chitty next` and `chitty run` never select them, and Chitty carries code only to read them. On 2026-12-21 at least eight other repositories still had some.

Make `init_repo` in `src/chitty/store.py` move them. The automatic setup upgrade and `chitty run` already call it, so most repositories move without a human step.

It takes the ticket files in every folder on disk directly under `chitty/` except `tasks`, and in that folder's `archive/`:

- Active tickets move to `chitty/tasks/` and archived ones to `chitty/tasks/archive/`. File names and IDs stay the same, so references still resolve.
- Each moved ticket's prefix joins the top-level `old_prefixes`, unless it is the current prefix or already there. Chitty already supports old-prefix tickets, including their branches.
- An open, active ticket from `chitty/human/` with no owner gets `owner: human`, so that `chitty run` does not start it. Open means not `done` or `dropped`.
- Folders left empty are removed.

Rules for safety:

- The changes go in init's existing setup commit, and init lists the changed paths as now.
- If two files would end up at the same path, init refuses and names both.
- If init fails before its commit completes, files, folders and the Git index stay as they were.
- Where Chitty checks for uncommitted setup files (`_dirty_setup_files`), changed or untracked files in the old folders count too, with the same results. So nobody's unfinished edits are committed. Without `autocommit` there is no such check and no commit, as now.

Update `docs/plan/config.md`, `ids.md`, `layout.md` and `docs/reference.md`, which say these tickets stay in their folders.

Out of scope: removing the code that reads other folders (a later ticket), and folders that exist only on a branch.

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/test_init_moves_old_folders.py` runs init on current-format tickets with varied folders, prefixes, statuses, owners, and active or archived places. If two files would share a path, init refuses and changes nothing. Otherwise every ticket is in the matching `chitty/tasks/` folder, none is lost or added, content differs only by the owner rule, `old_prefixes` gains exactly the moved prefixes, and a second init changes nothing.
- [ ] `tests/test_init_moves_old_folders.py::test_upgrade_moves_and_commits`: with `autocommit = true`, an older `chitty_version`, `HUMAN-1` (`todo`, no owner), archived `HUMAN-2`, and `TASK-1` depending on `HUMAN-1`, `chitty note TASK-1 x` moves and commits both `HUMAN-` files and leaves a clean working tree. `chitty show HUMAN-1` and `chitty check` succeed, and `chitty next` does not select `HUMAN-1`.
- [ ] `tests/test_init_moves_old_folders.py::test_failed_commit_restores_everything`: when the Git commit fails after the moves, files, folders, commits and the index, including an unrelated staged change, are as before.
- [ ] `tests/test_init_moves_old_folders.py::test_uncommitted_ticket_is_not_moved`: with `autocommit = true`, an older `chitty_version` and an uncommitted edit in `chitty/human/`, `chitty init` refuses naming the path, `Repo.refresh_setup` (used by `chitty run`) refuses too, and a write to another ticket succeeds with a warning. The edited ticket is neither moved nor committed.

## History

- 2026-12-21T19:41:12Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-H66BJF
- 2026-12-21T20:42:06Z plan-loop to-plan → planning
- 2026-12-21T20:44:22Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-21T20:44:26Z plan-loop planning → cold-read
- 2026-12-21T20:45:10Z plan-loop: cold read
- 2026-12-21T20:45:11Z plan-loop cold-read → planning
- 2026-12-21T20:45:29Z plan-loop: changed description, acceptance criteria
- 2026-12-21T20:45:30Z plan-loop planning → cold-read
- 2026-12-21T20:46:10Z plan-loop: cold read
- 2026-12-21T20:46:11Z plan-loop cold-read → planning
- 2026-12-21T20:46:31Z plan-loop: changed description, acceptance criteria
- 2026-12-21T20:46:33Z plan-loop planning → cold-read
- 2026-12-21T20:48:16Z plan-loop: cold read
- 2026-12-21T20:48:17Z plan-loop cold-read → planning
- 2026-12-21T20:48:27Z plan-loop planning → to-approve
- 2026-12-21T21:49:33Z human to-approve → todo
