---
title: Inbox suggestion titles lose Unicode line separators
status: dropped
created: 2026-11-28
---

## Description

After scalar rendering accepts control and Unicode line separator characters, the inbox property test fails: a suggestion title containing NEL or U+2028 is changed or rejected on pull. Inbox suggestion parsing uses splitlines and YAML folds raw line separators. Preserve accepted titles through suggest and pull, with regression tests.

## Notes

Suggestion origin: chitty

## Summary

Duplicate of TASK-10072, already fixed in commit 826b1fb55 (`suggest` uses `render_scalar` and `tests/test_property_inbox.py` covers `0\x85` and `0\u2028\x85`).

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:03Z mellow-pearl-adder: changed notes
- 2026-11-28T19:55:41Z witty-white-ibis: changed summary
- 2026-11-28T19:55:41Z witty-white-ibis backlog → dropped
