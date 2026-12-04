---
title: Warn instead of refusing when another branch changed a ticket edited on a `plan/` or `hotfix/` branch
status: done
priority: high
created: 2026-11-22
---

## Description

Rule (the person, 2026-11-26, now in `docs/plan/principles.md`): work off `main` assumes it runs in isolation, so it writes its own branch's copy and resolves conflicts at merge time. Chitty warns there instead of refusing (`docs/plan/direction.md`).

Today, on a branch that `Repo.planning_branch()` returns (`plan/...`, `hotfix/...`; not `main` and not `task-<n>`), `edit`, `note` and `archive <ID>` in the CLI and MCP refuse with `planning edit for <ID> conflicts with <ref>` when another ref changed the ticket since it split from `HEAD`. The refusal comes from `Repo._reject_planning_conflicts` in `src/chitty/store.py`, called by `_branch_task`. This ticket makes those writes go ahead, with a warning.

Change, in `src/chitty/store.py`:

- A pure function `branch_change_warning(task_id: TaskId, ref: str, status: str | None) -> str` returns `<ID> also changed on <ref> (status there: <status>); merge or rebase it now and resolve any conflict`, with `deleted` in place of the status when `status` is `None`.
- Rename `_reject_planning_conflicts` to `_planning_conflict_warnings(task_id, branch) -> list[str]`. It checks the same refs in the same order, but instead of raising, it returns one warning per ref that changed the ticket. The status is read from the first of that ref's changed paths for the ticket that still exists at the ref (`git.file_at`, parsed as `Repo._parse_source_copy` does). If none exists, the status is `None`. The `planning branch <branch> has no committed tip` refusal stays.
- `_branch_task` returns the draft and the warnings, and `edit_planning` and `archive_current` put them in `Change.warnings`, which the CLI `edit` already prints. `_commit` replaces `Change.warnings` with check warnings when a status moves to `todo` or `cold-read`; make it keep both (branch warnings first). `chitty note` and `chitty archive <ID>` print `change.warnings` the same way. MCP results do not change yet, so MCP writes go ahead with no warning until TASK-10034.

