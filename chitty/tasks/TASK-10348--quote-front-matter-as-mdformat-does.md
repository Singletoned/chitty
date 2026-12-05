---
title: Quote front matter as mdformat does
status: done
created: 2026-12-04
moved_from: TASK-PTWKEK
---

## Description

This repository formats every ticket with mdformat (options in `.mdformat.toml`: `number = true`; plugins `mdformat-frontmatter`, `mdformat-gfm`). Chitty renders some front-matter values differently from mdformat: it writes `title: "Land with slow tests: set ..."` in double quotes, and mdformat's front-matter plugin rewrites it in single quotes. So every Chitty write of such a ticket is followed by a formatter change, and a repository without `autoformat` drifts.

Change `render_scalar` in `src/chitty/model.py` so that every value it renders is left unchanged by mdformat, while still reading back to the same value. A rule checked against mdformat 0.7.22 on 2026-12-04: single-quote a value that needs quoting when it contains no `'`, no backslash and no control character; otherwise keep the current double-quoted form. Let the property below confirm it, including values with both quote characters.

`tests/test_formatters.py::test_tool_output_is_unchanged` runs mdformat without `--number`; make it pass `--number`, to match `.mdformat.toml`.

Out of scope: prettier, which rewrites single-quoted values back to double quotes, so no rule satisfies both; this repository formats with mdformat, and taidy is asked to switch too. `test_tool_output_is_unchanged` keeps passing because `sample()` needs no quoting. Markdown body formatting is also out of scope.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_formatters.py::test_mdformat_leaves_generated_tickets_unchanged`: over generated tickets (titles, labels and other front-matter values drawn from text that needs YAML quoting, including `:`, `#`, both quote characters and leading `-`, plus several criteria), `mdformat.text(task.render(), options={"number": True}, extensions={"frontmatter"})` returns the rendered text unchanged. Call mdformat in-process, not as a subprocess.
- [x] Update the quoting expectations in `tests/test_model.py` (the `render_scalar` cases near line 325) to the new rule. Regression tests: `tests/test_formatters.py::test_tool_output_is_unchanged` passes.

## Plan

Add a generated-ticket mdformat stability property and confirm it fails, then align scalar quoting and unit expectations with mdformat; run formatting, checks and tests.

## Notes

### 2026-12-05T08:56:15Z upbeat-indigo-zander

The new mdformat property failed before the fix: labels such as #tag were rewritten from double to single quotes. The first full test run also exposed two existing double-quote expectations, now updated.

### 2026-12-05T09:15:54Z zesty-coral-urchin

Reviewed: Generated tickets and scalar quoting match mdformat; full checks pass.
1: pass - make test passes; applying the formatter test to the merge base and running PYTHONPATH="$tmp/src" python -m pytest -q tests/test_formatters.py::test_mdformat_leaves_generated_tickets_unchanged failed because mdformat changed "#tag" to single quotes.
2: pass - make test passes, including the formatter regression; the updated test_model.py::test_quoting fails on the merge base (double versus single quotes for padded text). make check passes.

## Summary

Aligned scalar quoting with mdformat, added generated-ticket stability and round-trip coverage, and updated formatter options and expectations. make check and make test pass; the new property failed before the fix.

## History

- 2026-12-04T22:20:56Z sunny-fawn-kestrel → planning
- 2026-12-04T22:21:03Z sunny-fawn-kestrel: changed description
- 2026-12-04T22:21:11Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:22:17Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T22:22:17Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T22:22:19Z sunny-fawn-kestrel planning → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-PTWKEK
- 2026-12-05T08:51:06Z upbeat-indigo-zander todo → doing
- 2026-12-05T08:53:19Z upbeat-indigo-zander: wrote the plan
- 2026-12-05T08:56:15Z upbeat-indigo-zander: changed notes
- 2026-12-05T08:58:16Z upbeat-indigo-zander: changed summary
- 2026-12-05T09:00:47Z upbeat-indigo-zander: changed owner
- 2026-12-05T09:00:47Z upbeat-indigo-zander doing → review
- 2026-12-05T09:15:54Z zesty-coral-urchin: changed notes; ticked acceptance criteria
- 2026-12-05T09:15:54Z zesty-coral-urchin review → done
