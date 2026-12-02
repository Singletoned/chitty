---
title: Keep per-machine runner settings out of each repo's `chitty.toml`
status: dropped
created: 2026-12-02
---

## Description

To configure `chitty run` in `~/src/efficio/tiro` I copied `agent_command`, `work_model` and `review_model` from `~/src/singletoned/circuitry/chitty.toml`. Those values (which agent CLI, `--no-extensions`, which model) are Ed's machine-wide preferences, not properties of the repo, so every repo ends up with a copy that drifts (circuitry's history shows several model changes: gpt-6-luna, then gpt-6.1-terra).

Suggestion: read defaults for `agent_command`, `work_model`, `review_model` and `rebase_model` from a user-level file (for example `~/.config/chitty/config.toml`), with repo `chitty.toml` overriding. Then a repo only needs `workflow`, `setup` and `check`, which really are per-repo. Short of that, `chitty init --like <other repo>` copying the runner settings would cut the manual step.

## Notes

### 2026-12-02T15:48:29Z kind-ebony-gannet

Suggestion origin: tiro

## Summary

Junk: already done as TASK-10138 (read machine-wide defaults for runner agent settings). tiro can move its runner settings to the user-level config.

## History

- 2026-12-02T15:48:28Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:29Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:55Z kind-ebony-gannet: changed summary
- 2026-12-02T17:14:55Z kind-ebony-gannet backlog → dropped
