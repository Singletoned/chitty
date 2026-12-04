---
title: 'Ruff: lint and format `src/chitty/`'
status: done
created: 2026-12-04
---

## Description

`extend-exclude = ["chitty"]` in `pyproject.toml` (meant for the ticket files in `chitty/`) matches every directory named `chitty`, so ruff skips `src/chitty/` entirely: `make check` and `make format` neither lint nor format the package, and its `ANN` rules never run.

Change it to `extend-exclude = ["/chitty"]`, which (checked 2026-12-04 with ruff 0.17.2) still skips `chitty/` but lints the 25 files in `src/chitty/`. Then make `make check` pass:

- Run `make format`, which formats and applies ruff's fixes (`fix = true` and `unsafe-fixes = true` are set). Check the fixes: import sorting (`I001`) in several files, `TRY201` in `store.py`, and `PLC0414` dropping the `X as X` re-export aliases in `src/chitty/check.py` and `src/chitty/inbox.py` (pyright still passes after this, checked 2026-12-04).
- Fix the remaining findings by hand: `SIM102` in `config.py` (about line 592) and `store.py` (about line 2851), and `PLC0206` in `selection.py` (about line 114).
- About 120 `E501` (line too long) findings remain. Do not wrap them here: add `"src/chitty/**" = ["E501"]` under `[tool.ruff.lint.per-file-ignores]`, with a comment naming `TASK-10344`, the follow-up ticket that removes it.

Out of scope: wrapping long lines; changing the selected rules or line length.

## Acceptance Criteria

- [ ] `.venv/bin/ruff check --no-fix --show-files .` lists `src/chitty/cli.py` and lists no file under the top-level `chitty/` directory.
- [ ] No new test: `make check` passes and `make test` passes.

## Plan

Anchor the ticket directory exclusion, temporarily ignore package line lengths, run the project formatter, fix remaining lint findings, and verify file selection, checks, and tests.

## Notes

### 2026-12-04T21:37:40Z brisk-teal-lapwing

Reviewed: Ruff selection and project checks verified.
1: pass - `.venv/bin/ruff check --no-fix --show-files .` lists `src/chitty/cli.py` and no files under top-level `chitty/`.
2: pass - `make check` passed; `make test` passed (1609 tests, 759 subtests); no tests added.

## Summary

Anchored the Ruff exclusion, formatted and linted the package, and deferred long-line cleanup to the follow-up. File selection, make check and make test pass (1609 tests and 759 subtests).

## History

- 2026-12-04T20:05:30Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:09Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:09:54Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:09:57Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:10:00Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:10:03Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:10:03Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:11:04Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:11:48Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:11:48Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:11:53Z sunny-fawn-kestrel planning → todo
- 2026-12-04T21:26:10Z plucky-umber-eel todo → doing
- 2026-12-04T21:28:07Z plucky-umber-eel: wrote the plan
- 2026-12-04T21:32:26Z plucky-umber-eel: changed owner, summary
- 2026-12-04T21:32:26Z plucky-umber-eel doing → review
- 2026-12-04T21:37:40Z brisk-teal-lapwing: changed notes
- 2026-12-04T21:37:40Z brisk-teal-lapwing review → done
