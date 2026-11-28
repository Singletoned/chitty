---
title: Allow blocking a ticket with unrelated dirty files
status: backlog
created: 2026-11-28
---

## Description

A ticket worktree contained a pre-existing unrelated chitty.toml modification, which ticket workers must not edit or commit. Chitty refused both review and blocked transitions due to that dirty file, leaving the ticket in doing despite a documented external obstacle. Allow the blocked transition while preserving unrelated changes.

## Notes

Suggestion origin: circuitry

## History

- 2026-11-28T13:02:09Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:10Z mellow-pearl-adder: changed notes
