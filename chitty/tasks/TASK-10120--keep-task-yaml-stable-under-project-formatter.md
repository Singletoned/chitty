---
title: Keep task YAML stable under project formatter
status: dropped
created: 2026-11-28
---

## Description

Running mate format in echonomicon reformatted dependency list indentation in four unrelated Chitty task files. Make generated task YAML compatible with the project formatter or exclude task files from formatting to avoid unrelated changes.

## Notes

Suggestion origin: echonomicon

## Summary

Could not reproduce on 2026-11-28: with Chitty 0.9.0 and with `main`, tickets with `labels` and `depends_on` (including ones written by the `parent:` migration, `parent_to_label` in `src/chitty/store.py`) come out unchanged after `taidy format`, and every `depends_on` list in echonomicon is already in the indented block form Chitty writes. The churn probably came from files written by an older version. Reopen with a sample file if it happens again.

## History

- 2026-11-28T13:02:07Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T20:08:38Z mellow-pearl-adder: changed summary
- 2026-11-28T20:08:38Z mellow-pearl-adder backlog → dropped
