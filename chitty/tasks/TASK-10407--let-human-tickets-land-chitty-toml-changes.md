---
title: Let human tickets land `chitty.toml` changes
status: backlog
created: 2026-12-07
moved_from: TASK-KTP9X7
---

## Description

HUMAN-13 and HUMAN-16 must change `chitty.toml`. `chitty land` on a `hotfix/` branch refuses: 'the branch changes `chitty.toml`; only `chitty init` on the main checkout may change it'. So agents fall back to a manual `git merge --ff-only` on main, skipping land's checks. The refusal makes sense for ticket branches; plan/hotfix branches could be allowed, or the error could say what to do instead.

## Notes

### 2026-12-07T21:40:26Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-KTP9X7
