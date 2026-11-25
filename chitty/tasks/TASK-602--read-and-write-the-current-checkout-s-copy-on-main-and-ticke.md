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

TASK-10027 (being built) applies this to every branch except the configured main branch and ticket branches (`str(task_id).lower()`, for example `task-1`), through `Repo.edit_current`, `Repo.archive_current`, `Repo.find_for_show` and the branch choice in `Repo.planning_branch()` (or its new name), all in `src/chitty/store.py`. It keeps TASK-521's refusal `planning edit for <id> conflicts with <ref>` (`Repo._reject_planning_conflicts`). This ticket finishes the rule:

- The branch choice applies on every branch, `main` and ticket branches included. Outside Git or on a detached `HEAD`, nothing changes.
- So `show`, `edit`, `note` and `archive <ID>` (CLI and MCP) always use the working-tree copy and never call source selection (`Repo._choose_source`, `ticket_source`) for that ticket. Today's `changed on both` and `has diverged refs` errors and the `latest committed version is on branch` refusal therefore no longer reach them; the warnings below replace them.
- `_reject_planning_conflicts` stops raising and returns one warning per other ref (local or remote-tracking) that changed or deleted the ticket since it split from this branch and is not contained in `HEAD`, in ref order: `<ID> also changed on <ref> (status there: <status>)`, with `deleted` when that ref has no copy. One ticket needs no index (TASK-604 is for `chitty list`).
- The CLI prints each as `warning: <text>` on stderr; the MCP results for those tools gain a `warnings` list when there are any. Warnings do not tell the agent to rebase; the guides do (TASK-605).
- With no copy in the checkout, `show` falls back to `Repo.find` as today and warns `<ID> is not in this checkout; showing the copy from <ref>`; writes still refuse.
- `Repo.edit`, `Repo.archive`, `Repo.find` and `chitty list` are unchanged, so the runner (`src/chitty/run.py`), `--human` edits and listing keep today's selection.

Depends on TASK-472: writing on `main` can leave a ticket changed on both `main` and its branch, and `chitty list` must then keep listing every other ticket.

Tests to rewrite: the four conflict tests in `tests/test_planning_worktrees.py` expect warnings instead; the negative control in `test_remote_only_conflict_and_negative_control`, which patches `_reject_planning_conflicts` to `None`, patches it to return `[]` and expects no warning.

Out of scope: marking such tickets in `chitty list` (TASK-603); removing `_require_current_version`, `skip_current_version` and `allow_stale` once nothing needs them; landing a branch (TASK-340).

## Acceptance Criteria

- [ ] Real-Git CLI tests: (a) on `main`, with `task-1` holding a newer copy in `doing`, `chitty note TASK-1 x` commits on `main` and `chitty show TASK-1` then shows `main`'s copy, each warning `TASK-1 also changed on refs/heads/task-1 (status there: doing)`; (b) on `task-1`, after `main` changed the ticket, `chitty edit TASK-1 --note x` commits on `task-1` and warns naming `refs/heads/main`; (c) on `plan/x`, `test_main_conflict`'s setup succeeds with a warning. Today (a) refuses with `latest committed version is on branch task-1`, (b) fails with `changed on both`, (c) with `planning edit for TASK-1 conflicts with refs/heads/main`.
- [ ] A Hypothesis property test with real Git, `@settings(max_examples=10)` in every profile: from one ticket on `main`, make 0 to 3 other branches, each of which changes it, deletes it, leaves it alone, or changes it and is merged into `main`; on `main`, `chitty show TASK-1` warns once for exactly each unmerged branch that changed or deleted it (`status there: deleted` for a deletion), and for no other.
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
- 2026-11-25T23:28:56Z calm-ochre-quail: changed description, acceptance criteria
- 2026-11-25T23:28:56Z calm-ochre-quail cold-read → planning
- 2026-11-25T23:29:01Z calm-ochre-quail planning → cold-read
