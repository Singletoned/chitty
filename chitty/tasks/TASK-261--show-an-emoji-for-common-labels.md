---
title: Show an emoji for common labels
status: backlog
labels:
  - quick-win
created: 2026-11-11
---

## Description

- `chitty list` prints labels as text, for example `[bug]`. Show an emoji for common ones, such as `bug` and `needs-discussion`, as statuses and priorities already have.
- Labels are shown in `src/chitty/cli.py` (`label_text`); status glyphs are `STATUS_GLYPHS` in `src/chitty/model.py`.
- Open: a fixed map in `model.py`, or one set in `chitty.toml`; and which labels get one.

## Notes

The person, 2026-11-30: worth doing to save width, for example `🐞` instead of `[bug]`.

## History

- 2026-11-11T10:37:05Z vivid-yellowhammer → backlog
- 2026-11-30T20:31:24Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:20Z sunny-bronze-yellowhammer: changed notes
