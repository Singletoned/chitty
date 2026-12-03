---
title: Delete tests of removed features
status: todo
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

- [ ] `git grep -nE 'test_skip_current_version_bypasses_gate|test_review_to_done_does_not_gate|test_parent_removed_from_tool_schemas|test_init_rejects_removed_prefix_option|test_parent_options_removed_and_show_hides_children' -- tests` prints nothing.
- [ ] Regression tests: `.venv/bin/pytest tests/test_review_trailers.py tests/test_mcp.py tests/test_cli.py` passes, and so does `make check`.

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
