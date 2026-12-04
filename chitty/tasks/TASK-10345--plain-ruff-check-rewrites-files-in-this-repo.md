---
title: Plain `ruff check` rewrites files in this repo
status: dropped
created: 2026-12-04
moved_from: TASK-PCC6QH
---

## Description

`pyproject.toml` sets `fix = true` and `unsafe-fixes = true` under `[tool.ruff]`, so a plain `ruff check` rewrites source files. On 2026-12-04 an agent measuring lint findings during inbox triage ran it and silently changed six files in `src/chitty/` on `main`, including an unsafe fix that drops `X as X` re-export aliases; it had to revert them. `make check` passes `--no-fix`, so only ad-hoc runs are affected, but agents run ruff ad hoc often.

Possible fix: remove `fix` and `unsafe-fixes` from the config and pass `--fix --unsafe-fixes` in the `format` target of the `Makefile` only.

From observation `3a8fceeaf218402fa5a98c7da2a518e4`.

## Summary

Not a config problem: fixing on every `ruff check` is intended. The incident came from an agent running plain `ruff check` by hand to count findings instead of using `--no-fix`.

## History

- 2026-12-04T22:03:57Z sunny-fawn-kestrel → backlog
- 2026-12-04T22:04:01Z sunny-fawn-kestrel: renumbered from TASK-PCC6QH
- 2026-12-04T22:16:14Z sunny-fawn-kestrel: changed summary
- 2026-12-04T22:16:14Z sunny-fawn-kestrel backlog → dropped
