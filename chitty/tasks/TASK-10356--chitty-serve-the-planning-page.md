---
title: "`chitty serve`: the planning page"
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10359
  - TASK-10353
created: 2026-12-05
moved_from: TASK-QA65N7
---

## Description

Move `scripts/plan_loop.py serve` into Chitty as `chitty serve` (parent `TASK-10157`), keeping the page and its buttons as they are, and delete the script.

- The page code (`serve`, `render_page`, `edit_arguments`, `answers_from_form`, `markdown`) goes in a new `src/chitty/page.py`; `cli.py` stays thin. Move every `test_page_*`, `test_record_text_is_rendered_as_markdown`, `test_edit_arguments` and `test_answers_from_form` from `tests/test_plan_loop.py` to `tests/test_planning.py` unchanged.
- It reads records from `<git common dir>/chitty/plan/` (`git_common_dir` in `src/chitty/config.py`).
- It keeps running Chitty as `Path(sys.executable).parent / "chitty"` in the main checkout, as `run_loop` in `src/chitty/run.py` does.
- It listens on `127.0.0.1` at the port from `serve_port(environ)`, a pure function in `page.py`: `CHITTY_SERVE_PORT` unset gives `0` (a free port); ASCII digits only (leading zeros allowed), 0 to 65535, give that number; anything else (empty, spaces, signs, out of range) fails with an error naming `CHITTY_SERVE_PORT`. It prints its URL. `PLAN_LOOP_PORT` goes.
- Delete `scripts/plan_loop.py`, `tests/test_plan_loop.py` once empty, and the plan loop section of `scripts/README.md`. Describe `chitty serve` in `docs/plan/cli.md` and the variable in `README.md`.

Out of scope: changing how the page looks or behaves (later `epic:plan-loop` tickets).

## Acceptance Criteria

- [x] Regression tests: the moved page tests in `tests/test_planning.py` pass.
- [x] New test `tests/test_planning.py::test_serve_port`, a property test with Hypothesis calling `serve_port` with generated mappings: no `CHITTY_SERVE_PORT` gives `0`; ASCII digit strings from 0 to 65535 give that number; any other text fails with an error naming `CHITTY_SERVE_PORT`.

## Plan

Move the page implementation and existing tests into Chitty, wire a thin serve command and validate the port with a property test, then update documentation and run checks.

## Notes

### 2026-12-05T10:27:28Z open-ebony-marten

Reviewed: Planning page migration and port validation verified.
1: pass - `.venv/bin/pytest -q tests/test_planning.py -k 'test_page_ or test_record_text_is_rendered_as_markdown or test_edit_arguments or test_answers_from_form or test_serve_port'` passed all 7 tests.
2: pass - The property test passed; in a temporary merge-base worktree, replacing port validation with the old PLAN_LOOP_PORT behavior made `pytest -q tests/test_planning.py::test_serve_port` fail for CHITTY_SERVE_PORT values `1` and empty string.

## Summary

Moved the planning page into chitty serve, retained the page regression tests, and added property coverage for CHITTY_SERVE_PORT. Verified make check and make test (1640 passed).

## History

- 2026-12-05T08:47:08Z witty-silver-jay → planning
- 2026-12-05T08:47:51Z witty-silver-jay: changed dependencies
- 2026-12-05T08:48:47Z witty-silver-jay planning → cold-read
- 2026-12-05T08:52:37Z witty-silver-jay: changed dependencies, description, acceptance criteria
- 2026-12-05T08:52:37Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:16Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:22Z witty-silver-jay: changed description
- 2026-12-05T08:56:04Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:07Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-QA65N7
- 2026-12-05T09:58:43Z witty-silver-jay: changed priority
- 2026-12-05T10:16:12Z golden-fawn-lapwing todo → doing
- 2026-12-05T10:18:22Z golden-fawn-lapwing: wrote the plan
- 2026-12-05T10:21:42Z golden-fawn-lapwing: changed summary
- 2026-12-05T10:23:34Z golden-fawn-lapwing: changed owner
- 2026-12-05T10:23:34Z golden-fawn-lapwing doing → review
- 2026-12-05T10:27:28Z open-ebony-marten: changed notes; ticked acceptance criteria
- 2026-12-05T10:27:28Z open-ebony-marten review → done
