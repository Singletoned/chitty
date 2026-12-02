---
title: Label emoji in `chitty list`, and 🙋 only as a label
status: done
labels:
  - quick-win
created: 2026-11-11
---

## Description

`chitty list` prints labels as text, which can leave titles a few characters long. An `epic:<ID>` label names a ticket number nobody remembers.

Decided by the person, 2026-11-30 and 2026-12-01: show common labels as an emoji, any `epic:<ID>` label as one emoji meaning "part of a group", and show "untestable" only through its label, not in the marker column.

Change:

- In `src/chitty/model.py`, beside `STATUS_GLYPHS`, add `EPIC_GLYPH = "🧩"`, this map, and a pure function `label_summary(labels: list[str]) -> str`:

      LABEL_GLYPHS = {
          "bug": "🐞",
          "untestable": "🙋",
          "needs-minor": "📣",
          "blocks-release": "🛑",
          "parent": "👑",
          "quick-win": "⚡",
          "guide": "📖",
          "needs-discussion": "💬",
          "question": "❓",
      }

  `label_summary` returns the glyphs for the labels present, in `LABEL_GLYPHS` order, then `EPIC_GLYPH` if any label starts with `epic:` (once however many there are), with no separator; then a space if both parts are present; then the remaining labels sorted in `[a,b]`. For example `["guide", "epic:TASK-1", "bug", "epic:TASK-2", "cli"]` gives `🐞📖🧩 [cli]`, `["bug"]` gives `🐞`, `["cli"]` gives `[cli]`, `[]` gives `""`.
- In `list_` in `src/chitty/cli.py`, build `label_text` as `"  " + label_summary(fm.labels)` when the ticket has labels, instead of the `[...]` join. Title shortening already measures `label_text` with `_columns`.
- In `skip_reason` in `src/chitty/selection.py`, drop the special case for owner `untestable`: such a ticket gets `👤 untestable` like any other owner. Remove `UNTESTABLE_GLYPH`. `UNTESTABLE_OWNER` stays; other code uses it.
- Tests that change: `tests/test_list_glyphs.py::TestListGlyphs::test_glyphs_are_single_wide_characters` checks `LABEL_GLYPHS` values and `EPIC_GLYPH` instead of `UNTESTABLE_GLYPH` (all are East Asian Width `W`, as `TASK-576` requires); `tests/test_property_next.py::TestPropertyNext::test_untestable_marker_only_replaces_owned_skip_reason` drops its `🙋 untestable` exception and is renamed `test_untestable_owner_is_owned_skip_reason`.
- Remove `🙋` from the marker lists in `README.md` (around line 98), `docs/plan/cli.md` (skip column and JSON `skipped`) and `docs/plan/next-action-and-runner.md`. In `docs/plan/cli.md`, add one sub-bullet under `Rows:` saying labels in `LABEL_GLYPHS` and `epic:` labels show as glyphs. If `TASK-10180` lands first, remove any `🙋` it adds too.

The map is fixed in `model.py`, not set in `chitty.toml`: nobody has asked for per-project glyphs.

Out of scope: `--json` and `chitty show` keep full labels. So does the plain piped format from `TASK-10174`. Grouping by epic is `TASK-10163`.

## Acceptance Criteria

- [ ] Property test `tests/test_list_glyphs.py::TestLabelSummary::test_label_summary` (Hypothesis): for any list of distinct labels drawn from the `LABEL_GLYPHS` keys, labels starting with `epic:`, and other label text that is not a key and does not start with `epic:`, `label_summary` contains each mapped glyph exactly once if its label is present and otherwise not at all, `🧩` exactly once if any label starts with `epic:` and otherwise not at all, no mapped or `epic:` label as text, and every other label exactly once, sorted, inside one `[...]`. An empty list gives `""`.
- [ ] `tests/test_list_glyphs.py::TestListAlignment::test_list_shows_label_glyphs`: add a ticket with labels `bug`, `epic:TASK-1`, `epic:TASK-2` and `cli`; with `chitty.cli._terminal_columns` patched to return 80, which selects the terminal table (as in `tests/test_list_terminal_width.py::TestListTerminalWidth::test_list_fits_terminal`), its `chitty list` line ends with `🐞🧩 [cli]`. As a regression check, `chitty list --json` still gives all four labels.
- [ ] `tests/test_list_untestable.py::TestListUntestable::test_untestable_owner_has_distinct_marker_without_shifting_titles`, renamed `test_untestable_owner_shows_owned_marker`: a ticket owned by `untestable` with no labels shows `👤` and no `🙋` in `chitty list`, and its title lines up with a ticket owned by `alice`.

