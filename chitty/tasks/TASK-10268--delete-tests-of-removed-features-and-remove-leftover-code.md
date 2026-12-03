---
title: Delete tests of removed features and remove leftover code
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

A test audit (2026-12-03) found tests that exercise features Chitty no longer has. Delete them, and check `src/chitty/` for leftover code, docs or config behind each one.

- `tests/test_review_trailers.py::test_skip_current_version_bypasses_gate` and `::test_review_to_done_does_not_gate` (the second has no assertion): the review trailer gate no longer exists. Check whether anything else in the file, or in `src/chitty/`, still refers to the gate.
- `tests/test_mcp.py::test_parent_removed_from_tool_schemas`: `parent` is gone from `mcp.py`.
- `tests/test_cli.py::test_init_rejects_removed_prefix_option` and the `--parent` loop in `::test_parent_options_removed_and_show_hides_children`: these only show that Click rejects unknown options.
- `tests/test_show_authoritative_children.py`: leftovers from the removed children feature. Its `children` assertions cannot fail. Drop them and the child fixtures, keep whatever real behaviour remains, and rename the file to match.
- `tests/test_retro.py` (2 tests): nothing runs `scripts/retro.py` automatically. Decide with the person whether retros still use the script; if not, delete the script and its tests.

Worker trials are handled separately by "Remove worker trials: scripts, docs and test" (TASK-10266).

## History

- 2026-12-03T10:27:54Z zesty-jade-newt → to-plan
- 2026-12-03T20:28:33Z plan-loop: changed owner
- 2026-12-03T20:28:33Z plan-loop to-plan → planning
