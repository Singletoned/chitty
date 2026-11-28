---
title: Accept `-t` for `--title` on `chitty edit`
status: dropped
created: 2026-11-28
---

## Description

A planner ran `chitty edit TASK-633 -s planning -t "..." --set-ac ... --description-file -` and got `No such option: -t`; the long command and its heredoc had to be re-sent. Other short options (`-s`, `-p`, `-c`) exist and agents guess `-t` for title. A `-t` alias (or a "did you mean --title" hint) would prevent it.

## Notes

Suggestion origin: chitty

## Summary

Fixed directly on a hotfix branch (`9edd329c7` on `main`), so no ticket work is needed.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
- 2026-11-28T13:13:58Z mellow-pearl-adder: changed summary
- 2026-11-28T13:13:58Z mellow-pearl-adder backlog → dropped
