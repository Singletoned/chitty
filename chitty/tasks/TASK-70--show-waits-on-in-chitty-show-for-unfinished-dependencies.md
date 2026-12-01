---
title: Show `🔗 waits on` in `chitty show` for unfinished dependencies
status: done
priority: first
created: 2026-11-01
---

## Description

`chitty list` marks a ticket whose dependencies are not finished with `🔗 waits on TASK-…` (or `💔 …` when a dependency reference is broken). `chitty show` does not, so a person or agent looking at one ticket cannot see that it is waiting. Add the same marker to `show`.

The text must come from the same code as `list`: `dependency_marker` in `src/chitty/selection.py`, fed by `_selection_facts(repo, stored, locked=False, dependencies=True)` in `src/chitty/store.py`, as `list_marker` already does. Add a public `dependency_reason(repo, stored) -> str | None` in `src/chitty/store.py` that returns that marker, and use it in both front ends:

- CLI `show` (`show` in `src/chitty/cli.py`): when the marker is not `None`, append it as its own line after the whole formatted output, beside the existing `worked on:` and `running:` lines, prefixed `dependencies: ` (for example `dependencies: 🔗 waits on TASK-82`).
- `show --json` in the CLI and the MCP `show` tool (`src/chitty/mcp.py`): add a `dependency_marker` field holding the same text or `null`, beside the existing `running` field. Do not add it to `StoredTask.as_dict`, which `add` and `edit` also use.

Show the line for any status whenever the marker is not `None`; done and archived tickets get none. `list` may show a different reason first (owner, running); `show` still shows the wait. A dependency counts as finished when it is done or archived on `main`, as `chitty next` judges it (`_dependency_is_done`); with no `main` branch it falls back to the working copy, which is expected and is what the tests use.

Out of scope: removing finished tickets from `depends_on`, refusing them in `add` or `edit`, and `check` or `fix` warnings about them (decided with the person, 2026-12-01: the marker already ignores finished dependencies, so a stale entry is harmless). No new `queued` word or field. `chitty list` output is unchanged.

No property test: this wires an existing pure function, already covered by `tests/test_property_next.py::TestPropertyNext::test_dependency_marker_matches_independent_expectation`, into one output; example tests cover the wiring.

## Acceptance Criteria

- [x] New test `tests/test_show_dependency_marker.py::TestShowDependencyMarker::test_show_prints_waits_on_line`: with `TASK-2` in `todo` depending on unfinished `TASK-1`, `chitty show TASK-2` prints `dependencies: 🔗 waits on TASK-1`; after `TASK-1` is `done`, the line is gone
- [x] New test `tests/test_show_dependency_marker.py::TestShowDependencyMarker::test_show_json_and_mcp_include_dependency_marker`: `chitty show TASK-2 --json` and the MCP `show` tool both return `dependency_marker` equal to `🔗 waits on TASK-1`
- [x] New test `tests/test_show_dependency_marker.py::TestShowDependencyMarker::test_show_json_marker_null_without_dependencies`: `chitty show TASK-1 --json` returns `dependency_marker: null`

## Plan

Add focused CLI and MCP show tests and verify they fail first, then expose the existing dependency marker through the store and both show front ends. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-01T15:20:49Z honest-ochre-falcon

Before the fix, the three focused tests failed: the text line and JSON field were missing. The MCP assertion is reached after the CLI assertion.

### 2026-12-01T15:23:28Z honest-ochre-falcon

Full check exposed two existing tests comparing show output with add or renumber output; updated them to account for the show-only field.

### 2026-12-01T15:33:01Z jolly-jade-falcon

Reviewed: Complete diff inspected; make check passed (1494 tests). In a temporary merge-base worktree, copied the new test file and ran pytest with PYTHONPATH pointing at the base src: all three acceptance tests failed without the implementation.
1: pass - test_show_prints_waits_on_line passes; on the base it failed with the dependencies line missing.
2: pass - test_show_json_and_mcp_include_dependency_marker passes for both front ends; on the base it failed with KeyError: dependency_marker.
3: pass - test_show_json_marker_null_without_dependencies passes; on the base it failed with KeyError: dependency_marker.

## Summary

CLI and MCP show now expose the existing dependency marker; focused tests cover unfinished, completed, missing and broken dependencies and selection-independent display. All three acceptance tests failed before the fix and pass afterwards; make check passes.

## History

- 2026-11-01 → backlog
- 2026-11-01 backlog → todo
- 2026-11-01 todo → backlog
- 2026-11-08T14:56:01Z eager-puffin: changed notes
- 2026-11-11T10:18:44Z vivid-yellowhammer: changed notes
- 2026-11-11T10:36:44Z vivid-yellowhammer: changed notes
- 2026-11-19T21:56:39Z sunny-white-dormouse: changed notes
- 2026-11-30T21:38:20Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:01Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:21:15Z plan-loop: changed owner
- 2026-12-01T14:21:15Z plan-loop to-plan → planning
- 2026-12-01T14:27:19Z plan-loop: replaced notes; changed title, description
- 2026-12-01T14:27:30Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-01T14:27:30Z plan-loop planning → cold-read
- 2026-12-01T14:28:22Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:28:22Z plan-loop cold-read → planning
- 2026-12-01T14:28:24Z plan-loop planning → to-approve
- 2026-12-01T14:51:48Z human: changed owner
- 2026-12-01T14:51:48Z human to-approve → todo
- 2026-12-01T15:18:01Z honest-ochre-falcon todo → doing
- 2026-12-01T15:20:12Z honest-ochre-falcon: wrote the plan
- 2026-12-01T15:20:49Z honest-ochre-falcon: changed notes
- 2026-12-01T15:23:28Z honest-ochre-falcon: changed notes
- 2026-12-01T15:25:27Z honest-ochre-falcon: changed summary; ticked acceptance criteria
- 2026-12-01T15:27:25Z honest-ochre-falcon doing → review
- 2026-12-01T15:33:01Z jolly-jade-falcon: changed notes
- 2026-12-01T15:33:01Z jolly-jade-falcon review → done
