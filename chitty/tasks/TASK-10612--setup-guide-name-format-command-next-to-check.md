---
title: 'Setup guide: name `format_command` next to `check`'
status: todo
labels:
  - untestable
  - owner:agy
created: 2026-12-21
moved_from: TASK-DNM8KF
---

## Description

`chitty guide setup` (`src/chitty/roles/setup.md`) never names the optional setting `format_command`. A project whose formatter rewrites files cannot put it in `check`, because Chitty refuses review when `check` changes files. So the project leaves formatting out, and unformatted files build up on `main`.

This happened in echonomicon on 2026-12-21. Its `check` was `make lint test`, with formatting left out. Twenty unformatted files reached `main`. The project's own full check then rewrote them in every ticket worktree, and reviewers had to revert the changes because Chitty refuses `done` in a dirty worktree. The project wrote its own check instead of setting `format_command`.

Change: step 2 of the guide, where it explains `setup` and `check`, must tell the reader:

- `check` must not leave changed files behind, because Chitty then refuses review.
- If the project has a formatter that rewrites files, set `format_command` to the command that formats the whole repository. Chitty runs it before the review check and commits the tracked files it changed.
- It is optional: leave it out if there is no such formatter.

Keep it to two or three sentences. Do not add it to the list of required settings. Any example in the TOML block must show that it is optional.

The guide may grow because people and agents read it only when they set up a runner, not in every session. A default or a warning from Chitty cannot replace this: Chitty cannot tell whether a project has a formatter.

Out of scope: the review refusal message (TASK-M3KGBM), other guides, and `docs/plan/config.md`, which already describes the setting.

## History

- 2026-12-21T22:43:58Z plan-loop → planning
- 2026-12-21T22:45:16Z plan-loop planning → cold-read
- 2026-12-21T22:45:54Z plan-loop: cold read
- 2026-12-21T22:46:02Z plan-loop cold-read → planning
- 2026-12-21T22:46:57Z plan-loop planning → to-approve
- 2026-12-21T22:47:01Z plan-loop: renumbered from TASK-DNM8KF
- 2026-12-21T23:28:02Z human: changed owner
- 2026-12-21T23:28:02Z human to-approve → todo
