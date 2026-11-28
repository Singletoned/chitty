---
title: Reference the GOV.UK style guide for plain English in guide plan
status: backlog
created: 2026-11-28
---

## Description

`chitty guide plan` currently tells planners to write tickets that are "short, simple, and easy for a human to read". That abstract advice does not stop models from writing dense, corporate/spec-ese prose.

Evidence: `circuitry CIRCUIT-137` used phrasing like "Broaden the roster by turning three solo-comedian leads from configured `venue_sources.yaml` calendars into active artist-owned sources", "discovery provenance", and "exposes discrete date, venue, town and booking links". Total length was not the problem (it was similar in length to clean tickets like `CIRCUIT-138`); density and needlessly complicated language were.

Suggestion: in `chitty guide plan`, replace or sharpen "short, simple, and easy for a human to read" with an explicit reference to the GOV.UK style guide — e.g. "Write in plain English (GOV.UK style guide): active voice, short sentences, everyday words, no corporate filler or stacked jargon." Naming a concrete style guide already in LLM weights gives strong register control in ~15 words while keeping the guide net-neutral in length.

## Notes

Suggestion origin: circuitry

Done on `hotfix/guide-wording` (combined with `TASK-10101`): replaced "short, simple, and easy for a human to read" in `src/chitty/roles/plan.md` with plain-English guidance naming the GOV.UK style guide, trimming nearby prose to keep the guide shorter.

## History

- 2026-11-28T13:02:07Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:07Z mellow-pearl-adder: changed notes
- 2026-11-28T13:16:28Z upbeat-quartz-gannet: changed notes
- 2026-11-28T13:16:32Z upbeat-quartz-gannet backlog → archived
