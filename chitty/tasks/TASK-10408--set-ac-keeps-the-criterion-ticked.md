---
title: '`--set-ac` keeps the criterion ticked'
status: done
labels:
  - needs-minor
created: 2026-12-07
moved_from: TASK-MFRGXZ
---

## Description

`chitty edit <ID> --set-ac N <text>` (and `--set-ac-file`) rewrites criterion N as an unticked `- [ ]` line, even when it was ticked. Fixing the wording or backticks of a `done` ticket therefore quietly unticks its reviewed criteria (`TASK-374`, 2026-12-06; caught only by a cold reader). `TASK-512` left this as a separate decision. Decision (planner, 2026-12-07): replacing a criterion's text keeps its ticked state. Combine with `--uncheck N` to untick it on purpose; `--set-ac` with `--check` or `--uncheck` on the same item already works (`TASK-10247`).

In `Task.with_criteria` in `src/chitty/model.py`, a replacement keeps the item's checked state and marker character (`[ ]`, `[x]` or `[X]`), as `Task.with_criterion_text` does: the replacement line now built as `- [ ] ...` keeps the original bracket character. `--check`/`--uncheck` on the same item still apply after it. MCP `edit` passes `set_ac` through the same path, so it changes too. Update its docstring, and the `--set-ac` sentence in `docs/plan/task-file.md` ("replaces it in place unticked (or ticked with `--check` in the same edit)"). Labelled `needs-minor`: a reworded criterion no longer has to be ticked again.

Out of scope: `--set-ac` in `review`, which stays refused.

## Acceptance Criteria

- [x] Extend the Hypothesis property `tests/test_model.py::TestCriteriaEdits::test_set_and_tick_same_criterion` with a third case, no `--check` and no `--uncheck`: the replaced item has the new text and the same checked state as before, and every other item is unchanged. Fails today because a ticked item comes back unticked.
- [x] Existing tests that expect unticking change to expect the kept state, reading `(checked, text)` from `show` JSON: rename `tests/test_cli.py::test_edit_sets_criterion_in_place_and_unticks_it` to `test_edit_sets_criterion_in_place_and_keeps_tick` and `tests/test_mcp.py::test_edit_replaces_criterion_in_place_and_unticks_it` to `test_edit_replaces_criterion_in_place_and_keeps_tick`, both expecting `(True, "Reworded")`, and in the CLI test add a second edit with `--set-ac 2` and `--uncheck 2` that leaves it unticked; `tests/test_criteria_line_breaks.py::test_replacement_round_trip` expects the source item's checked state instead of `False`.

## Plan

Extend the existing model property and CLI, MCP, and round-trip tests to cover preserving checked state and explicit unticking; confirm they fail before changing the model. Preserve the original marker on replacement, update the MCP and design documentation, then run checks and tests.

## Notes

### 2026-12-07T21:40:22Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-08T00:56:45Z plucky-khaki-dormouse

Before the fix, all four updated tests failed on checked criteria becoming unchecked; the marker test also failed for both x and X. After the fix, make check and make test passed (1801 tests, 759 subtests).

### 2026-12-08T01:25:55Z intrepid-ginger-badger

Reviewed: Focused tests and make check pass. Full make test did not finish within 360 seconds (reached 85%); a serial run also timed out. No failures were reported before either timeout.
1: pass - TestCriteriaEdits passes on the branch; on the merge base with the updated test, pytest failed with ('0', False) != ('0', True).
2: pass - The updated CLI, MCP and round-trip tests pass on the branch; on the merge base with those tests, pytest failed all three because checked replacements became unchecked. The CLI test also verifies explicit unchecking.

## Summary

Criterion replacement preserves the original checkbox marker, while explicit check and uncheck still apply. Updated CLI, MCP, property, round-trip and marker tests and the task-file design.

## History

- 2026-12-07T21:40:22Z kind-ochre-toad → backlog
- 2026-12-07T21:40:22Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-MFRGXZ
- 2026-12-07T22:33:21Z kind-ochre-toad backlog → planning
- 2026-12-07T22:33:25Z kind-ochre-toad: changed title, labels, description, acceptance criteria
- 2026-12-07T22:33:30Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:34:28Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:34:31Z kind-ochre-toad: changed description
- 2026-12-07T22:34:33Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:34:36Z kind-ochre-toad planning → todo
- 2026-12-08T00:40:58Z plucky-khaki-dormouse todo → doing
- 2026-12-08T00:44:59Z plucky-khaki-dormouse: wrote the plan
- 2026-12-08T00:56:45Z plucky-khaki-dormouse: changed owner, notes, summary
- 2026-12-08T00:56:45Z plucky-khaki-dormouse doing → review
- 2026-12-08T01:25:55Z intrepid-ginger-badger: changed notes; ticked acceptance criteria
- 2026-12-08T01:25:55Z intrepid-ginger-badger review → done
