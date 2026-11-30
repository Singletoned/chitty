---
title: Give random-ID tickets an alphanumeric suffix
status: dropped
labels:
  - epic:TASK-262
depends_on:
  - TASK-263
created: 2026-11-11
---

## Description

- `random_ids` contexts draw a number from 10000000 to 99999999 (`_random_number` in `src/chitty/store.py`). Draw eight upper-case letters and digits instead, with at least one letter, for example `BACKLOG-K3F9X2AB`.
- Existing numeric `BACKLOG-` tickets keep their IDs.

## Summary

Obsolete: tickets made off `main` get alphanumeric provisional IDs, renumbered on landing, and contexts are being removed. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T11:35:13Z vivid-yellowhammer → backlog
- 2026-11-11T13:43:24Z vivid-yellowhammer: changed description
- 2026-11-30T22:11:01Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T22:11:01Z sunny-bronze-yellowhammer backlog → dropped
