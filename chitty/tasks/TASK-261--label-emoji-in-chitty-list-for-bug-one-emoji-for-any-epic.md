---
title: "Label emoji in `chitty list`: 🐞 for bug, one emoji for any epic"
status: planning
labels:
  - quick-win
owner: plan-loop
created: 2026-11-11
---

## Description

`chitty list` prints labels as text, which takes most of an 80-column row and leaves titles a few characters long (for example `TASK-595` shows as `Flaky t…  [epic:TASK-10152,guide,untestable]`). Some labels also mean nothing to a person reading the list: `epic:TASK-10153` names a ticket number nobody remembers.

Decided by the person, 2026-11-30:
- Show common labels as an emoji instead of text, for example `🐞` for `bug`.
- Show any `epic:<ID>` label as one emoji meaning "part of a group", not the ID.
- Human output only: `--json` and `chitty show` keep the full labels.

Labels are shown in `src/chitty/cli.py` (`label_text`); status glyphs are `STATUS_GLYPHS` in `src/chitty/model.py`, and wide-glyph rules come from `TASK-576`. To settle when planning: which labels get an emoji, and whether the map is fixed in `model.py` or set in `chitty.toml`.

## History

- 2026-11-11T10:37:05Z vivid-yellowhammer → backlog
- 2026-11-30T20:31:24Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:20Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T22:24:19Z sunny-bronze-yellowhammer: replaced notes; changed title, description
- 2026-12-01T16:40:29Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:00:13Z plan-loop: changed owner
- 2026-12-01T22:00:13Z plan-loop to-plan → planning
