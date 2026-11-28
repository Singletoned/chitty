---
title: Extract the work-mode claim, setup and check from `_run_ticket_with_log`
status: planning
labels:
  - epic:TASK-370
created: 2026-11-22
---

## Description

Split from `TASK-540` on 2026-11-22. `_run_ticket_with_log` in `src/chitty/run.py` is about 225 lines; `TASK-552` needs to skip its work-mode `setup` and `check` steps when a rebase is left stopped. This ticket is a behaviour-preserving extraction first, so that change is one condition.

Move the work-mode `todo` claim, `setup` and the `_run_check` block (today: the `if action.mode == "work" and selected_status == "todo":` claim, the `if action.mode == "work":` setup block, and the `if failed := _run_check(...)` block) into a helper `_prepare_work_session(...) -> RunResult | None` that returns the `RunResult` the caller should return early, or `None` to carry on. Keep the order and every message the same. Review mode is untouched.

No new tests: the existing runner tests (`tests/test_next.py`, `tests/test_run_*.py`, `tests/test_review_merge.py`, `tests/test_run_claims_on_branch.py`, `tests/test_run_work_rebases.py`) cover this code and must pass unchanged. Draft: check the exact current lines on `main` before starting, as `TASK-540` lands first.

## Acceptance Criteria

- [ ] The helper exists and `_run_ticket_with_log` calls it; every existing runner test passes unchanged; `make check` passes

## Notes

Dependency on `TASK-540` removed 2026-11-22: its code is on `main` (commit `9027093c`); only its ticket status awaits a person.

The requested single helper cannot simply extract these blocks while preserving their order: in `src/chitty/run.py`, the second `_agent_command` runs after the claim and before setup, returns the command used later, and can raise or read the claimed ticket status. `Repo.open(worktree)` also runs between setup and the shared `_run_check`; review preparation and review setup precede that same check. Moving the three blocks together changes this ordering, while the specified helper returns only `RunResult | None` and cannot directly return the agent command or opened repo. Please decide how to preserve these intermediate operations and the shared review check (for example, revise the helper interface or scope), and specify the intended extraction boundary. Main at `9027093c` has the same ordering. Existing claim tests cover setup and check failures, and work rebase tests cover ordering before setup; they do not resolve the helper interface. No implementation was started, so the acceptance check and behavior-preservation verification could not be completed.

Superseded 2026-11-22: as the worker showed, the claim, setup and check cannot be extracted without moving the agent-command render and `Repo.open` between them. `TASK-552` now gates the three blocks with a `stopped` flag instead.

## History

- 2026-11-22T03:43:00Z lively-zinc-newt → todo
- 2026-11-22T04:23:46Z lively-zinc-newt: changed dependencies, notes
- 2026-11-22T04:24:31Z honest-silver-badger todo → doing
- 2026-11-22T04:27:15Z honest-silver-badger: changed owner, notes
- 2026-11-22T04:27:15Z honest-silver-badger doing → planning
- 2026-11-22T04:28:19Z lively-zinc-newt: changed notes
- 2026-11-22T04:28:22Z lively-zinc-newt planning → archived
