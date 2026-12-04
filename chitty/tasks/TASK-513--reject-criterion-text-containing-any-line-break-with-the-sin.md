---
title: Reject criterion text containing any line break, with the single-line error
status: done
labels:
  - bug
  - epic:TASK-376
created: 2026-11-21
---

## Description

Found 2026-11-21 in a cold read. `_criterion_text` in `src/chitty/model.py` rejects only `\n`, but `parse` splits lines with `str.splitlines`, which also breaks at `\x0b`, `\x0c`, `\x1c`, `\x1d`, `\x1e`, `\x85`, `\u2028` and `\u2029` (and `\r`). So `with_criteria(add=("a\x0cb",), ...)` gets past validation, and the re-parse in `_rebuild` raises a misleading \`'

## Acceptance Criteria

- [x] Each of the ten line-break characters in a new criterion raises `TaskError("acceptance criterion must be a single line")`; every case but `\n` fails before the change (recorded in a note)
- [x] `make check` passes

## Plan

Add a regression test for all ten splitlines separators in new criteria, verify the nine previously incorrect errors, then validate line breaks before trimming criterion text and run the required checks.

## Notes

Planner 2026-11-21: the last two characters are U+2028 and U+2029, written here as the escapes `\u2028` and `\u2029` (an earlier version held the raw characters by mistake). Fails-before check, probed: `\n` already gives the single-line error; the other nine, including `\r`, give a different message today. Out of scope, same bug class: `_check_single_line` and `render_scalar` in `src/chitty/model.py` also check only `\n`.

Before the fix, the new regression test failed for nine separators with the wrong error; LF passed. CR reported unsupported line endings, and the other eight reported an invalid acceptance-criteria item.

Reviewed:
1: pass - The regression test passes for all ten separators; running it with the main-branch `_criterion_text` substituted produced nine failures and zero errors, with LF passing. The earlier note records the same before-fix results.
2: pass - `make check` completed with 972 tests and OK; ruff and pyright passed.

## Summary

Criterion validation now rejects every splitlines separator before trimming. The regression test failed for nine separators before the fix and passes afterward. make check passed (972 tests). Related single-line validators remain out of scope.

## History

- 2026-11-21T14:34:08Z sunny-ebony-kestrel → cold-read
- 2026-11-21T14:34:11Z sunny-ebony-kestrel: changed acceptance criteria
- 2026-11-21T14:36:10Z sunny-ebony-kestrel: changed description, notes
- 2026-11-21T14:36:10Z sunny-ebony-kestrel cold-read → todo
- 2026-11-21T15:24:28Z upbeat-fawn-lapwing todo → doing
- 2026-11-21T15:26:51Z upbeat-fawn-lapwing: wrote the plan
- 2026-11-21T15:27:03Z upbeat-fawn-lapwing: changed notes
- 2026-11-21T15:29:12Z upbeat-fawn-lapwing: changed summary
- 2026-11-21T15:29:13Z upbeat-fawn-lapwing doing → review
- 2026-11-21T15:32:32Z quick-ochre-jay: changed notes; ticked acceptance criteria
- 2026-11-21T15:32:32Z quick-ochre-jay review → done
