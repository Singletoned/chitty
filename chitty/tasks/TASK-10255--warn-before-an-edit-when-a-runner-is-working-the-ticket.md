---
title: Warn before an edit when a runner is working the ticket
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

In circuitry, a planner edited `CIRCUIT-MSAMQ7`'s title, description and criteria on a `plan/` branch while `chitty run` was working it. Chitty warned "runner work or review is in progress" only on the last edit, and only after saving it. Landing those edits would have changed the contract under the running worker.

Today `_warn_active` in `src/chitty/cli.py` prints after the edit is saved. The lock check runs only in `Repo.edit_planning` (`src/chitty/store.py`), so an edit on `main` never warns.

Decided (the person, 2026-12-04): warn, do not refuse. Warn before saving, on every edit path including `main`, and name the branch or worktree holding the run. Do not warn the worker or reviewer that holds the run when it edits its own ticket. Revisit a refusal only if this recurs.

## Notes

### 2026-12-02T15:48:37Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:37Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:08Z kind-ebony-gannet: changed labels
- 2026-12-04T11:55:57Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:55:57Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:08:06Z plan-loop: changed owner
- 2026-12-04T12:08:06Z plan-loop to-plan → planning
