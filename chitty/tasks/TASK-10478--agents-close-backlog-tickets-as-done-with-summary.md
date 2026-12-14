---
title: Agents close `backlog` tickets as `done` with `--summary`
status: done
priority: high
created: 2026-12-12
moved_from: TASK-FQCGB6
---

## Description

### Why

An agent cannot close a finished grouping ticket as `done`. `chitty edit <ID> -s done` refuses for agents outside `review`, so the only route is `-s review`, which runs the full check (2–3 minutes) and then needs another agent session to approve a ticket with nothing to review. People can already close `backlog`, `to-plan` and `planning` tickets with `--human --summary` (TASK-10135). The person decided (2026-12-12) that agents may do the same, but only from `backlog`; a ticket in any other status goes to `backlog` first.

### Change

In `src/chitty/store.py`, extend `direct_done_refusal` with keyword arguments `has_criteria: bool` and `has_branch: bool`. For a non-human edit from `backlog`, return `None` when `has_summary` is true and `has_criteria` and `has_branch` are false. Otherwise refuse, checking in this order and naming the first problem: `--summary` missing; the ticket has acceptance criteria (they need review); a ticket branch exists (its work needs review and landing). Everything else keeps its current result, including the agent retry from `error` with a note and all human results.

In `Repo._edit_stored`, pass:

- `has_criteria`: true when the stored ticket has criteria or the same edit adds or replaces them (`edit.add_criteria`, `edit.replace_criteria`).
- `has_branch`: `git.has_branch_ref(self.root, str(task_id).lower())`, which matches an exact local or remote `task-<n>` ref. Run it only for a non-human move from `backlog` to `done`.

The MCP `edit` tool uses the same path, so it needs no change.

### Out of scope

The slow check when a code-less ticket moves to `review` (absorbed TASK-CCQFD8); direct `done` from `to-plan` or `planning` for agents; creating a ticket as `done` with `chitty add`; guide wording.

## Acceptance Criteria

- [ ] In `tests/test_check_edit.py::test_direct_done_refusal_matrix`, extend the loop over every status except `review` and `done` to vary `has_criteria` and `has_branch` too. Assert that an agent gets `None` exactly when the status is `backlog`, `has_summary` is true and both new flags are false, or when the existing `error` retry rule allows it; that an agent refused from `backlog` gets a message naming `--summary`, else criteria, else branch, in that order; that an agent from any other status keeps its current result; and that human results do not depend on the two new flags. Fails without the change.
- [ ] In `tests/test_edit_human.py::test_agent_closes_backlog_ticket_as_done`, without `--human`: `chitty edit <ID> -s done --summary "Shipped in TASK-1."` on a `backlog` ticket with no criteria and no `task-<n>` branch exits 0 and writes `status: done` and the summary. The same command exits 1 without changing status, with the matching refusal, when the ticket has a criterion, when the same command adds one with `--ac`, when a local `task-<n>` branch exists at `main`'s tip (made with `git branch`), when `--summary` is missing or blank, or when the ticket is in `planning`. Fails without the change.
- [ ] Regression tests: `tests/test_edit_human.py::test_direct_done_cases`, `tests/test_edit_human.py::test_edit_without_human_still_refuses` and `tests/test_cli.py::test_review_can_be_disabled` pass unchanged. `make check` passes.

## Plan

Add matrix and CLI regression tests first and verify they fail; then implement backlog-only direct completion with ordered checks and conditional branch lookup, run formatting and checks, and hand off for review.

## Notes

### 2026-12-14T19:24:11Z able-ochre-vole

Before the fix, the direct-done matrix fails on the missing new arguments and the CLI test fails on the backlog refusal, including the expected successful close.

### 2026-12-14T19:24:50Z able-ochre-vole

The first CLI test run after implementation exposed a test setup mistake: add creates a non-backlog ticket by default, so the supposedly backlog cases still returned the existing review-first refusal. Set the status explicitly in the test.

### 2026-12-14T19:25:29Z able-ochre-vole

With the corrected explicit backlog setup, both new tests also fail against the original store.py: the matrix rejects the new arguments and six CLI subcases get the old review-first refusal.

### 2026-12-14T19:32:03Z mellow-lilac-adder

Reviewed: implementation and complete diff meet the criteria.
1: pass - test_direct_done_refusal_matrix passes; on the merge base with branch tests applied it fails with unexpected keyword argument has_criteria.
2: pass - test_agent_closes_backlog_ticket_as_done passes all seven cases; on the merge base six subcases fail with the old review-first refusal.
3: pass - the three unchanged regression tests pass; make check passes.

## Summary

Agents can close backlog tickets directly with a nonblank summary when no criteria or ticket branch exist; ordered refusals preserve review for work needing it. Added matrix and CLI coverage, confirmed both fail before the fix, and passed the requested regressions and make check.

## History

- 2026-12-12T11:17:57Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:58Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:11Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:11Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-FQCGB6
- 2026-12-12T11:35:53Z plan-loop: changed owner
- 2026-12-12T11:35:53Z plan-loop to-plan → planning
- 2026-12-12T19:57:17Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-12T19:57:28Z plan-loop: changed acceptance criteria
- 2026-12-12T19:57:30Z plan-loop planning → cold-read
- 2026-12-12T19:57:58Z plan-loop: cold read
- 2026-12-12T19:57:59Z plan-loop cold-read → planning
- 2026-12-12T19:58:13Z plan-loop: changed description
- 2026-12-12T19:58:14Z plan-loop: changed acceptance criteria
- 2026-12-12T19:58:15Z plan-loop: changed acceptance criteria
- 2026-12-12T19:58:17Z plan-loop planning → cold-read
- 2026-12-12T19:58:41Z plan-loop: cold read
- 2026-12-12T19:58:43Z plan-loop cold-read → planning
- 2026-12-12T19:58:46Z plan-loop planning → to-approve
- 2026-12-14T11:48:44Z human to-approve → todo
- 2026-12-14T18:24:07Z zesty-ochre-toad: changed owner
- 2026-12-14T19:21:06Z able-ochre-vole todo → doing
- 2026-12-14T19:23:18Z able-ochre-vole: ran work with agent_command
- 2026-12-14T19:23:30Z able-ochre-vole: wrote the plan
- 2026-12-14T19:24:11Z able-ochre-vole: changed notes
- 2026-12-14T19:24:50Z able-ochre-vole: changed notes
- 2026-12-14T19:25:29Z able-ochre-vole: changed notes
- 2026-12-14T19:25:45Z able-ochre-vole: changed summary
- 2026-12-14T19:27:54Z able-ochre-vole: changed owner
- 2026-12-14T19:27:54Z able-ochre-vole doing → review
- 2026-12-14T19:31:04Z mellow-lilac-adder: ran review with agent_command
- 2026-12-14T19:32:03Z mellow-lilac-adder: changed notes
- 2026-12-14T19:32:03Z mellow-lilac-adder review → done
