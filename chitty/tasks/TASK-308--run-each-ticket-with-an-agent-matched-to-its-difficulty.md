---
title: Run each ticket with an agent matched to its difficulty
status: planning
owner: plan-loop
created: 2026-11-12
---

## Description

- Parent. Asked for by the human: each ticket says how hard it is, `low`, `medium` or `high`, and config maps each level to an agent, because which models fit each level changes often.
- Today `owner` reserves `todo`/`doing` tickets for `chitty run --owner NAME`, but plain `chitty run` still takes owned `review` tickets, so a weak reviewer can review strong-model work. Seen 2026-11-12: tightening `docs/plan/` had to be done in the planning session.
- Children, smallest first: the ticket field, the config map used by `chitty run` for work and review, and planning-guide advice on choosing a level.
- Decided with the human, 2026-11-12: an unset difficulty is `low`. Work runs at the ticket's level and review one level higher (capped at `high`), so the usual ticket is worked on `low`, which forces good specs, and reviewed on `medium`. Planning runs on `high`.

## Notes

Suggestion origin: chitty

## History

- 2026-11-12T21:43:32Z kind-yellow-vole → backlog
- 2026-11-12T21:43:34Z kind-yellow-vole: changed notes
- 2026-11-12T21:44:01Z kind-yellow-vole: changed title, description
- 2026-11-12T22:13:07Z kind-yellow-vole: changed description
- 2026-12-01T16:40:48Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:01:27Z plan-loop: changed owner
- 2026-12-01T23:01:27Z plan-loop to-plan → planning
