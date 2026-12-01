---
title: "Label emoji in `chitty list`: 🐞 for bug, 🧩 for any epic"
status: to-approve
labels:
  - quick-win
owner: plan-loop
created: 2026-11-11
---

## Description

`chitty list` prints labels as text, which takes most of an 80-column row and leaves titles a few characters long (for example `Flaky t…  [epic:TASK-10152,guide,untestable]`). An `epic:<ID>` label names a ticket number nobody remembers.

Decided by the person, 2026-11-30: show common labels as an emoji, and any `epic:<ID>` label as one emoji meaning "part of a group".

Change:

- In `src/chitty/model.py`, beside `STATUS_GLYPHS`, add `LABEL_GLYPHS = {"bug": "🐞"}`, `EPIC_GLYPH = "🧩"` and a pure function `label_summary(labels: list[str]) -> str`. It returns the glyphs for the labels present (each at most once; a label is an epic label when it starts with `epic:`, and `🧩` appears once however many there are; glyphs in the order `LABEL_GLYPHS` then `EPIC_GLYPH`, with no separator), then a space if both parts are present, then the remaining labels sorted in `[a,b]`. For example `["guide", "epic:TASK-1", "bug", "epic:TASK-2"]` gives `🐞🧩 [guide]`, `["bug"]` gives `🐞`, `["guide"]` gives `[guide]`, `[]` gives `""`.
- In `list_` in `src/chitty/cli.py`, build `label_text` as `"  " + label_summary(fm.labels)` when the ticket has labels, instead of the `[...]` join. Title shortening already measures `label_text` with `_columns`, which counts wide emoji as two columns.
- Add `🐞` and `🧩` to the glyphs checked by `tests/test_list_glyphs.py::TestListGlyphs::test_glyphs_are_single_wide_characters` (both are East Asian Width `W`, as `TASK-576` requires).

Planner's choices (cheap to change later): only `bug` and `epic:` get a glyph for now, the two the person named; `bug` is also the most common label. The map is fixed in `model.py`, like `STATUS_GLYPHS`, not a `chitty.toml` setting: no one has asked for per-project glyphs.

Out of scope: `--json` and `chitty show` keep full labels. The plain piped format from `TASK-10174` keeps full labels too; it is for agents, who need the epic ID. Grouping by epic is `TASK-10163`.

## Acceptance Criteria

- [ ] Property test `tests/test_list_glyphs.py::TestLabelSummary::test_label_summary` (Hypothesis): for any list of distinct labels drawn from `bug`, labels starting with `epic:`, and other label text that does not start with `epic:`, `label_summary` contains `🐞` exactly once if `bug` is present and otherwise not at all, `🧩` exactly once if any label starts with `epic:` and otherwise not at all, no label that starts with `epic:`, and every other label exactly once, sorted, inside one `[...]`. An empty list gives `""`.
- [ ] `tests/test_list_glyphs.py::TestListAlignment::test_list_shows_label_glyphs`: add a ticket with labels `bug`, `epic:TASK-1`, `epic:TASK-2` and `guide`; with `chitty.cli._terminal_columns` patched to return 80, which selects the terminal table (as in `tests/test_list_terminal_width.py::TestListTerminalWidth::test_list_fits_terminal`), its `chitty list` line ends with `🐞🧩 [guide]`. As a regression check, `chitty list --json` still gives all four labels.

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
