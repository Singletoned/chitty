---
title: Hold selection for open main-check-failed tickets
status: done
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

- [x] A Hypothesis property test of `ranked` over generated tickets (statuses, priorities, labels, owners, locks, dependencies) and modes: with any open `main-check-failed` ticket, eligible or not, the result is exactly the normal result filtered to open `main-check-failed` tickets; with none open (including only `done`, `dropped` or archived ones), the result equals today's. Fails without the change.
- [x] A test in `tests/test_next.py`: a `todo` `main-check-failed` ticket with no branch work and a failing check starts its agent with the `Check failed before this session` note and is not moved to `error`. Fails without the change. Regression tests: the existing check-failure tests in `tests/test_next.py` pass, and `make check` passes.

## Plan

Strengthen the generated ranking property with a guaranteed hold-triggering example, verify it fails against the base implementation, then run checks and hand off for review.

## Notes

### 2026-12-17T19:49:23Z friendly-dusky-badger

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-10532/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10532-20261217194516952794Z.log`)

### 2026-12-17T19:56:16Z nimble-pearl-newt

Before the fix, both new tests failed: ranking returned TASK-1 and TASK-2 instead of only the labelled TASK-2; the fresh fix ticket stopped with main fails the check instead of starting its agent.

### 2026-12-17T20:11:49Z golden-silver-heron

Review failed (tests): the generated ranking property does not reliably exercise the hold under the normal test profile.
1: fail - In a detached merge-base worktree with only the branch's test changes applied, `PYTHONPATH=src ../task-10532/.venv/bin/pytest -q tests/test_selection_main_check.py::test_main_check_hold_matches_normal_ranking tests/test_next.py::test_run_check_failure_on_main_check_fix_starts_agent` reported `.F`: the property passed against the unfixed ranking. Add generated or explicit examples that ensure an eligible unlabelled ticket and an open labelled ticket, and verify the property itself fails without the implementation.
2: pass - The same base command failed the runner test with `Error: main fails the check`; on the branch, `pytest -q tests/test_next.py` passed (74 passed, 29 subtests passed), and `make check` passed.

### 2026-12-17T20:22:27Z brisk-russet-gannet

The ranking property includes an explicit Hypothesis example with eligible labelled and unlabelled tickets. Against merge-base selection.py it fails with TASK-1 and TASK-2 instead of TASK-2; against the implementation it passes. Focused tests: 76 passed, 29 subtests passed; make check passed.

### 2026-12-17T20:33:58Z golden-teal-heron

Reviewed: selection hold and failing-check agent startup meet the criteria; earlier property-test finding is resolved.
1: pass - `pytest -q tests/test_selection_main_check.py tests/test_next.py` passed; the property against merge-base with branch tests failed with actual `TASK-1, TASK-2` versus expected `TASK-2`.
2: pass - the same pytest command passed (76 tests, 29 subtests), and `make check` passed. The new runner test against merge-base failed with `Error: main fails the check`.

## Summary

Selection holds to open main-check-failed tickets, and a fresh fix ticket starts despite a failing check. The ranking property guarantees a hold-triggering example and fails against the base implementation; runner regression and checks pass.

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
- 2026-12-17T19:45:18Z friendly-dusky-badger todo → doing
- 2026-12-17T19:49:23Z friendly-dusky-badger: changed notes
- 2026-12-17T19:49:23Z friendly-dusky-badger doing → todo
- 2026-12-17T19:53:04Z nimble-pearl-newt todo → doing
- 2026-12-17T19:55:24Z nimble-pearl-newt: ran work with agent_command
- 2026-12-17T19:55:37Z nimble-pearl-newt: wrote the plan
- 2026-12-17T19:56:16Z nimble-pearl-newt: changed notes
- 2026-12-17T20:05:21Z nimble-pearl-newt: changed owner, summary
- 2026-12-17T20:05:21Z nimble-pearl-newt doing → review
- 2026-12-17T20:08:59Z golden-silver-heron: ran review with agent_command
- 2026-12-17T20:11:49Z golden-silver-heron: changed acceptance criteria, notes
- 2026-12-17T20:11:49Z golden-silver-heron review → doing
- 2026-12-17T20:15:24Z brisk-russet-gannet: ran work with agent_command
- 2026-12-17T20:15:42Z brisk-russet-gannet: wrote the plan
- 2026-12-17T20:22:27Z brisk-russet-gannet: changed owner, notes, summary
- 2026-12-17T20:22:27Z brisk-russet-gannet doing → review
- 2026-12-17T20:26:00Z mellow-russet-crane: ran review with agent_command
- 2026-12-17T20:31:39Z golden-teal-heron: ran review with agent_command
- 2026-12-17T20:33:58Z golden-teal-heron: changed notes; ticked acceptance criteria
- 2026-12-17T20:33:58Z golden-teal-heron review → done
