---
title: '`chitty add` refuses on a ticket branch'
status: planning
labels:
  - bug
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-ZZHF3X
---

## Description

`chitty add` run on a ticket branch (a branch named like `task-12`) commits the new ticket to that branch. The ticket reaches `main` only when that branch lands. If a reviewer then blocks the branch's ticket on the new ticket, neither can land, and on `main` the new ticket does not exist. This happened in another project: a reviewer filed a follow-up bug with `chitty add`, blocked the reviewed ticket on it, and `chitty show` on `main` said "no task".

Change: `Repo.add` in `src/chitty/store.py` refuses when the current branch is a ticket branch, before writing anything. Use the rule in `land.ticket_branch_id` (the lowercase ID of a configured prefix); move that function where `store.py` can import it without an import cycle. The error says to send the work with `chitty suggest <project>` or to file it from a plan worktree made by `chitty worktree plan <name>`. The MCP `add` tool also calls `Repo.add`, so it refuses too without a separate test.

Also change the two places in `src/chitty/roles/review.md` that tell reviewers to file work with `chitty add` so they say `chitty suggest` instead (`roles/work.md` already says "never add tickets on a ticket branch"). This makes the guide shorter.

Decided: refuse rather than commit the new ticket to `main` from the ticket worktree. Writing to the main checkout from a worktree races the runner and fails when the main checkout is dirty; plan worktrees and `chitty suggest` already exist for this.

Out of scope: plan or hotfix branches, other branches, and detached HEAD keep today's behaviour. Landing still renumbers provisional tickets found on a ticket branch.

No property test: branch classification is `land.ticket_branch_id`, already property-tested by `tests/test_land.py::test_ticket_branch_id`; this ticket only wires a refusal to it.

## Acceptance Criteria

- [ ] New test `tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused`: with the `git_repo` fixture, on branch `task-1` and on branch `backlog-k7q2my` (the fixture's random-ID `BACKLOG` context), `chitty add` exits non-zero with an error naming `chitty suggest` and `chitty worktree plan`, and leaves `HEAD` and `git status --porcelain` as they were before the command.
- [ ] Regression tests: `tests/test_provisional_ids.py::test_add_on_main_is_sequential_and_feature_is_provisional`, `tests/test_provisional_ids.py::test_main_checkout_switched_to_feature_and_detached_head_are_provisional`, `tests/test_provisional_ids.py::test_linked_worktree_uses_default_context_with_provisional_id` and `tests/test_land.py::test_ticket_branch_id` pass (update that test's import if the function moves).
- [ ] `src/chitty/roles/review.md` still tells reviewers to file unrelated work and bugs, now with `chitty suggest`, and no longer mentions `chitty add`.

## Plan

Move branch classification to the shared IDs module, add an early Repo.add guard and CLI regression test, and update reviewer guidance. Verify the new test fails before the fix, then run the requested regressions and project checks.

## Notes

### 2026-12-12T11:39:01Z plucky-zinc-wren

Triage correction: the suggestion said the two tickets wait on each other for ever; that was not checked. In circuitry, `CIRCUIT-JJDSX5` was unblocked by hand and landed, and `CIRCUIT-NADZ65` was then dropped ("created on a scraper branch by mistake"). The real cost: while the reviewed ticket is blocked, the follow-up exists only on its branch, so `chitty show` on `main` says `no task` and the blocking note points at nothing until a person untangles it.

### 2026-12-14T19:02:57Z able-zinc-adder

Before the fix, .venv/bin/pytest -q tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused failed for both branches: add succeeded and created a provisional ticket instead of refusing.

### 2026-12-14T19:04:28Z able-zinc-adder

Design blocker: the BACKLOG fixture context is not configured at runtime. src/chitty/config.py RepoConfig._resolve_prefixes replaces contexts with the single tasks context and ignores contexts.backlog; docs/plan/config.md explicitly documents this. The requested guard using the configured prefixes therefore cannot refuse backlog-k7q2my in this fixture. The new test failed on both branches before the fix; with the specified guard task-1 passed but backlog-k7q2my still added a ticket. Decide whether to change the criterion to use a configured old_prefix such as BACKLOG, or expand branch classification to legacy unconfigured prefixes (and define how to discover them). Recommend the old_prefix fixture: it tests multiple configured prefixes without changing the classification rule.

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
