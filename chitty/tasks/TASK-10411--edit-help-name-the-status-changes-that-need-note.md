---
title: 'Edit help: name the status changes that need `--note`'
status: todo
labels:
  - untestable
  - owner:untestable
created: 2026-12-07
moved_from: TASK-NV7FK7
---

## Description

`chitty edit` refuses some status changes unless `--note` (or `--note-file`) is in the same command, but `chitty edit --help` does not say which ones. Agents add the note first, then change the status, and get refused (reported from chitty and taidy). The refusals in `src/chitty/store.py` already explain themselves (`SAME_COMMAND`); only the help is missing.

Change the `--note` help on `edit` in `src/chitty/cli.py` (the `add` command's `--note` is unchanged) to: `Append a paragraph to Notes (repeatable). Required in the same command for -s blocked, doing or review -> to-plan, review -> doing, and error -> done.`

Check the list against the `requires --note` refusals in `src/chitty/store.py` (`check_edit` and the error → done rule near `SAME_COMMAND`) and match it if they differ. Help text only: no test, as it only checks wording.

## History

- 2026-12-07T21:40:20Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-NV7FK7
- 2026-12-07T22:20:26Z kind-ochre-toad: changed notes
- 2026-12-07T22:24:37Z kind-ochre-toad backlog → planning
- 2026-12-07T22:24:40Z kind-ochre-toad: replaced notes; changed title, labels, owner, description
- 2026-12-07T22:24:40Z kind-ochre-toad planning → todo
