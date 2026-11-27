---
title: Inherited CHITTY_ACTOR=human overrides coding-agent session identity
status: planning
created: 2026-11-27
---

## Description

In `src/chitty/actor.py`, `actor()` returns `CHITTY_ACTOR` unconditionally before checking `_SESSION_IDENTITIES`. When a user has `CHITTY_ACTOR=human` exported in their shell and launches a coding agent (e.g. Antigravity, which sets `ANTIGRAVITY_CONVERSATION_ID` and `ANTIGRAVITY_AGENT=1`), `chitty whoami` returns `human` and all edits are recorded as `human`, breaking review independence when the person later reviews the ticket. Unsetting `CHITTY_ACTOR` yields the session's readable agent name.

Prefer the session identity variable when `CHITTY_ACTOR=human` is inherited (distinguishing an explicit `--human` CLI flag from an inherited env var), or warn/refuse when `CHITTY_ACTOR=human` is set alongside a session identity variable.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:48:57Z mellow-amber-wren → backlog
- 2026-11-27T08:48:58Z mellow-amber-wren: changed notes
- 2026-11-27T10:51:17Z eager-bronze-dormouse backlog → planning
