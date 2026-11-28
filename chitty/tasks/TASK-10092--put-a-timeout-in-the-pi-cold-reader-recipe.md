---
title: Put a timeout in the Pi cold-reader recipe
status: dropped
created: 2026-11-28
---

## Description

The Pi cold-read recipe in Chitty AGENTS.md (trial note 2026-11-27) runs `pi-as Ed -p ... "$PROMPT"` with no time limit. In echonomicon on 2026-11-27 one run (HUMAN-GAEQHV) hung for 79 minutes: no child processes, no network sockets, an empty session directory under `~/.pi/agent/sessions/`. The planning agent only noticed because its own wait expired. A retry under `timeout 600` finished in a few minutes. Suggest the recipe wrap the call in `timeout 600` (or pi-as enforce one) and say to retry once on timeout. The other nine reads that day took 1-5 minutes each.

## Notes

Suggestion origin: echonomicon

## Summary

Fixed directly on a hotfix branch (`1e1272e52` on `main`), so no ticket work is needed.

## History

- 2026-11-28T13:02:01Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:01Z mellow-pearl-adder: changed notes
- 2026-11-28T13:14:03Z mellow-pearl-adder: changed summary
- 2026-11-28T13:14:03Z mellow-pearl-adder backlog → dropped
