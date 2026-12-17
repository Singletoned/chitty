---
title: 'Recall test: expect escaped literal asterisks'
status: todo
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

- [ ] `tests/test_recall.py::test_recall_unheld_ticket` has an explicit `@example(status="backlog", reason="0*")`, which fails on current code with the `AssertionError` above and passes after the change.
- [ ] No file under `src/` changes. Regression test: `make test` passes.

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
