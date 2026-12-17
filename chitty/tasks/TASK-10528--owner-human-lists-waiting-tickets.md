---
title: '`--owner human` lists waiting tickets'
status: todo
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

- [ ] `tests/test_list_needs_human.py`: its tests call `chitty list --owner human` instead of `--needs-human`. `test_other_filters_apply` keeps a qualifying ticket owned by someone else (for example a `blocked` ticket owned by `codex`) and shows label and search still narrow the result. The property test also checks `--owner @human` and the MCP `list` tool give the same tickets in the same order.
- [ ] New test in `tests/test_list_needs_human.py`: `chitty list --needs-human` exits with status 2; `chitty list --owner human` with `-s todo`, `--all` or `--queue` exits with status 2.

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