## Plan

Add and property-test deterministic label summaries, integrate them into terminal lists, replace the untestable owner marker with the normal owned marker, and update the affected documentation and regression tests. Run formatting and checks before committing and handing off for review.

## Notes

### 2026-12-02T00:21:45Z upbeat-indigo-raven

The owner-marker regression test failed before the fix: the untestable owner displayed 🙋 instead of 👤.

### 2026-12-02T00:32:39Z mellow-yellow-toad

Reviewed: complete diff inspected; make check passed (1542 tests).
1: pass - TestLabelSummary passes; in a temporary merge-base worktree the test could not import the missing baseline symbols, and with the new model fault-injected to omit glyphs, pytest failed for labels=['bug'] ('' != '🐞').
2: pass - TestListAlignment::test_list_shows_label_glyphs passes, including JSON; with the new test and model applied to the merge base, pytest failed at the expected line-ending assertion.
3: pass - TestListUntestable::test_untestable_owner_shows_owned_marker passes; on the merge base pytest failed because the line contained 🙋 rather than 👤.

## Summary

Terminal lists summarise common labels and epic membership with glyphs; other labels remain sorted text. Untestable owners use the normal owned marker. JSON and piped labels remain unchanged. Added property and list regression tests and updated marker documentation. make check passed; the owner-marker regression failed before the fix.

## History

- 2026-11-11T10:37:05Z vivid-yellowhammer → backlog
- 2026-11-30T20:31:24Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:20Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T22:24:19Z sunny-bronze-yellowhammer: replaced notes; changed title, description
- 2026-12-01T16:40:29Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:00:13Z plan-loop: changed owner
- 2026-12-01T22:00:13Z plan-loop to-plan → planning
- 2026-12-01T22:01:39Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T22:01:39Z plan-loop planning → cold-read
- 2026-12-01T22:02:20Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:02:20Z plan-loop cold-read → planning
- 2026-12-01T22:02:23Z plan-loop planning → to-approve
- 2026-12-01T22:09:40Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T22:09:40Z plan-loop to-approve → planning
- 2026-12-01T22:09:42Z plan-loop planning → cold-read
- 2026-12-01T22:09:49Z plan-loop: changed description
- 2026-12-01T22:09:49Z plan-loop cold-read → planning
- 2026-12-01T22:09:51Z plan-loop planning → cold-read
- 2026-12-01T22:10:44Z plan-loop: changed description
- 2026-12-01T22:10:44Z plan-loop cold-read → planning
- 2026-12-01T22:10:51Z plan-loop: changed description
- 2026-12-01T22:10:51Z plan-loop planning → cold-read
- 2026-12-01T22:10:54Z plan-loop cold-read → to-approve
- 2026-12-01T22:11:05Z plan-loop: changed description
- 2026-12-01T22:27:42Z human: changed owner
- 2026-12-01T22:27:42Z human to-approve → todo
- 2026-12-02T00:19:17Z upbeat-indigo-raven todo → doing
- 2026-12-02T00:21:28Z upbeat-indigo-raven: wrote the plan
- 2026-12-02T00:21:45Z upbeat-indigo-raven: changed notes
- 2026-12-02T00:24:53Z upbeat-indigo-raven: changed summary
- 2026-12-02T00:26:55Z upbeat-indigo-raven doing → review
- 2026-12-02T00:32:39Z mellow-yellow-toad: changed notes
- 2026-12-02T00:32:39Z mellow-yellow-toad review → done
