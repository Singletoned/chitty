---
title: '`edit --set-ac` unticks a ticked criterion'
status: backlog
created: 2026-12-07
moved_from: TASK-MFRGXZ
---

## Description

Seen 2026-12-06 while repairing backticks in `TASK-374` (status `done`, criterion 3 ticked): `chitty edit TASK-374 --set-ac-file 3 <file>` replaced the text and silently changed `- [x]` to `- [ ]`. A cold reader caught it; I restored it with `--check 3`. Replacing a criterion's text should keep its ticked state (or say loudly that it unticked it). Otherwise any text fix to a done ticket quietly corrupts its review record. Look at how `Edit.apply` handles `set_ac` in `src/chitty/model.py` or `store.py`.

## Notes

### 2026-12-07T21:40:22Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:22Z kind-ochre-toad → backlog
- 2026-12-07T21:40:22Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-MFRGXZ
