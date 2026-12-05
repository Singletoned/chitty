---
title: 'Ruff: wrap long lines in `src/chitty/`'
status: done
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

- [x] No new test: `pyproject.toml` has no `E501` entry for `src/chitty/`, `make check` passes, and `make test` passes.

## Plan

Run Ruff formatter on source, remove the source E501 exemption, then mechanically wrap remaining violations without changing message text or behavior. Review the diff and run make check and make test.

## Notes

### 2026-12-05T08:42:15Z upbeat-ginger-newt

Ruff reported 14 source violations after removing the exemption, rather than the roughly 120 estimated in the ticket.

### 2026-12-05T08:49:13Z plucky-khaki-newt

Reviewed:
1: pass - Complete diff removes the source E501 exemption without adding tests; make check passed and make test passed (1624 tests, 768 subtests). Formatting preserves the original strings.

## Summary

Removed the source E501 exemption and wrapped remaining long lines without changing message text. Ruff formatting made no changes. make check and make test passed (1624 tests, 768 subtests). Commit fb2e3e63b.

## History

- 2026-12-04T21:10:53Z sunny-fawn-kestrel → planning
- 2026-12-04T21:11:07Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:11:58Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:11:58Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:12:02Z sunny-fawn-kestrel planning → todo
- 2026-12-04T21:16:17Z sunny-fawn-kestrel: renumbered from TASK-AR4E7K
- 2026-12-05T08:37:11Z upbeat-ginger-newt todo → doing
- 2026-12-05T08:39:16Z upbeat-ginger-newt: wrote the plan
- 2026-12-05T08:42:15Z upbeat-ginger-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-05T08:44:01Z upbeat-ginger-newt: changed owner
- 2026-12-05T08:44:01Z upbeat-ginger-newt doing → review
- 2026-12-05T08:49:13Z plucky-khaki-newt: changed notes
- 2026-12-05T08:49:13Z plucky-khaki-newt review → done
