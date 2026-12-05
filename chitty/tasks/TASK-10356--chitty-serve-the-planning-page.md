---
title: "`chitty serve`: the planning page"
status: todo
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

- [ ] Regression tests: the moved page tests in `tests/test_planning.py` pass.
- [ ] New test `tests/test_planning.py::test_serve_port`, a property test with Hypothesis calling `serve_port` with generated mappings: no `CHITTY_SERVE_PORT` gives `0`; ASCII digit strings from 0 to 65535 give that number; any other text fails with an error naming `CHITTY_SERVE_PORT`.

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
