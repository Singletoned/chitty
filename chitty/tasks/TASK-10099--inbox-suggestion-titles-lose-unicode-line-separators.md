---
title: Inbox suggestion titles lose Unicode line separators
status: backlog
created: 2026-11-28
---

## Description

After scalar rendering accepts control and Unicode line separator characters, the inbox property test fails: a suggestion title containing NEL or U+2028 is changed or rejected on pull. Inbox suggestion parsing uses splitlines and YAML folds raw line separators. Preserve accepted titles through suggest and pull, with regression tests.

## Notes

Suggestion origin: chitty

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:03Z mellow-pearl-adder: changed notes
