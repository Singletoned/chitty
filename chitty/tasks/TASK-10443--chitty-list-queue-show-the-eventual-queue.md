---
title: '`chitty list --queue`: show the eventual queue'
status: todo
depends_on:
  - TASK-10405
created: 2026-12-07
moved_from: TASK-N5P2G4
---

## Description

Show the eventual queue from `store.eventual_queue(repo)` (`TASK-10405`): the tickets a plain `chitty run --loop` will run with no more planning, error fixing or human action, in run order.

Add `--queue` to `chitty list` in `src/chitty/cli.py`, kept thin, handled before the normal listing (including its empty-list `no tasks:` message):

- Text, on a terminal or piped: one line per ticket in queue order, as `_plain_row(ticket, None, None, today)` writes it (the piped `chitty list` line, with no marker or blocker field), and no `## status` headings.
- `--json`: the same tickets in order, each built exactly as the `chitty list --json` branch builds an entry (with `skipped` and `changed_on`); move that entry-building into one helper both call.
- Empty queue: print `nothing queued` to stderr and exit 0.
- Refuse `--queue` with `--status`, `--all`, `--needs-human`, `--blockers` or `--by-epic`, naming the option, as a `click.UsageError`.
- Help: `Tickets chitty run --loop will run, in order, with no more planning or fixes.`

Out of scope: a marker in plain `chitty list`; other filters with `--queue`.

## Acceptance Criteria

- [ ] New test `tests/test_cli.py::test_list_queue`: with ticket A `todo`, B `todo` depending on A, C `todo` depending on a `to-plan` ticket D, and E `todo` owned by `human`, `chitty list --queue` prints A's line then B's and no other ticket; `--json` gives the IDs of A and B in that order; with only D, it prints `nothing queued` to stderr and exits 0; `chitty list --queue --all` fails naming `--all`. Fails today because `--queue` does not exist. No property: the ordering property belongs to `TASK-10405`.

## History

- 2026-12-07T23:08:38Z kind-ochre-toad → todo
- 2026-12-07T23:08:56Z kind-ochre-toad todo → planning
- 2026-12-07T23:08:58Z kind-ochre-toad planning → cold-read
- 2026-12-07T23:09:38Z kind-ochre-toad cold-read → planning
- 2026-12-07T23:09:42Z kind-ochre-toad: changed description
- 2026-12-07T23:10:26Z kind-ochre-toad planning → todo
- 2026-12-07T23:10:31Z kind-ochre-toad: renumbered from TASK-N5P2G4
