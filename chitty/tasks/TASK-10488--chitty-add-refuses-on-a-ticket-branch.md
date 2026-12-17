---
title: '`chitty add` refuses on a ticket branch'
status: done
labels:
  - bug
priority: high
created: 2026-12-12
moved_from: TASK-ZZHF3X
---

## Description

`chitty add` run on a ticket branch (a branch named like `task-12`) commits the new ticket to that branch. The ticket reaches `main` only when that branch lands. If a reviewer then blocks the branch's ticket on the new ticket, the follow-up exists only on the branch: on `main`, `chitty show` says "no task" and the blocking note points at nothing until a person untangles it. This happened in another project, where a reviewer filed a follow-up bug with `chitty add`.

Change: `Repo.add` in `src/chitty/store.py` refuses when the current branch is a ticket branch, before writing anything. Use the rule in `land.ticket_branch_id` with every configured prefix, including `old_prefixes`, as `land` does; move that function where `store.py` can import it without an import cycle. The error says to send the work with `chitty suggest <project>` or to file it from a plan worktree made by `chitty worktree plan <name>`. The MCP `add` tool also calls `Repo.add`, so it refuses too without a separate test.

Also change the three places in `src/chitty/roles/review.md` that tell reviewers to file work with `chitty add` so they say `chitty suggest` instead (`roles/work.md` already says "never add tickets on a ticket branch"). This keeps the guide the same length or shorter.

Decided: refuse rather than commit the new ticket to `main` from the ticket worktree. Writing to the main checkout from a worktree races the runner and fails when the main checkout is dirty; plan worktrees and `chitty suggest` already exist for this.

