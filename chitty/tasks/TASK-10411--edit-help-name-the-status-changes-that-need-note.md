---
title: 'Edit help: name the status changes that need `--note`'
status: done
labels:
  - untestable
created: 2026-12-07
moved_from: TASK-NV7FK7
---

## Description

`chitty edit` refuses some status changes unless `--note` (or `--note-file`) is in the same command, but `chitty edit --help` does not say which ones. Agents add the note first, then change the status, and get refused (reported from chitty and taidy). The refusals in `src/chitty/store.py` already explain themselves (`SAME_COMMAND`); only the help is missing.

Change the `--note` help on `edit` in `src/chitty/cli.py` (the `add` command's `--note` is unchanged) to: `Append a paragraph to Notes (repeatable). Required in the same command for -s blocked, doing or review -> to-plan, review -> doing, and error -> done.`

Check the list against the `requires --note` refusals in `src/chitty/store.py` (`check_edit` and the error → done rule near `SAME_COMMAND`) and match it if they differ. Help text only: no test, as it only checks wording.

## Plan

1. Verified all `requires --note` refusals in `src/chitty/store.py` (`check_edit` and `direct_done_refusal`): `-s blocked`, `doing` or `review -> to-plan`, `review -> doing`, `review -> done` (requires `--note` starting `Reviewed:`), and `error -> done`.
2. Update the `--note` option help on `edit` in `src/chitty/cli.py` (leaving `add` unchanged) to list all five: `Append a paragraph to Notes (repeatable). Required in the same command for -s blocked, doing or review -> to-plan, review -> doing or done, and error -> done.`
3. Run `make check` and `make test`, commit, and move `TASK-10411` to `review`.

## Notes

### 2026-12-09T21:19:00Z tidy-ebony-dormouse

Reviewed: help text only, no numbered criteria. description: pass - `chitty edit --help` shows the requested `--note` text, which matches every `requires --note` refusal in `src/chitty/store.py` (`check_edit`: blocked, doing/review -> to-plan, review -> doing, review -> done needing `Reviewed:`; `direct_done_refusal`: error -> done). Adding `review -> done` is a sensible `Decided:`-style extension. `add`'s `--note` is unchanged. Checks: `make check` and `make test` (1847 passed) in the ticket worktree.

## Summary

Updated the `--note` help on `edit` in `src/chitty/cli.py` (leaving `add` unchanged) to list all status transitions that require `--note` in the same command:

`Append a paragraph to Notes (repeatable). Required in the same command for -s blocked, doing or review -> to-plan, review -> doing or done, and error -> done.`

Checked all `requires --note` refusals in `src/chitty/store.py` (`check_edit` and `direct_done_refusal`) and added `review -> done` (which requires `--note` starting `Reviewed:` in the same command, line 2378) to the list from the ticket description. Verified `chitty edit --help`, `ruff format --check`, `ruff check`, and `pyright`.

## History

- 2026-12-07T21:40:20Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-NV7FK7
- 2026-12-07T22:20:26Z kind-ochre-toad: changed notes
- 2026-12-07T22:24:37Z kind-ochre-toad backlog → planning
- 2026-12-07T22:24:40Z kind-ochre-toad: replaced notes; changed title, labels, owner, description
- 2026-12-07T22:24:40Z kind-ochre-toad planning → todo
- 2026-12-08T09:15:22Z mellow-zinc-zander: changed owner
- 2026-12-08T09:15:22Z mellow-zinc-zander todo → doing
- 2026-12-08T09:17:00Z mellow-zinc-zander: wrote the plan
- 2026-12-08T09:22:29Z mellow-zinc-zander: changed owner, summary
- 2026-12-08T09:22:29Z mellow-zinc-zander doing → review
- 2026-12-09T21:19:00Z tidy-ebony-dormouse: changed notes
- 2026-12-09T21:19:00Z tidy-ebony-dormouse review → done
