---
title: '`chitty init` on a feature branch records it as `main_branch`'
status: planning
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-MQCQHZ
---

## Description

In `strigil`, `chitty init --autocommit` was run while the checkout was on a feature branch (`fix-pneumatic-notes`). It wrote `main_branch = "fix-pneumatic-notes"` to `chitty.toml` and committed it there, even though the repository has a `main` branch. A later `chitty init --workflow runner` on `main` kept the wrong value, and `chitty check` reported nothing. The runner would have landed tickets onto the feature branch. I only found it by reading `chitty.toml` by hand.

Suggested fix: when a `main` or `master` branch exists (or `origin/HEAD` names one), `init` should use it, or refuse to run off the main branch, as `chitty guide setup` already says it should. `chitty check` should warn when `main_branch` is not the repository's default branch, and `init` on the main branch should offer to correct it.

Separately, `chitty --help` does not list `run` while `workflow = "tickets"`, yet `chitty guide setup` is built around `chitty run`. Listing it, with a note that it needs the runner workflow, would make the setup path easier to find.

## Notes

### 2026-12-21T20:41:50Z quick-zinc-ibis

Suggestion origin: strigil

## History

- 2026-12-21T20:41:49Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:50Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:35Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:35Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-MQCQHZ
- 2026-12-21T21:00:51Z plan-loop to-plan → planning
