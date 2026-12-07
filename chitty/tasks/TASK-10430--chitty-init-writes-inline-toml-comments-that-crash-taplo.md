---
title: chitty init writes inline TOML comments that crash taplo
status: dropped
created: 2026-12-07
moved_from: TASK-YBXKNE
---

## Description

`chitty init` writes key lines with long trailing comments into `chitty.toml`, for example `review_model = "openai-codex/gpt-6.1-terra" # default for review sessions when the command has no model`. The npm/wasm build of taplo 0.9.0 (used by taidy 0.1.2) panics on such a line (`assertion failed: entry.comment.is_none()` / `RuntimeError: unreachable` in `taplo::formatter::add_entries`). That broke `make check` repo-wide in shelfpath and echonomicon, and blocked ticket reviews; four separate suggestions reached taidy about it.

Repro (4 lines): `[a]`, `# comment`, `work_model = "x"`, then the `review_model` line above; `taplo format m.toml` panics. Native taplo 0.9.3 (`uvx taplo`) and tombi 1.11.4 format it fine. taidy is replacing taplo with tombi, but older taidy installs will keep crashing.

Suggested: have `chitty init` put explanatory comments on their own line above the key, not trailing it. That is also easier to read, and survives any formatter's line-width handling.

## Notes

### 2026-12-07T21:40:25Z kind-ochre-toad

Suggestion origin: taidy

## Summary

Not a Chitty bug, as decided in TASK-10234: taplo 0.9.0 panics on valid TOML; taidy is moving to tombi.

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:25Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-YBXKNE
- 2026-12-07T22:17:23Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:23Z kind-ochre-toad backlog → dropped
