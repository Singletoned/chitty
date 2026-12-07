---
title: '`run --loop`: give the loop its own actor'
status: todo
created: 2026-12-07
moved_from: TASK-RE3679
---

## Description

When a `chitty run --loop` child fails, `run_loop` in `src/chitty/run.py` builds its `error_reporter` context with `"actor": actor()`. From a plain terminal with no `CHITTY_ACTOR` or session variable, `actor()` raises `cannot determine actor; ...`, so the stop report never reaches `error_reporter` and the person sees a second, unrelated error after `stopped · exit 1`. Seen in this repository, echonomicon and shelfpath (2026-12-05 to 2026-12-07). A single `chitty run` avoids this by setting `CHITTY_ACTOR` to `run_actor(str(uuid4()))` before anything else (`_run_once` area, near the `"actor": actor()` context in `src/chitty/run.py`).

At the start of `run_loop`, compute one loop actor with `run_actor(str(uuid4()))` and use it as the stop report's `"actor"`. Do not set it in `os.environ`: each child `chitty run` sets its own.

This ticket owns the stray actor error that `TASK-10438` also reports; that ticket keeps only the `Missing plan_commands` message.

## Acceptance Criteria

- [ ] New test `tests/test_run_loop.py::test_stop_reports_without_actor_environment`: like `test_stop_reports_once`, but after the fixtures run, remove `CHITTY_ACTOR` and every variable name (the first element of each pair) in `chitty.actor._SESSION_IDENTITIES` with `monkeypatch.delenv(..., raising=False)`; `run_loop` returns the child's exit code, `report_error` is called once, and its context's `actor` is a non-empty string. Fails today with `cannot determine actor` (`test_stop_reports_once` passes only because the `cli` fixture sets `CHITTY_ACTOR`). No property: one fixed failure path.
- [ ] Regression tests: `tests/test_run_loop.py::test_stop_reports_once`.

## Notes

### 2026-12-07T21:40:18Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:18Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-RE3679
- 2026-12-07T22:34:04Z kind-ochre-toad backlog → planning
- 2026-12-07T22:34:07Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:34:10Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:35:35Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:35:39Z kind-ochre-toad: changed description
- 2026-12-07T22:35:43Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:35:46Z kind-ochre-toad planning → todo
