---
title: 'Inbox own project name: accept it with `--pull` and `--dismiss`'
status: done
labels:
  - bug
priority: low
created: 2026-12-21
moved_from: TASK-JTD86W
---

## Description

In a plan worktree of this repository, `chitty inbox chitty --pull` fails with "project 'chitty' is registered to /Users/singletoned/src/singletoned/chitty". `chitty inbox --pull` works there. `--dismiss` has the same fault.

Cause: `pull` and `dismiss` in `src/chitty/inbox.py` treat every named project as an ownerless inbox to adopt, and refuse any project that has an owner. The CLI and the MCP `inbox` tool both call these functions.

Change: in those two functions, when `project` equals the current repository's configured `project` name, behave exactly as if it had been left out. So `pull` accepts `REQ-` requests and registers an ownerless inbox to this repository, `dismiss` does neither, and both still refuse when another live repository owns the name.

Update the `inbox PROJECT` sentence in `docs/plan/cli.md`.

Out of scope: other project names, paths as `PROJECT`, listing, and the refusal to pull on `main` in the main checkout.

## Acceptance Criteria

- [x] New parametrised test `tests/test_inbox.py::test_own_project_name_matches_no_name`: for `pull` of everything, `pull` of one suggestion ID and one `REQ-` ID, and `dismiss` of one suggestion ID, each with the inbox ownerless, owned by this repository, or owned by another live repository, passing the own name gives the same outcome (success or refusal), created tickets, remaining inbox items and `repo` file as passing no name. No property test: the states are a small fixed set.
- [x] New test `tests/test_cli.py::test_inbox_accepts_own_project_name`: in a linked worktree of the registered checkout, `chitty inbox <own name> --pull` imports a waiting suggestion.
- [x] Three existing tests expect the old refusal of the own name. Remove that case from `tests/test_inbox.py::test_project_pull_and_dismiss_refusals`, and expect success for it in `tests/test_cli.py::test_inbox_dismiss` and `tests/test_mcp.py::test_inbox_dismiss`. Keep their other refusals.
- [x] Regression tests: `tests/test_property_inbox.py::test_adopt_ownerless_inbox` and `tests/test_cli.py::test_inbox_pull_refuses_main_checkout` pass.

## Plan

Compare named and unnamed inbox operations across ownership states, add linked-worktree CLI coverage and update existing expectations. Normalize the configured own project name to the unnamed path in pull and dismiss, then update the CLI plan and run checks.

## Notes

### 2026-12-22T09:19:21Z upbeat-ginger-zander

Before the fix, test_own_project_name_matches_no_name[all-ownerless] fails: named pull imports only the suggestion whereas unnamed pull imports both request and suggestion. The first test run also exposed a test snapshot issue when adoption deletes the registration; corrected the test to list through the repository.

### 2026-12-22T09:30:14Z lively-jade-marten

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10607`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10607-20261222092552963459Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-22T09:31:54Z lively-quartz-zander

Triage: the review check passed lint and type checking, then failed only `tests/test_inbox.py::test_own_project_name_matches_no_name[all-ownerless]` (2332 passed). In `.chitty/check.log`, the two runs agree on the operation result but differ at tuple index 1, the raw rendered tickets. Both pulls stamp Notes and History from the live clock, so comparing full Markdown can fail when the runs cross a second boundary. Fix this in this ticket, not in a separate follow-up: give the two runs a fixed test clock so the complete ticket comparison remains meaningful. As regression evidence, force the runs onto different seconds with the unfixed test, then confirm the fixed test passes under the same conditions. See “Freeze the clock in the flaky provisional-renumbering transaction test” (`TASK-553`) for precedent. Leave production inbox behavior unchanged by the test repair.

### 2026-12-22T10:43:59Z eager-ebony-urchin

Repair regression evidence: adding a 1.1 second delay between comparisons made all-ownerless fail on ticket timestamps before the fix; the same delayed test passed with the fixed store clock. Removed the artificial delay. make check and 15 focused tests pass.

### 2026-12-22T13:19:57Z tidy-hazel-heron

Reviewed: Own-name operations follow the unnamed path; make check passed.
1: pass - 12 parametrized cases passed; with branch tests applied to the merge base, PYTHONPATH=src python -m pytest -q tests/test_inbox.py::test_own_project_name_matches_no_name failed all 12, including missing request import and owner refusal.
2: pass - test_inbox_accepts_own_project_name passed; on the merge base it failed with project registered to the checkout.
3: pass - test_project_pull_and_dismiss_refusals, test_inbox_dismiss in both CLI and MCP passed; the two changed dismiss tests failed on the merge base with project registered to the checkout.
4: pass - test_adopt_ownerless_inbox and test_inbox_pull_refuses_main_checkout passed.

## Summary

Own project names use the unnamed inbox path for pull and dismiss. Ownership equivalence and linked-worktree tests cover the behavior; the equivalence test freezes the ticket clock to avoid second-boundary flakes.

## History

- 2026-12-21T22:01:54Z quick-zinc-ibis → backlog
- 2026-12-21T22:01:55Z quick-zinc-ibis: changed notes
- 2026-12-21T22:02:14Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T22:02:14Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T22:02:23Z quick-zinc-ibis: renumbered from TASK-JTD86W
- 2026-12-21T22:07:41Z plan-loop to-plan → planning
- 2026-12-21T22:08:36Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T22:09:08Z plan-loop planning → cold-read
- 2026-12-21T22:09:46Z plan-loop: cold read
- 2026-12-21T22:09:53Z plan-loop cold-read → planning
- 2026-12-21T22:10:08Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:10:16Z plan-loop planning → cold-read
- 2026-12-21T22:11:00Z plan-loop: cold read
- 2026-12-21T22:11:07Z plan-loop cold-read → planning
- 2026-12-21T22:11:24Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:11:33Z plan-loop planning → cold-read
- 2026-12-21T22:12:09Z plan-loop: cold read
- 2026-12-21T22:12:15Z plan-loop cold-read → planning
- 2026-12-21T22:12:36Z plan-loop: changed title, acceptance criteria
- 2026-12-21T22:12:36Z plan-loop planning → to-approve
- 2026-12-21T23:29:06Z human to-approve → todo
- 2026-12-22T09:12:51Z upbeat-ginger-zander todo → doing
- 2026-12-22T09:18:06Z upbeat-ginger-zander: ran work with agent_command
- 2026-12-22T09:18:23Z upbeat-ginger-zander: wrote the plan
- 2026-12-22T09:19:21Z upbeat-ginger-zander: changed notes
- 2026-12-22T09:22:50Z upbeat-ginger-zander: changed summary
- 2026-12-22T09:25:45Z upbeat-ginger-zander: changed owner
- 2026-12-22T09:25:45Z upbeat-ginger-zander doing → review
- 2026-12-22T09:30:14Z lively-jade-marten: changed notes
- 2026-12-22T09:30:14Z lively-jade-marten review → error
- 2026-12-22T09:31:54Z lively-quartz-zander: changed notes
- 2026-12-22T10:37:59Z eager-ebony-urchin: ran work with agent_command
- 2026-12-22T10:43:59Z eager-ebony-urchin: changed owner, notes, summary
- 2026-12-22T10:43:59Z eager-ebony-urchin error → review
- 2026-12-22T13:18:42Z tidy-hazel-heron: ran review with agent_command
- 2026-12-22T13:19:57Z tidy-hazel-heron: changed notes; ticked acceptance criteria
- 2026-12-22T13:19:57Z tidy-hazel-heron review → done
