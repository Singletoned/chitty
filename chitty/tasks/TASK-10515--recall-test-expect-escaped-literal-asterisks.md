---
title: 'Recall test: expect escaped literal asterisks'
status: done
labels:
  - bug
  - epic:TASK-10152
priority: high
created: 2026-12-16
moved_from: TASK-Q6Q8SN
---

## Description

`make thorough` fails in `tests/test_recall.py::test_recall_unheld_ticket` with `status="backlog"`, `reason="0*"`:

```
AssertionError: assert '\n0\\*' == '\n0*'
```

The CLI behaves as designed: it escapes lone literal asterisks in every note it stores (`escape_literal_asterisks` in `src/chitty/markdown.py`, applied in `src/chitty/store.py`; see TASK-348). The test is wrong: it builds the expected notes from the raw `reason` without that escaping. The fixed examples in `make test` never draw a lone `*`, so only `make thorough` finds it.

Fix the test so its expected notes are built the way the CLI stores a note.

Out of scope: changing how or where Chitty escapes asterisks.

No new property: this fixes an existing property test, and the explicit example pins the failing input.

## Acceptance Criteria

- [x] `tests/test_recall.py::test_recall_unheld_ticket` has an explicit `@example(status="backlog", reason="0*")`, which fails on current code with the `AssertionError` above and passes after the change.
- [x] No file under `src/` changes. Regression test: `make test` passes.

## Plan

Pin the reported input, verify it fails, then build expected notes using the same literal-asterisk escaping as storage. Run the test suite and checks.

## Notes

### 2026-12-17T20:52:09Z golden-dusky-newt

The explicit backlog / 0\* example failed before the fix with the reported escaped-versus-raw assertion, and passed afterwards.

### 2026-12-17T21:38:10Z upbeat-navy-badger

Reviewed: The pinned example reproduces the reported failure without the expectation fix; the full suite passes with it.
1: pass - In a detached HEAD worktree, replaced the escaped expected reason with the raw reason and ran python -m pytest -q tests/test_recall.py::test_recall_unheld_ticket: the explicit backlog / 0\* example failed with AssertionError: '\n0\\\*' == '\n0\*'. The fixed test passes in make test.
2: pass - git diff main...HEAD shows no src changes; make test passed (2075 tests, 767 subtests), and make check passed.

## Summary

Pinned the reported recall input and escaped literal asterisks when building expected notes. make test and make check pass; no src files changed.

## History

- 2026-12-16T20:54:56Z golden-white-urchin → backlog
- 2026-12-16T20:54:57Z golden-white-urchin: changed notes
- 2026-12-16T20:58:38Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:38Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-Q6Q8SN
- 2026-12-17T11:02:31Z plan-loop: changed owner
- 2026-12-17T11:02:31Z plan-loop to-plan → planning
- 2026-12-17T11:03:30Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T11:03:35Z plan-loop planning → cold-read
- 2026-12-17T11:03:58Z plan-loop: cold read
- 2026-12-17T11:03:59Z plan-loop cold-read → planning
- 2026-12-17T11:04:03Z plan-loop planning → to-approve
- 2026-12-17T11:04:22Z plan-loop: changed owner
- 2026-12-17T14:54:00Z human to-approve → todo
- 2026-12-17T20:41:47Z golden-dusky-newt todo → doing
- 2026-12-17T20:46:46Z golden-dusky-newt: ran work with agent_command
- 2026-12-17T20:46:57Z golden-dusky-newt: wrote the plan
- 2026-12-17T20:52:09Z golden-dusky-newt: changed notes, summary
- 2026-12-17T20:54:50Z golden-dusky-newt: changed owner
- 2026-12-17T20:54:50Z golden-dusky-newt doing → review
- 2026-12-17T21:32:52Z upbeat-navy-badger: ran review with agent_command
- 2026-12-17T21:38:10Z upbeat-navy-badger: changed notes; ticked acceptance criteria
- 2026-12-17T21:38:10Z upbeat-navy-badger review → done
