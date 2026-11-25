---
title: Read and write the current checkout's copy on `main` and ticket branches too, warning instead of refusing
status: cold-read
priority: high
depends_on:
  - TASK-10027
  - TASK-472
created: 2026-11-22
---

## Description

Rule (the person, 2026-11-23 and 2026-11-25): on a branch, Chitty's changes to a ticket go to that branch, to be merged in; Chitty warns, generously, and does not refuse.

TASK-10027 applies this to every branch except the configured main branch and ticket branches (`str(task_id).lower()`, for example `task-1`), through `Repo.edit_current`, `Repo.archive_current`, `Repo.find_for_show` and the branch choice in `Repo.planning_branch()` (or its new name), all in `src/chitty/store.py`. It keeps TASK-521's refusal `planning edit for <id> conflicts with <ref>` (`Repo._reject_planning_conflicts`). This ticket finishes the rule:

- The branch choice applies on every branch, `main` and ticket branches included. Outside Git or on a detached `HEAD`, nothing changes.
- `_reject_planning_conflicts` stops raising and returns one warning per other ref (local or remote-tracking) that changed or deleted the ticket since it split from this branch, in ref order: `<ID> also changed on <ref> (status there: <status>)`, with `deleted` when that ref has no copy. It checks only the one ticket, so it needs no index (TASK-604 is for `chitty list`).
- The CLI prints each warning on stderr as `warning: <text>` for `show`, `edit`, `note` and `archive <ID>`; the MCP `show`, `edit`, `note` and `archive` results gain a `warnings` list when there are any. Warnings do not tell the agent to rebase; the guides do (TASK-605).
- When the checkout has no copy, `show` falls back to `Repo.find` as today and warns `<ID> is not in this checkout; showing the copy from <ref>`; writes still refuse.
- `Repo.edit`, `Repo.archive` and `Repo.find` stay as they are, so the runner (`src/chitty/run.py`) and `--human` edits keep today's cross-branch behaviour and `_require_current_version`.

Depends on TASK-472: once `main` can be written while a ticket branch has its own changes, a ticket changed on both must not stop `chitty list` for every other ticket.

Out of scope: marking such tickets in `chitty list` (TASK-603); removing `_require_current_version`, `skip_current_version` and `allow_stale` once nothing needs them (a follow-up); landing a branch (TASK-340).

## Acceptance Criteria

- [ ] Real-Git CLI tests: (a) on `main`, with `task-1` holding a newer copy in `doing`, `chitty note TASK-1 x` commits on `main` and `chitty show TASK-1` shows `main`'s copy, each warning `TASK-1 also changed on refs/heads/task-1 (status there: doing)`; (b) on `task-1`, after `main` changed the ticket, `chitty edit TASK-1 --note x` commits on `task-1` and warns naming `refs/heads/main`; (c) on `plan/x`, `test_main_conflict`'s setup now succeeds with a warning. All three fail today (refusals, or `show` on `main` gives the branch copy).
- [ ] A Hypothesis property test with real Git: from one ticket on `main`, make 0 to 3 other branches, each of which changes, deletes or leaves the ticket; on `main`, `chitty show TASK-1` warns once for exactly each branch that changed or deleted it (`status there: deleted` for a deletion), and for no other.
- [ ] The MCP `edit` tool in setup (a) returns the edited ticket with a `warnings` list holding the same text. Fails today.
- [ ] Regression tests: the runner tests and `tests/test_planning_worktrees.py`'s other tests pass, with `test_main_conflict`, `test_sibling_rename_conflict`, `test_ticket_deletion_conflict` and `test_remote_only_conflict_and_negative_control` rewritten to expect warnings; `make check` passes.

## History

- 2026-11-22T22:51:27Z plucky-umber-wren → cold-read
- 2026-11-22T22:53:28Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:56:25Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:57:16Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:57:16Z plucky-umber-wren cold-read → todo
- 2026-11-22T22:59:45Z zesty-ochre-adder todo → doing
- 2026-11-22T23:02:17Z zesty-ochre-adder: changed owner, notes
- 2026-11-22T23:02:17Z zesty-ochre-adder doing → planning
- 2026-11-23T08:22:27Z plucky-umber-wren: changed description, acceptance criteria, notes
- 2026-11-23T08:22:40Z plucky-umber-wren planning → cold-read
- 2026-11-23T08:24:25Z plucky-umber-wren: changed notes
- 2026-11-23T08:24:25Z plucky-umber-wren cold-read → planning
- 2026-11-23T08:29:51Z plucky-umber-wren: changed notes
- 2026-11-23T08:34:09Z plucky-umber-wren: changed notes
- 2026-11-23T08:47:32Z plucky-umber-wren: changed title, dependencies, description
- 2026-11-23T16:07:58Z youthful-quartz-zander: changed notes
- 2026-11-25T20:44:53Z golden-coral-stoat: changed notes
- 2026-11-25T22:59:40Z calm-ochre-quail: changed dependencies, notes
- 2026-11-25T23:07:23Z calm-ochre-quail: changed notes
- 2026-11-25T23:26:08Z calm-ochre-quail: replaced notes; changed title, dependencies, description, acceptance criteria
- 2026-11-25T23:26:30Z calm-ochre-quail planning → cold-read
