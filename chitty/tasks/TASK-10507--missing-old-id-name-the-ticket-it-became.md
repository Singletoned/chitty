---
title: 'Missing old ID: name the ticket it became'
status: todo
priority: medium
created: 2026-12-16
moved_from: TASK-C2ZHD6
---

## Description

When a provisional ticket is renumbered (by `chitty land` or `chitty renumber`), its old ID stops working. A command naming the old ID fails with `no task <ID> in <directory>` (raised by `Repo.find` in `src/chitty/store.py`) or, in a plan or ticket worktree, `no local draft for <ID> in <directory>` (raised by `Repo._branch_task`). Neither says the ticket still exists under a new ID, so agents list tickets to find it.

The renumbered ticket records its old ID in `moved_from`. Whenever either error is raised, look among the tickets `Repo.all_tasks()` returns (what `chitty list --all` shows) for those whose `moved_from` equals the missing ID, and name their IDs in the error, for example `no task TASK-E6WE6G: it is now TASK-5`. The command still fails and writes nothing. The lookup runs only on the failure path, in `store.py`, so the CLI and MCP give the same message.

Out of scope: resolving the old ID to the new ticket automatically (an edit could land on a ticket the caller did not mean, so the caller should retry with the ID it is shown); chains of renumbers, since `moved_from` keeps only the latest old ID.

## Acceptance Criteria

- [ ] A Hypothesis property test `test_old_id_error_names_new_id` in `tests/test_renumber_provisional.py` shows that, for 1 to 3 provisional tickets renumbered on `main`, `chitty show`, `chitty note` and `chitty edit` with each old ID fail without changing any file, and the error names that ticket's new ID; it checks both `main` and a plan worktree made after renumbering.
- [ ] A test `test_old_id_error_names_every_match` in `tests/test_renumber_provisional.py` shows that when two tickets have the same `moved_from` (`chitty move` can cause this), `chitty show` with that ID names both tickets. A fixed example suffices: the property above covers the varied inputs.
- [ ] Regression tests: the existing tests that expect `no task` or `no local draft` for an ID no ticket ever had still pass (`make test`).

## History

- 2026-12-16T20:54:55Z golden-white-urchin → backlog
- 2026-12-16T20:54:56Z golden-white-urchin: changed notes
- 2026-12-16T20:59:09Z golden-white-urchin: changed priority
- 2026-12-16T20:59:09Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-C2ZHD6
- 2026-12-17T11:26:44Z plan-loop: changed owner
- 2026-12-17T11:26:44Z plan-loop to-plan → planning
- 2026-12-17T11:27:31Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T11:27:32Z plan-loop planning → cold-read
- 2026-12-17T11:27:58Z plan-loop: cold read
- 2026-12-17T11:27:58Z plan-loop cold-read → planning
- 2026-12-17T11:28:07Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:28:09Z plan-loop planning → cold-read
- 2026-12-17T11:28:45Z plan-loop: cold read
- 2026-12-17T11:28:47Z plan-loop cold-read → planning
- 2026-12-17T11:28:59Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:29:01Z plan-loop planning → cold-read
- 2026-12-17T11:29:28Z plan-loop: cold read
- 2026-12-17T11:29:31Z plan-loop cold-read → planning
- 2026-12-17T11:29:41Z plan-loop: changed acceptance criteria
- 2026-12-17T11:29:43Z plan-loop planning → cold-read
- 2026-12-17T11:30:15Z plan-loop: cold read
- 2026-12-17T11:30:17Z plan-loop cold-read → planning
- 2026-12-17T11:30:20Z plan-loop planning → to-approve
- 2026-12-17T11:30:37Z plan-loop: changed owner
- 2026-12-17T17:25:09Z human to-approve → todo
