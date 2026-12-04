---
title: Ruff skips all of `src/chitty/`
status: planning
created: 2026-12-04
---

## Description

`extend-exclude = ["chitty"]` in `pyproject.toml` (added in 9e6ba05c2 for ticket files) matches any directory named `chitty`, so ruff also skips `src/chitty/`. Evidence, 2026-12-03 in the main checkout: `.venv/bin/ruff check --show-files . | grep -c 'src/chitty/'` prints 0, of 218 files. So `make check` and `make format` neither lint nor format the package, and the `ANN` rules of TASK-516 are not applied to it. Anchor the exclusion to the repository root's ticket directory, and fix what ruff then reports.

## Notes

### 2026-12-04T20:05:30Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:30Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:09Z sunny-fawn-kestrel backlog → planning