Unchanged: `main` (an edit there is still refused when the ticket's `task-<n>` branch has a newer copy), ticket branches (TASK-10040), `Repo.edit`, `Repo.find` and the runner.

Tests, in `tests/test_planning_worktrees.py`:

- Rewrite `assert_conflict(ref)` as `assert_warning(ref, status)`. From the plan worktree, `chitty edit TASK-1 --note Draft` exits 0, its output contains `branch_change_warning(TaskId("TASK", 1), ref, status)`, and the note is committed on the plan branch. Use it in the four conflict tests: `test_main_conflict` (status `todo`), `test_sibling_rename_conflict` (`todo`), `test_ticket_deletion_conflict` (`None`), and `test_remote_only_conflict_and_negative_control` (`todo`). The negative control patches `_planning_conflict_warnings` to return `[]` and expects no `also changed on` in the output.
- Add the same check for `chitty note TASK-1 Draft`, for `chitty archive TASK-1` (after moving the ticket to `done` with `--human`, or as the existing archive test does), and for `chitty edit TASK-1 -s cold-read` from `planning` (so `_commit`'s check warnings are added too), in `test_main_conflict`'s setup.
  No property test: a small fixed set of Git states, each listed above, and the text is checked exactly.

Each rewritten and added test fails before the change, because the write is refused.

Out of scope: `main`, ticket branches (TASK-10040), MCP warnings (TASK-10034), and showing other branches' versions on `main` (TASK-603).

## Acceptance Criteria

- [x] The rewritten conflict tests and the added `note`, `archive` and `-s cold-read` checks in `tests/test_planning_worktrees.py` pass, and each fails before the change because the write is refused (record it in a note)
- [x] The negative control passes; `make check` passes

## Plan

Replace planning conflict refusals with ordered warnings from changed ref copies, propagate them through commits and CLI output, and verify each requested Git scenario before and after the fix.

## Notes

Replanned with the person, 2026-11-26. The old plan (`show` on `main` reading only `main`'s copy) contradicted the rule that `main` gets the fullest view. Ticket branches moved to TASK-10040; `main` is unchanged.

Before the fix, the four rewritten conflict tests and the note, archive, and cold-read subtests all failed with planning edit conflict refusals (pytest tests/test_planning_worktrees.py).

Reviewed: Planning branch warnings and the complete diff checked.
1: pass - make check passed the rewritten and added tests. On the pre-implementation commit, copied the new tests into a temporary worktree and supplied only the new warning formatter to allow imports; PYTHONPATH=<worktree>/src:<worktree> python -m pytest -q tests/test_planning_worktrees.py -k 'main_conflict or sibling_rename_conflict or ticket_deletion_conflict or remote_only_conflict' --tb=short produced all seven expected failures, each with 'planning edit for TASK-1 conflicts with' the relevant ref, including note, archive and cold-read subtests.
2: pass - make check passed: 1296 tests and 687 subtests, including the negative control; ruff and pyright passed.

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-602`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-602 or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Repair: TASK-10068 is done on main and fixes the reported landing renumbering failure. The preserved implementation branch passed make check (1332 tests, 690 subtests); returning it to review for the runner to retry landing.

Reviewed: Complete diff and planning warnings checked.
1: pass - make check passed; copied the new tests into a temporary worktree at 770d81502^ with only the warning formatter supplied. Running pytest -q tests/test_planning_worktrees.py -k 'main_conflict or sibling_rename_conflict or ticket_deletion_conflict or remote_only_conflict' --tb=short produced seven expected failures, each reporting planning edit conflicts, including note, archive and cold-read.
2: pass - make check passed: 1340 tests and 705 subtests, including the negative control; ruff and pyright passed.

## Summary

Planning-branch edits, notes and archives now proceed with ordered warnings describing changed refs and their ticket statuses. Check warnings remain alongside branch warnings; MCP results remain unchanged. The requested conflict scenarios and negative control pass, and make check passed.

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
- 2026-11-25T23:29:17Z calm-ochre-quail: changed description
- 2026-11-25T23:29:17Z calm-ochre-quail cold-read → planning
- 2026-11-25T23:29:37Z calm-ochre-quail: changed description, acceptance criteria
- 2026-11-25T23:29:47Z calm-ochre-quail: changed description
- 2026-11-25T23:30:19Z calm-ochre-quail: changed description
- 2026-11-25T23:30:27Z calm-ochre-quail planning → cold-read
- 2026-11-25T23:31:50Z calm-ochre-quail: changed description, acceptance criteria
- 2026-11-25T23:31:50Z calm-ochre-quail cold-read → todo
- 2026-11-26T01:03:52Z witty-pearl-gannet todo → doing
- 2026-11-26T01:08:02Z witty-pearl-gannet: wrote the plan
- 2026-11-26T01:08:30Z witty-pearl-gannet: changed notes
- 2026-11-26T01:15:30Z witty-pearl-gannet: changed notes
- 2026-11-26T01:15:36Z witty-pearl-gannet: changed owner, notes
- 2026-11-26T01:15:36Z witty-pearl-gannet doing → planning
- 2026-11-26T18:00:56Z brisk-bronze-adder: changed notes
- 2026-11-26T18:00:56Z brisk-bronze-adder planning → to-plan
- 2026-11-26T18:01:06Z brisk-bronze-adder to-plan → planning
- 2026-11-26T18:01:09Z brisk-bronze-adder: replaced notes; changed title, owner, dependencies, description, acceptance criteria; wrote the plan
- 2026-11-26T18:01:09Z brisk-bronze-adder planning → cold-read
- 2026-11-26T18:03:35Z brisk-bronze-adder cold-read → planning
- 2026-11-26T18:03:39Z brisk-bronze-adder: changed description, acceptance criteria
- 2026-11-26T18:03:39Z brisk-bronze-adder planning → todo
- 2026-11-26T22:00:29Z youthful-quartz-falcon todo → doing
- 2026-11-26T22:03:47Z youthful-quartz-falcon: wrote the plan
- 2026-11-26T22:04:46Z youthful-quartz-falcon: changed notes
- 2026-11-26T22:09:50Z youthful-quartz-falcon: changed summary
- 2026-11-26T22:13:02Z youthful-quartz-falcon doing → review
- 2026-11-26T22:19:55Z intrepid-pearl-heron: changed notes; ticked acceptance criteria
- 2026-11-26T22:19:55Z intrepid-pearl-heron review → done
- 2026-11-26T22:23:29Z intrepid-pearl-heron: changed notes
- 2026-11-26T22:23:29Z intrepid-pearl-heron done → error
- 2026-11-27T08:55:18Z mellow-amber-wren: changed notes
- 2026-11-27T10:40:04Z intrepid-teal-urchin: changed notes
- 2026-11-27T10:40:04Z intrepid-teal-urchin error → review
- 2026-11-27T11:06:46Z kind-dusky-falcon: changed notes
- 2026-11-27T11:06:46Z kind-dusky-falcon review → done
