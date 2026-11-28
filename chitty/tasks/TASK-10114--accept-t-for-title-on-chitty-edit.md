---
title: Accept `-t` for `--title` on `chitty edit`
status: backlog
created: 2026-11-28
---

## Description

A planner ran `chitty edit TASK-633 -s planning -t "..." --set-ac ... --description-file -` and got `No such option: -t`; the long command and its heredoc had to be re-sent. Other short options (`-s`, `-p`, `-c`) exist and agents guess `-t` for title. A `-t` alias (or a "did you mean --title" hint) would prevent it.

## Notes

Suggestion origin: chitty

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
