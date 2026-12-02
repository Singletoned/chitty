---
title: "`chitty edit` should refuse, not just warn, when a runner is working the ticket"
status: backlog
labels:
  - bug
created: 2026-12-02
---

## Description

In circuitry, I edited `CIRCUIT-MSAMQ7`'s title, description and criteria on a `plan/` branch while `chitty run` had already started a worker on it from `main` (status `doing` on branch `circuit-msamq7`). Chitty printed "warning: runner work or review is in progress for CIRCUIT-MSAMQ7; coordinate with the other agent before continuing", but only on the final `-s todo` edit, after the earlier edits were already applied. Landing those edits would have changed the contract under a running worker. I had to revert by hand, and the title change had also renamed the file, so `git checkout main -- <new path>` failed.

Suggestions: check for runner work before the first edit to a ticket and refuse unless an override flag is given; and say which branch or worktree holds the work.

## Notes

### 2026-12-02T15:48:37Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:37Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:08Z kind-ebony-gannet: changed labels