Decided: only configured prefixes (the context's `prefix` and `old_prefixes`) mark a ticket branch, matching `land` and `chitty run`. `[contexts.*]` tables other than the default context are ignored at runtime (`docs/plan/config.md`), so their prefixes do not count.

Out of scope: plan or hotfix branches, other branches, and detached HEAD keep today's behaviour. Landing still renumbers provisional tickets found on a ticket branch.

No property test: branch classification is `ticket_branch_id`, already property-tested by `tests/test_land.py::test_ticket_branch_id`; this ticket only wires a refusal to it.

## Acceptance Criteria

- [x] New test `tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused`: with the `git_repo` fixture plus `old_prefixes = ["OLD"]` in the existing `[contexts.tasks]` table, on branch `task-1` and on branch `old-7`, `chitty add` exits non-zero with an error naming `chitty suggest` and `chitty worktree plan`, and leaves `HEAD` and `git status --porcelain` as they were before the command. On branch `backlog-1` (`BACKLOG` is only in the ignored `[contexts.backlog]` table), `chitty add` still succeeds with a provisional ID.
- [x] Regression tests: `tests/test_provisional_ids.py::test_add_on_main_is_sequential_and_feature_is_provisional`, `tests/test_provisional_ids.py::test_main_checkout_switched_to_feature_and_detached_head_are_provisional`, `tests/test_provisional_ids.py::test_linked_worktree_uses_default_context_with_provisional_id` and `tests/test_land.py::test_ticket_branch_id` pass (update that test's import if the function moves).
- [x] `src/chitty/roles/review.md` still tells reviewers to file unrelated work and bugs, now with `chitty suggest`, and no longer mentions `chitty add`.

## Plan

Move branch classification to the shared IDs module, add an early Repo.add guard and CLI regression test, and update reviewer guidance. Verify the new test fails before the fix, then run the requested regressions and project checks.

## Notes

### 2026-12-17T17:35:02Z jolly-violet-gannet

Before the fix, .venv/bin/pytest -q tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused failed: add succeeded on task-1 and created a provisional ticket instead of refusing.

### 2026-12-17T17:38:39Z jolly-violet-gannet

Full suite exposed two consequences of the guard: missing Git changed the prerequisite error, and a source-copy fixture added on a ticket branch. Preserve the existing prerequisite error and create that fixture on a feature branch before renaming it.

### 2026-12-17T17:50:16Z lively-yellow-yellowhammer

Reviewed:
1: pass - make test passes; applying the new test to the merge base and running pytest -q tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused failed because add exited 0 and created TASK-ZPTJBR instead of refusing.
2: pass - make test passed all requested regression tests (2064 tests passed); make check passed.
3: pass - inspected src/chitty/roles/review.md: unrelated work and bugs are directed to chitty suggest; chitty add is absent.

## Summary

Refuse adding tickets on configured ticket branches, including old prefixes; direct users and reviewers to suggest or a plan worktree. The new test failed before the fix; make check and make test pass.

## History

- 2026-12-12T11:17:52Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:53Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:07Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:07Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZZHF3X
- 2026-12-12T11:26:40Z plan-loop: changed owner
- 2026-12-12T11:26:40Z plan-loop to-plan → planning
- 2026-12-12T11:27:56Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-12T11:28:07Z plan-loop: changed description
- 2026-12-12T11:28:09Z plan-loop planning → cold-read
- 2026-12-12T11:28:35Z plan-loop: cold read
- 2026-12-12T11:28:37Z plan-loop cold-read → planning
- 2026-12-12T11:28:49Z plan-loop: changed acceptance criteria
- 2026-12-12T11:28:51Z plan-loop planning → cold-read
- 2026-12-12T11:29:18Z plan-loop: cold read
- 2026-12-12T11:29:19Z plan-loop cold-read → planning
- 2026-12-12T11:29:32Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:29:33Z plan-loop planning → cold-read
- 2026-12-12T11:30:02Z plan-loop: cold read
- 2026-12-12T11:30:03Z plan-loop cold-read → planning
- 2026-12-12T11:30:15Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:30:17Z plan-loop planning → cold-read
- 2026-12-12T11:30:36Z plan-loop: cold read
- 2026-12-12T11:30:38Z plan-loop cold-read → planning
- 2026-12-12T11:30:41Z plan-loop planning → to-approve
- 2026-12-12T11:39:01Z plucky-zinc-wren: changed notes
- 2026-12-12T18:29:33Z human to-approve → todo
- 2026-12-14T18:24:05Z zesty-ochre-toad: changed owner
- 2026-12-14T18:59:59Z able-zinc-adder todo → doing
- 2026-12-14T19:02:16Z able-zinc-adder: ran work with agent_command
- 2026-12-14T19:02:33Z able-zinc-adder: wrote the plan
- 2026-12-14T19:02:57Z able-zinc-adder: changed notes
- 2026-12-14T19:04:28Z able-zinc-adder: changed owner, notes
- 2026-12-14T19:04:28Z able-zinc-adder doing → to-plan
- 2026-12-14T22:38:59Z plan-loop: changed owner
- 2026-12-14T22:38:59Z plan-loop to-plan → planning
- 2026-12-14T22:39:38Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-14T22:39:43Z plan-loop planning → cold-read
- 2026-12-14T22:40:15Z plan-loop: cold read
- 2026-12-14T22:40:19Z plan-loop cold-read → planning
- 2026-12-14T22:40:27Z plan-loop: changed acceptance criteria
- 2026-12-14T22:40:29Z plan-loop planning → cold-read
- 2026-12-14T22:40:53Z plan-loop: cold read
- 2026-12-14T22:40:55Z plan-loop cold-read → planning
- 2026-12-14T22:40:58Z plan-loop planning → to-approve
- 2026-12-14T22:41:15Z plan-loop: changed owner
- 2026-12-17T14:52:56Z human to-approve → todo
- 2026-12-17T17:31:52Z jolly-violet-gannet todo → doing
- 2026-12-17T17:34:22Z jolly-violet-gannet: ran work with agent_command
- 2026-12-17T17:35:02Z jolly-violet-gannet: changed notes
- 2026-12-17T17:38:39Z jolly-violet-gannet: changed notes
- 2026-12-17T17:43:31Z jolly-violet-gannet: changed owner, summary
- 2026-12-17T17:43:31Z jolly-violet-gannet doing → review
- 2026-12-17T17:47:10Z lively-yellow-yellowhammer: ran review with agent_command
- 2026-12-17T17:50:16Z lively-yellow-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-17T17:50:16Z lively-yellow-yellowhammer review → done
