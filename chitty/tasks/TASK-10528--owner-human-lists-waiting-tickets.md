---
title: '`--owner human` lists waiting tickets'
status: done
labels:
  - epic:TASK-10513
  - needs-minor
priority: medium
depends_on:
  - TASK-10512
created: 2026-12-17
moved_from: TASK-XV5QQR
---

## Description

`chitty list --needs-human` lists what waits on the person (`needs_human` in `src/chitty/selection.py`): tickets in `error`, `blocked` or `to-approve`, and human-owned tickets in the default list statuses. `TASK-10512` makes `chitty next --owner human` pick from the same set. Make `chitty list --owner human` mean the same, and remove `--needs-human`, so one word asks the question everywhere (decided with the person, 2026-12-17).

- `chitty list --owner human` (and `@human`) lists exactly what `--needs-human` lists today, in the same order, whatever each ticket's own owner. `-l`, `--search` and `--json` still narrow it. Combining it with `-s`, `--all` or `--queue` is a usage error.
- The MCP `list` tool with `owner="human"` returns the same tickets.
- Remove `--needs-human` from `chitty list`. Update every mention in `docs/plan/`, the guides and `README.md` to `--owner human`.
- The selection lives in `store.py`, shared by the CLI and MCP, not in `cli.py`.

Out of scope: `chitty next` (`TASK-10512`); MCP refusals of `status` or `all`; other owners, which stay an exact match.

## Acceptance Criteria

- [x] `tests/test_list_needs_human.py`: its tests call `chitty list --owner human` instead of `--needs-human`. `test_other_filters_apply` keeps a qualifying ticket owned by someone else (for example a `blocked` ticket owned by `codex`) and shows label and search still narrow the result. The property test also checks `--owner @human` and the MCP `list` tool give the same tickets in the same order.
- [x] New test in `tests/test_list_needs_human.py`: `chitty list --needs-human` exits with status 2; `chitty list --owner human` with `-s todo`, `--all` or `--queue` exits with status 2.

## Plan

Move human-owner selection and ordering into the shared store listing path; validate incompatible CLI options, remove the old flag, update documentation and exercise CLI/MCP equivalence and filters with tests.

## Notes

### 2026-12-17T22:39:59Z witty-lilac-raven

Before the fix, test_other_filters_apply failed: the blocked codex-owned ticket was absent from list --owner human.

### 2026-12-17T22:52:13Z witty-lilac-raven

Review transition check: 2085 tests and 769 subtests passed, but coverage was 93.5054% against the 93.5293% floor. The transition refused; see .chitty/check.log.

### 2026-12-17T22:59:32Z witty-lilac-raven

Added focused exact-owner and broken-dependency warning coverage; make test now passes its coverage floor (2087 tests and 769 subtests).

### 2026-12-17T23:17:42Z honest-fawn-wren

Reviewed: shared selection and CLI/MCP behavior verified; make check passed.
1: pass - .venv/bin/python -m pytest tests/test_list_needs_human.py -q: 11 passed; on the merge base, the property test failed on MCP ordering and missing blocked tickets, and test_other_filters_apply returned only Needle match.
2: pass - the focused suite passed; on the merge base, test_rejects_incompatible_options failed all four subtests with exit 0 instead of 2.

## Summary

Shared human-owner list selection between CLI and MCP, removed the old flag, updated plans and added equivalence, filtering and warning tests. make check and make test pass.

## History

- 2026-12-17T10:42:05Z golden-white-urchin → planning
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:42:59Z golden-white-urchin: cold read
- 2026-12-17T10:42:59Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:54Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:29Z golden-white-urchin: cold read
- 2026-12-17T10:44:30Z golden-white-urchin cold-read → planning
- 2026-12-17T10:44:52Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:54Z golden-white-urchin planning → cold-read
- 2026-12-17T10:45:19Z golden-white-urchin: cold read
- 2026-12-17T10:45:20Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:40Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-XV5QQR
- 2026-12-17T22:31:44Z witty-lilac-raven todo → doing
- 2026-12-17T22:36:57Z witty-lilac-raven: ran work with agent_command
- 2026-12-17T22:37:06Z witty-lilac-raven: wrote the plan
- 2026-12-17T22:39:59Z witty-lilac-raven: changed notes
- 2026-12-17T22:52:13Z witty-lilac-raven: changed notes, summary
- 2026-12-17T22:59:32Z witty-lilac-raven: changed owner, notes, summary
- 2026-12-17T22:59:32Z witty-lilac-raven doing → review
- 2026-12-17T23:05:20Z friendly-navy-yellowhammer: ran review with agent_command
- 2026-12-17T23:12:24Z honest-fawn-wren: ran review with agent_command
- 2026-12-17T23:17:42Z honest-fawn-wren: changed notes; ticked acceptance criteria
- 2026-12-17T23:17:42Z honest-fawn-wren review → done
