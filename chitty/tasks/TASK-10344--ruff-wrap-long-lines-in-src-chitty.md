---
title: 'Ruff: wrap long lines in `src/chitty/`'
status: todo
depends_on:
  - TASK-10335
created: 2026-12-04
moved_from: TASK-AR4E7K
---

## Description

`TASK-10335` makes ruff lint `src/chitty/` but ignores `E501` (line too long) there through a `"src/chitty/**" = ["E501"]` entry in `[tool.ruff.lint.per-file-ignores]` in `pyproject.toml`, because about 120 lines exceed the 100-character limit.

Remove that entry and wrap every reported line in `src/chitty/`. This is mechanical: run `ruff format` (not `make format`, whose unsafe fixes may change code) and review its diff, then split long strings with implicit concatenation and break long calls and comprehensions over several lines. Do not change behaviour or the wording of messages.

Out of scope: other rules; changing `line-length`.

## Acceptance Criteria

- [ ] No new test: `pyproject.toml` has no `E501` entry for `src/chitty/`, `make check` passes, and `make test` passes.

## History

- 2026-12-04T21:10:53Z sunny-fawn-kestrel → planning
- 2026-12-04T21:11:07Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:11:58Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:11:58Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:12:02Z sunny-fawn-kestrel planning → todo
- 2026-12-04T21:16:17Z sunny-fawn-kestrel: renumbered from TASK-AR4E7K
