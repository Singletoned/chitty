---
title: Flag stiff or jargon-heavy wording during cold-read
status: backlog
created: 2026-11-28
---

## Description

`chitty guide cold-read` asks readers to check blockers, contract simplifications, and property tests, but does not ask them to challenge bloated or jargon-heavy wording.

Evidence: `circuitry CIRCUIT-137` went through two cold-read rounds and kept phrasing like "Broaden the roster by turning three solo-comedian leads from configured `venue_sources.yaml` calendars into active artist-owned sources", "discovery provenance", and "exposes discrete date, venue, town and booking links". Because the cold-reader has no attachment to the author's phrasing, it is the best place to catch corporate/AI phrasing that deterministic checks miss.

Suggestion: add one short clause under **Simplifications** in `chitty guide cold-read` asking the reader to flag jargon, corporate/AI filler, or dense sentences and suggest a plain-English rewrite (trimming or tightening wording elsewhere in the guide if needed to keep it short).

## Notes

Suggestion origin: circuitry

Done on `hotfix/guide-wording` (combined with `TASK-10119`): updated `src/chitty/roles/cold-read.md` so **Simplifications** flags jargon, corporate/AI filler, and dense sentences with a plain-English rewrite, trimming nearby wording so the guide is shorter (342 → 339 words).

## History

- 2026-11-28T13:02:03Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:03Z mellow-pearl-adder: changed notes
- 2026-11-28T13:15:49Z upbeat-quartz-gannet: changed notes
- 2026-11-28T13:16:30Z upbeat-quartz-gannet backlog → archived
