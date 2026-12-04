---
title: Delete tests of removed features
status: done
created: 2026-12-03
---

## Description

A test audit (2026-12-03) found tests of features Chitty no longer has. Delete them:

- `tests/test_review_trailers.py`: `test_skip_current_version_bypasses_gate` and `test_review_to_done_does_not_gate`. The review trailer gate no longer exists, and the second test has no assertion. Keep the rest of the file: `test_review_entry_does_not_require_trailer` fails if the gate comes back, and landing uses `commits_missing_trailer`. Remove any import this leaves unused.
- `tests/test_mcp.py`: `test_parent_removed_from_tool_schemas`.
- `tests/test_cli.py`: `test_init_rejects_removed_prefix_option` and all of `test_parent_options_removed_and_show_hides_children`. They check that Click rejects unknown options; the last `children:` check cannot fail.

No new tests or property: this only removes tests, and the criteria check the result.

Out of scope:

- `src/chitty/`, docs and config. Planning found no leftovers there: `skip_current_version`, the `parent` to `epic:` migration and its error, and the `parent` label glyph are all in use.
- `tests/test_show_authoritative_children.py` (`TASK-10309`) and `scripts/retro.py` (`TASK-10310`).

## Acceptance Criteria

- [x] `git grep -nE 'test_skip_current_version_bypasses_gate|test_review_to_done_does_not_gate|test_parent_removed_from_tool_schemas|test_init_rejects_removed_prefix_option|test_parent_options_removed_and_show_hides_children' -- tests` prints nothing.
- [x] Regression tests: `.venv/bin/pytest tests/test_review_trailers.py tests/test_mcp.py tests/test_cli.py` passes, and so does `make check`.

## Plan

Remove the five specified obsolete tests and any imports left unused, then format, run the requested regression tests and checks, and commit.

## Notes

### 2026-12-04T00:59:08Z zesty-zinc-urchin

Reviewed: Removed only the specified obsolete tests and unused import; retained the remaining trailer tests.
1: pass - git grep for all five specified test names under tests returned no matches.
2: pass - .venv/bin/pytest tests/test_review_trailers.py tests/test_mcp.py tests/test_cli.py: 164 passed; make check passed.

## Summary

Removed the five obsolete tests and the unused Edit import. The requested regression suite passed (164 tests), make check passed, and git grep found none of the removed test names.

## History

- 2026-12-03T10:27:54Z zesty-jade-newt → to-plan
- 2026-12-03T20:28:33Z plan-loop: changed owner
- 2026-12-03T20:28:33Z plan-loop to-plan → planning
- 2026-12-03T20:30:19Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T20:30:19Z plan-loop planning → cold-read
- 2026-12-03T21:23:30Z plan-loop: changed description, acceptance criteria
- 2026-12-03T21:23:30Z plan-loop cold-read → planning
- 2026-12-03T21:23:35Z plan-loop planning → to-approve
- 2026-12-03T22:48:58Z human: changed owner
- 2026-12-03T22:48:58Z human to-approve → todo
- 2026-12-04T00:51:49Z tidy-ebony-urchin todo → doing
- 2026-12-04T00:53:34Z tidy-ebony-urchin: wrote the plan
- 2026-12-04T00:54:20Z tidy-ebony-urchin: changed summary
- 2026-12-04T00:55:57Z tidy-ebony-urchin doing → review
- 2026-12-04T00:59:08Z zesty-zinc-urchin: changed notes; ticked acceptance criteria
- 2026-12-04T00:59:08Z zesty-zinc-urchin review → done
