---
title: Add `chitty edit --set-ac-file N FILE`
status: todo
created: 2026-12-04
---

## Description

`chitty edit` can replace criterion N with `--set-ac N TEXT`, but has no file form. The planning guide says to pass text with backticks or apostrophes through a file option, so today a planner must use `--rm-ac N --ac-file F`. That moves the criterion to the end and renumbers the rest.

Add `--set-ac-file N FILE` to `chitty edit` in `src/chitty/cli.py`, copying `--answer-file`: type `(int, click.File(encoding="utf-8"))`, `multiple=True`, `metavar="N FILE"`, `'-'` reads stdin. Its pairs join the `--set-ac` pairs in `set_criteria`, keyed by N (it does not go through `_ordered_criteria`), so `store.py` does not change and it inherits every `--set-ac` rule: range and duplicate checks, the clash with `--rm-ac N`, and the refusal while in review. Count it in `_check_stdin_files`, so it cannot read stdin alongside another file option.

Out of scope: MCP (`set_ac` there already takes any text), other options.

## Acceptance Criteria

- [ ] A test in `tests/test_cli.py` using Hypothesis: for a ticket with several criteria and any criterion text (including backticks, apostrophes and quotes), `chitty edit <ID> --set-ac-file N -` with that text on stdin makes criterion N that text and leaves every other criterion's text and position unchanged.
- [ ] A test in `tests/test_cli.py`: `--set-ac-file 1 -` together with `--note-file -` fails with the "only one file option can read stdin" error naming both options, and the ticket file is unchanged.

## History

- 2026-12-04T20:05:27Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:11Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:04:30Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:04:33Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:04:36Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:04:43Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:04:43Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:05:34Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:05:34Z sunny-fawn-kestrel cold-read → todo
