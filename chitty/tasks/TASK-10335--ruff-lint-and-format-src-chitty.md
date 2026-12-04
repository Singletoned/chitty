---
title: "Ruff: lint and format `src/chitty/`"
status: todo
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
