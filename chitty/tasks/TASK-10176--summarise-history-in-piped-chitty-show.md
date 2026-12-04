---
title: Summarise History in piped `chitty show`
status: done
labels:
  - cli
  - epic:TASK-10150
  - needs-minor
priority: medium
created: 2026-12-01
moved_from: TASK-H93BJC
---

## Description

`chitty show` prints the whole `## History` section, which grows by a line on every edit and status change. Agents start most steps with `chitty show <ID>` and almost never need History: no guide asks them to read it. In this repository History is about 18% of all ticket text, and in circuitry `chitty show CIRCUIT-106` printed 18,415 bytes, mostly Notes and History, which capped tool output cut in the middle.

When stdout is not a terminal, replace the History entries with one summary line, so agents get it without any guide change:

```
## History

12 entries; last: 2026-12-01T16:53:05Z plan-loop to-plan → planning. `chitty show TASK-10174 --history` prints all.
```

- Every History entry is a line starting `- ` (status changes, date-only legacy changes such as `- 2026-10-20 → backlog`, and events such as `- <ts> <actor>: changed notes`; see `model.py`). The count is the number of entries; `last:` is the last entry without its leading `- `, whatever its shape.
- A ticket without a History section has none in the output, as now. The parser rejects an empty History section, so there is always at least one entry.
- New flag `--history` prints the full section whatever stdout is.
- Terminal output, every other section (Notes in full), the trailing `worked on:`, `running:` and `dependencies:` lines, and `--json` are unchanged.

This matches TASK-10174, which makes piped `chitty list` plain; both switch on whether stdout is a terminal (`_terminal_columns()` in `src/chitty/cli.py` returns `None` when it is not; tests patch that function, since `CliRunner` replaces `sys.stdout`). Neither depends on the other.

Give `_format` in `src/chitty/cli.py` a required keyword parameter, `full_history`, so tests can call it directly. Its other caller, `tests/test_property_provisional.py`, passes `full_history=True`. `tests/test_property_provisional.py` already shows how to build a `StoredTask` in memory for `_format`.

Out of scope: shortening Notes (TASK-69 handles note bloat at the source) and terminal output.

## Acceptance Criteria

- [x] Property test `tests/test_show_history.py::TestShowHistory::test_summary_replaces_only_history` (Hypothesis): for tickets with generated sections and one or more History entries of all three shapes, `_format(stored, full_history=False)` equals `_format(stored, full_history=True)` with only the History entries replaced by the summary line, whose count and `last:` text match the entries.
- [x] `tests/test_show_history.py::TestShowHistory::test_piped_show_summarises_history_unless_asked`: through `CliRunner`, `chitty show <ID>` prints the summary line and `chitty show <ID> --history` prints every History entry.
- [x] Regression test: `tests/test_cli.py::TestAddShowList::test_add_and_show` passes.

## Plan

Add a history-aware formatting option and select it from terminal detection or --history; cover generated section preservation and CLI modes, then run formatting and checks.

## Notes

### 2026-12-01T22:53:30Z brisk-umber-zander

Reviewed: Implementation and complete diff inspected; make check passed (1530 tests).
1: pass - test_summary_replaces_only_history passes in make check; running it on merge-base with the new test fails with TypeError: \_format() got an unexpected keyword argument 'full_history'.
2: pass - test_piped_show_summarises_history_unless_asked passes in make check; running it on merge-base with the new test fails with No such option '--history'.
3: pass - regression test test_add_and_show passes in make check.

## Summary

Piped show summarises History; --history and terminal output retain it in full. Added property and CLI coverage, including absent History. Both new acceptance tests fail against the original CLI and pass with the change; make check passes (1530 tests).

## History

- 2026-12-01T18:21:29Z plan-loop → planning
- 2026-12-01T18:21:52Z plan-loop planning → cold-read
- 2026-12-01T18:22:45Z plan-loop: changed description, acceptance criteria
- 2026-12-01T18:23:06Z plan-loop: changed description
- 2026-12-01T18:23:15Z plan-loop cold-read → to-approve
- 2026-12-01T18:23:36Z plan-loop: renumbered from TASK-H93BJC
- 2026-12-01T20:03:15Z human: changed owner
- 2026-12-01T20:03:15Z human to-approve → todo
- 2026-12-01T22:33:56Z friendly-violet-toad todo → doing
- 2026-12-01T22:36:23Z friendly-violet-toad: wrote the plan
- 2026-12-01T22:44:06Z friendly-violet-toad: changed summary; ticked acceptance criteria
- 2026-12-01T22:46:27Z friendly-violet-toad doing → review
- 2026-12-01T22:53:30Z brisk-umber-zander: changed notes
- 2026-12-01T22:53:30Z brisk-umber-zander review → done
