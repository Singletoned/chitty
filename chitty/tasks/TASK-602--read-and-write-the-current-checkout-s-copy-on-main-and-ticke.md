---
title: Read and write the current checkout's copy on `main` and ticket branches too, warning instead of refusing
status: planning
priority: high
depends_on:
  - TASK-10027
  - TASK-472
created: 2026-11-22
---

## Description

Rule (the person, 2026-11-23 and 2026-11-25): on a branch, Chitty's changes to a ticket go to that branch, to be merged in; Chitty warns and does not refuse.

TASK-10027 (being built) does this on every branch except the configured main branch and ticket branches (`task-1` and so on), via `Repo.edit_current`, `Repo.archive_current`, `Repo.find_for_show` and the branch choice in `Repo.planning_branch()` (or its new name) in `src/chitty/store.py`, keeping TASK-521's refusal `planning edit for <id> conflicts with <ref>` (`Repo._reject_planning_conflicts`). This ticket finishes it:

- The branch choice applies on every branch, `main` and ticket branches included; outside Git or on a detached `HEAD`, nothing changes. So CLI and MCP `show`, `edit`, `note` and `archive <ID>` always use the working-tree copy and, while the checkout has a copy, never call source selection (`Repo._choose_source`, `ticket_source`) for that ticket: `changed on both`, `has diverged refs` and `latest committed version is on branch` no longer reach them.
- `_reject_planning_conflicts` returns warnings instead of raising: one per other ref (local or remote-tracking), in ref order, that changed or deleted the ticket since it split from `HEAD` and is not contained in `HEAD`: `<ID> also changed on <ref> (status there: <status>)`, `deleted` when that ref has no copy.
- The CLI prints each as `warning: <text>` on stderr. Warnings do not say to rebase; the guides do (TASK-605).
- With no copy in the checkout, `show` falls back to `Repo.find` (accepting its selection errors, as today) and warns `<ID> is not in this checkout; showing the copy from <ref>`; writes still refuse.
- `Repo.edit`, `Repo.archive`, `Repo.find` and `chitty list` are unchanged, so the runner, `--human` edits and listing keep today's selection.

Needs TASK-472: a ticket changed on both sides must not stop `chitty list`.

Out of scope: warnings in MCP results (a follow-up); marking such tickets in `chitty list` (TASK-603); removing `_require_current_version`, `skip_current_version` and `allow_stale` once unused; landing a branch (TASK-340).

## Acceptance Criteria

- [ ] Real-Git CLI tests: (a) on `main`, with `task-1` holding a newer copy in `doing`, `chitty note TASK-1 x` commits on `main` and `chitty show TASK-1` then shows `main`'s copy, each warning `TASK-1 also changed on refs/heads/task-1 (status there: doing)`; (b) on `task-1`, after `main` changed the ticket, `chitty edit TASK-1 --note x` commits on `task-1` and warns naming `refs/heads/main`; (c) on `plan/x`, `test_main_conflict`'s setup succeeds with a warning. Today (a) refuses with `latest committed version is on branch task-1`, (b) fails with `changed on both`, (c) with `planning edit for TASK-1 conflicts with refs/heads/main`.
- [ ] A Hypothesis property test with real Git, `@settings(max_examples=examples(10))` (2 examples under `check`): from one ticket on `main`, make 0 to 3 other branches, each of which changes it, deletes it, leaves it alone, or changes it and is merged into `main`; on `main`, `chitty show TASK-1` warns once for exactly each unmerged branch that changed or deleted it (`status there: deleted` for a deletion), and for no other.
- [ ] Regression tests: the runner tests and the other tests in `tests/test_planning_worktrees.py` pass; its four conflict tests are rewritten to expect warnings, and its negative control patches `_reject_planning_conflicts` to return `[]` and expects none; `make check` passes.

## Plan

Use current checkout copies on all named branches, compute per-ref warnings in the repository, expose them only in CLI commands, and cover real Git cases and the branch-state property before running checks.

## Notes

Regression test failed before the fix: main note refused with latest committed version on branch task-1.

Implementation exposed a conflict with criterion 3: many runner tests read ticket status using `chitty show` from main while the runner has changed only the ticket branch. For example, `tests/test_run_continue.py::TestRunContinue::test_stalled_note_contains_only_last_session_output` expects `error` from `show` on main, but the specified checkout-local behavior returns `todo`; `tests/test_run_claims_on_branch.py::TestRunClaimsOnBranch::test_new_branch_claims_before_agent` likewise expects `doing` from main. A prototype produced 88 failures in `make check`, including many such runner assertions and other tests that explicitly expect the old selection. The new main-note regression failed before the prototype with `latest committed version is on branch task-1`. The prototype was discarded because it did not pass checks.

Decision needed: revise criterion 3 to allow updating runner tests to inspect the runner branch explicitly (preferred: preserves the requested checkout-local behavior), or retain authoritative `show` on main (contradicts criterion 1). This is also larger than one focused ticket: split out migrating runner and other existing selection-dependent tests, then implement and verify the new behavior with those changes together.

Criterion 3 requires runner tests to pass although their existing show assertions contradict checkout-local reads; see the preceding note for evidence and the proposed split.

Released 2026-11-26 for replanning with the person.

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
