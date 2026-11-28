---
title: Support acceptance criteria from a file in add and edit
status: planning
created: 2026-11-28
---

## Description

`chitty guide plan` requires file input for text containing backticks, but `chitty add` and `chitty edit` only accept acceptance criteria through `--ac` arguments. While drafting a ticket with code paths in all three criteria, a shell heredoc workaround passed empty arguments and `chitty edit` rejected them. Add repeatable `--ac-file` support (`-` for stdin), or document a shell-safe example for `--ac` in the guide so its instruction is usable for criteria.

## Notes

Suggestion origin: circuitry

## History

- 2026-11-28T13:02:03Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:04Z mellow-pearl-adder: changed notes
- 2026-11-28T19:38:42Z witty-white-ibis backlog → planning
