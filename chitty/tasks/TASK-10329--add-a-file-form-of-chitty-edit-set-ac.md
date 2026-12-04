---
title: Add a file form of chitty edit --set-ac
status: planning
created: 2026-12-04
---

## Description

`chitty edit` has `--set-ac N TEXT` but no file form, while the planning guide says to pass text containing backticks through a file option. Replacing a criterion with backticks therefore needs `--rm-ac N --ac-file F`, which moves it to the end and renumbers the rest. Seen while planning TASK-10306 (2026-12-04): `--set-ac-file` was tried first and refused, costing one extra command. Suggest `--set-ac-file N FILE` (or `-` for stdin), matching `--set-notes-file`.

## Notes

### 2026-12-04T20:05:28Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:27Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:11Z sunny-fawn-kestrel backlog → planning
