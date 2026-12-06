---
title: Refuse broken code spans in ticket writes
status: done
depends_on:
  - TASK-10347
  - TASK-10346
created: 2026-12-04
moved_from: TASK-ZG92DJ
---

## Description

Once existing tickets are clean, broken backticks should be refused when text is written, not just warned about, so a mistake is caught by whoever made it.

In `src/chitty/check.py`, report the `code_span_problems` findings (added by `TASK-10347`) with severity `error` instead of `warning`. Writes already refuse task files with `error` problems wherever they are validated: in `_commit` in `src/chitty/store.py`, when `autocommit` or `autoformat` is set, or on a checked status move. That covers this repository and every repository using the runner, through `chitty add`, `chitty edit`, `chitty note` and MCP alike. `chitty check` also exits non-zero. Validating writes in repositories with neither setting is out of scope.

Depends on `TASK-10346`, which fixes existing tickets; until then `chitty check` would fail on them.

## Acceptance Criteria

- [ ] Update `tests/test_check.py::test_warns_for_broken_code_spans` (from `TASK-10347`) to expect severity `error`.
- [ ] New test `tests/test_cli.py::test_edit_refuses_broken_code_spans` with the `cli` fixture (which sets `autocommit = true`): `chitty edit <ID> --description-file -` with one of the Description examples from `TASK-10347` exits non-zero with "cannot finalize task write", and the ticket file is unchanged.

## Plan

Change code span findings to errors, update the checker test, and add a CLI regression test proving failed edits leave the ticket unchanged. Run the regression before and after the fix, then format and check.

## Notes

### 2026-12-06T15:56:51Z honest-teal-wren

Decided: the cli fixture does not enable autocommit -> enable it and initialize Git in the regression test, because validation requires it. The regression failed before the severity change with exit code 0, and passed afterward.

### 2026-12-06T16:04:39Z jolly-ginger-vole

Reviewed: Both criteria pass; make check passes.
1: pass - test_errors_for_broken_code_spans passes; with the test applied to the merge base it fails because severity is warning, not error.
2: pass - test_edit_refuses_broken_code_spans passes and checks the unchanged file; with the test applied to the merge base it fails because the edit exits 0.

## Summary

Broken code spans are errors, so validated writes reject them. The CLI regression failed before the change and passes afterward; make check and make test pass.

## History

- 2026-12-04T22:20:41Z sunny-fawn-kestrel → planning
- 2026-12-04T22:20:47Z sunny-fawn-kestrel: changed dependencies, description
- 2026-12-04T22:21:09Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:22:06Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T22:22:06Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T22:22:08Z sunny-fawn-kestrel planning → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-ZG92DJ
- 2026-12-06T15:53:12Z honest-teal-wren todo → doing
- 2026-12-06T15:55:27Z honest-teal-wren: wrote the plan
- 2026-12-06T15:56:51Z honest-teal-wren: changed notes
- 2026-12-06T15:58:53Z honest-teal-wren: changed summary
- 2026-12-06T16:00:53Z honest-teal-wren: changed owner
- 2026-12-06T16:00:53Z honest-teal-wren doing → review
- 2026-12-06T16:04:39Z jolly-ginger-vole: changed notes
- 2026-12-06T16:04:39Z jolly-ginger-vole review → done
