---
title: Allow `chitty guide plan` and `cold-read` under `workflow = "tickets"`
status: done
created: 2026-11-28
---

## Description

### Why

In a repository using `workflow = "tickets"` (the default for new setups without a `workflow` key), `chitty guide plan` and `chitty guide cold-read` fail with `chitty guide <role> needs workflow = "runner" in the Chitty config`. Planning and cold-reading tickets do not need `chitty run`, so agents in `tickets` repositories should be able to read both guides directly.

### Change

- In `src/chitty/store.py`, add `TICKETS_ROLE_NAMES = frozenset({"plan", "cold-read"})` next to `ROLE_NAMES`.
- In `guide` (`src/chitty/store.py`):
  1. Keep the `role not in ROLE_NAMES` check first.
  2. Reject any `workflow` outside `{"tickets", "runner"}` with `ChittyError(f"unknown workflow {workflow!r}; choose from tickets, runner")`, matching `managed_guide`.
  3. When `workflow == "tickets"` and `role not in TICKETS_ROLE_NAMES`, raise `ChittyError(runner_required_message(f"guide {role}"))`.
  4. For `plan` and `cold-read` under `workflow == "tickets"`, return the same text as under `"runner"`, keeping the `plan` no-ticket-ID check and the `cold-read <ID>` status check.
- In `src/chitty/cli.py`, update `TICKETS_GUIDE_HELP` to list `chitty guide`, `chitty guide plan`, and `chitty guide cold-read TASK-12` (matching the `Examples:` layout of `guide_`), without naming runner-only roles (`work`, `review`, `repair`, `setup`, `rebase`).
- In `docs/plan/agent-instructions.md` (lines 14–15), update the workflow note so it says `plan` and `cold-read` work under `workflow = "tickets"`, while runner-only roles refuse.

No property test: `ROLE_NAMES` (7 roles) and valid workflows (`tickets`, `runner`) are small fixed sets, so exhaustive tests cover every combination.

### Out of scope

Changing `src/chitty/roles/plan.md`, `src/chitty/roles/cold-read.md`, or `src/chitty/guide.md`; `chitty cold-read` (the command that starts a cold-reader agent); other roles (`work`, `review`, `repair`, `setup`, `rebase`).

## Acceptance Criteria

- [x] In `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets::test_direct_guide_refuses_non_runner_workflows`, calling `guide(role, directory=self.root, workflow=workflow)` raises `ChittyError` with `unknown workflow` for `workflow` in `("bogus", "", "Runner")` across every role in `ROLE_NAMES`, raises `ChittyError` with `needs workflow = "runner"` for `workflow="tickets"` on every runner-only role (`work`, `review`, `repair`, `setup`, `rebase`), and returns the same text as `workflow="runner"` for `plan` and `cold-read` under `workflow="tickets"`. Fails without the change.
- [x] In `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets::test_each_role_guide_is_refused` (or a sibling test in the same class), under `workflow = "tickets"`, `chitty guide plan` exits 0 with the same text as `guide("plan", directory=self.root, workflow="runner")` and `chitty guide plan TASK-1` exits 1 with `does not take a ticket ID`; `chitty guide cold-read` exits 0 with the same text as under `"runner"`, while `chitty guide cold-read <ID>` exits 0 (with the `"Work only on Chitty ticket <ID>."` prefix) for a `cold-read` ticket and exits 1 for a `todo` ticket; every runner-only role in `ROLE_NAMES`, with or without a ticket ID, still exits 1 with `chitty guide <role> needs workflow = "runner" in the Chitty config`. Fails without the change.
- [x] In `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets::test_general_guide_and_help`, under `workflow = "tickets"`, `chitty guide --help` exits 0, includes `chitty guide`, `chitty guide plan`, and `chitty guide cold-read TASK-12`, and does not mention any runner-only role (`work`, `review`, `repair`, `setup`, `rebase`). Fails without the change. Regression tests: `tests/test_guide_workflow.py::TestRoleGuidesRunnerCompatibility::test_runner_guides` and `tests/test_guide_cold_read.py::TestColdReadGuide` pass unchanged. `make check` passes.

## Plan

Add exhaustive workflow and CLI tests first and confirm they fail; allow the two planning guides in tickets workflow, update help and design note, then format, run checks and hand off.

## Notes

Before the fix, the tickets workflow tests failed for both planning guides, invalid workflow errors and missing help examples; runner-only refusal passed.

Reviewed: implementation and complete diff match the ticket.
1: pass - make check; test_direct_guide_refuses_non_runner_workflows on merge-base with branch tests failed with runner-required instead of unknown workflow and refused plan/cold-read.
2: pass - make check; test_planning_guides on merge-base with branch tests failed because both guides required runner; runner-only refusal tested for both argument forms.
3: pass - make check (1417 passed, including unchanged runner and cold-read regressions); test_general_guide_and_help on merge-base with branch tests failed because chitty guide plan was missing.

## Summary

Planning and cold-read guides now work in tickets workflow; runner-only guides remain restricted, invalid workflows fail clearly, and tickets help lists the available guides. Exhaustive workflow and CLI tests failed before the fix; make check passes.

## History

- 2026-11-28T13:02:04Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:04Z mellow-pearl-adder: changed notes
- 2026-11-28T19:30:35Z witty-white-ibis backlog → planning
- 2026-11-28T19:33:09Z witty-white-ibis: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T19:33:09Z witty-white-ibis planning → cold-read
- 2026-11-28T19:34:54Z witty-white-ibis: changed description, acceptance criteria
- 2026-11-28T19:34:54Z witty-white-ibis cold-read → planning
- 2026-11-28T19:34:56Z witty-white-ibis planning → todo
- 2026-11-28T21:12:11Z witty-indigo-eel todo → doing
- 2026-11-28T21:14:40Z witty-indigo-eel: wrote the plan
- 2026-11-28T21:15:04Z witty-indigo-eel: changed notes
- 2026-11-28T21:17:59Z witty-indigo-eel: changed summary
- 2026-11-28T21:20:15Z witty-indigo-eel doing → review
- 2026-11-28T21:26:11Z plucky-pearl-puffin: changed notes; ticked acceptance criteria
- 2026-11-28T21:26:11Z plucky-pearl-puffin review → done
