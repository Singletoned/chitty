---
title: Hold selection for open main-check-failed tickets
status: todo
labels:
  - bug
  - epic:TASK-10153
priority: high
created: 2026-12-17
moved_from: TASK-VFMB93
---

## Description

### Why

TASK-10531 makes the runner file a ticket labelled `main-check-failed` when `main` fails the check, then keep running. Until that ticket is fixed, every other ticket would meet the same failing check, so the runner must work only on the fix. This ticket adds that hold and lets the fix ticket's agent start despite the failing check. It must land first.

### Change

- Selection hold: while any open ticket (in a configured context, not archived, not `done` or `dropped`) is labelled `main-check-failed`, `ranked` in `src/chitty/selection.py` filters its normal result to those tickets, in the normal order. If none of them is eligible in the selected mode (locked, waiting on dependencies, wrong mode), selection raises `NoNextTicket` as usual.
- In `_run_check` (`src/chitty/run.py`), a `todo` ticket labelled `main-check-failed` with a failing check and no branch work is handled like a `todo` ticket with branch work: its agent starts with the `Check failed before this session` note, with no `MainCheckFailed` and no ticket error.
- `docs/plan/next-action-and-runner.md` describes both.

### Out of scope

Filing the `main-check-failed` ticket and not stopping the run: TASK-10531.

## Acceptance Criteria

- [ ] A Hypothesis property test of `ranked` over generated tickets (statuses, priorities, labels, owners, locks, dependencies) and modes: with any open `main-check-failed` ticket, eligible or not, the result is exactly the normal result filtered to open `main-check-failed` tickets; with none open (including only `done`, `dropped` or archived ones), the result equals today's. Fails without the change.
- [ ] A test in `tests/test_next.py`: a `todo` `main-check-failed` ticket with no branch work and a failing check starts its agent with the `Check failed before this session` note and is not moved to `error`. Fails without the change. Regression tests: the existing check-failure tests in `tests/test_next.py` pass, and `make check` passes.

## History

- 2026-12-17T19:27:10Z friendly-indigo-yellowhammer → planning
- 2026-12-17T19:27:26Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:27:58Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:28:00Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:28:11Z friendly-indigo-yellowhammer: changed description, acceptance criteria
- 2026-12-17T19:28:13Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:28:35Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:28:37Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:28:44Z friendly-indigo-yellowhammer: changed description
- 2026-12-17T19:28:46Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:29:10Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:29:12Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:30:18Z friendly-indigo-yellowhammer planning → todo
- 2026-12-17T19:30:23Z friendly-indigo-yellowhammer: renumbered from TASK-VFMB93
