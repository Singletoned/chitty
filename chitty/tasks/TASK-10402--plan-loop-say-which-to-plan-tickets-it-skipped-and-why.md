---
title: 'Plan loop: say which to-plan tickets it skipped and why'
status: todo
created: 2026-12-07
moved_from: TASK-FZ58HK
---

## Description

`chitty run --mode plan` prints `No unowned to-plan tickets.` even when `to-plan` tickets exist but all have an owner (for example `human` or `untestable`) or a branch. The person then thinks the planner missed work. Skipping them is correct (`choose_ticket` in `src/chitty/planning.py`); the message just does not say what it skipped.

Change: add a pure function `no_ticket_message(tickets)` in `src/chitty/planning.py`, and use it in `run_plan` where it raises `NoNextTicket("No unowned to-plan tickets.")`. `tickets` is the list from `chitty list -s to-plan --json`, every one of which `choose_ticket` rejected.

- Empty list: `No unowned to-plan tickets.` (unchanged).
- Otherwise: `No unowned to-plan tickets; skipped: TASK-411 (owner human), TASK-1 (branch task-1).` One entry per ticket, in list order, giving the owner if it has one, else the branch.

The CLI already prints the `NoNextTicket` message and writes it to the idle summary, so nothing else changes.

Out of scope: the existing `skipped <ID>: has branch <branch>` stderr lines, and any output when a ticket is chosen.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_no_ticket_message` (Hypothesis): for lists of ticket dicts with unique IDs, each with a non-empty `owner` or `branch` (or both; text varies freely), the result equals `"No unowned to-plan tickets; skipped: " + ", ".join(entries) + "."`, where each entry is `<ID> (owner <owner>)` if the ticket has an owner, else `<ID> (branch <branch>)`, in list order; an empty list gives exactly `No unowned to-plan tickets.`
- [ ] `tests/test_planning.py::test_run_plan_reports_skipped_owned_tickets`: in the `runner` repo, add `[plan_commands]` with `start` and `resume` set to any command (no session starts), create `TASK-1` in `to-plan` on `main` and run `chitty edit TASK-1 --owner human`; then `runner.run("run", "--mode", "plan", exit_code=NO_NEXT_TICKET_EXIT)` has stderr containing `TASK-1 (owner human)`.

## History

- 2026-12-07T21:40:17Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FZ58HK
- 2026-12-07T22:20:56Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:02:29Z plan-loop: changed owner
- 2026-12-07T23:02:29Z plan-loop to-plan → planning
- 2026-12-07T23:03:16Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-07T23:03:40Z plan-loop: changed acceptance criteria
- 2026-12-07T23:03:49Z plan-loop: changed acceptance criteria
- 2026-12-07T23:03:57Z plan-loop planning → cold-read
- 2026-12-07T23:04:50Z plan-loop: changed acceptance criteria
- 2026-12-07T23:04:50Z plan-loop cold-read → planning
- 2026-12-07T23:04:57Z plan-loop planning → to-approve
- 2026-12-09T08:11:35Z human: changed owner
- 2026-12-09T08:11:35Z human to-approve → todo
