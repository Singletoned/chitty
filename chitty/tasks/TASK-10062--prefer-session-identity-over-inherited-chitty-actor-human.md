---
title: Prefer session identity over inherited `CHITTY_ACTOR=human`
status: done
labels:
  - bug
created: 2026-11-27
---

## Description

In `src/chitty/actor.py`, `actor()` returns `CHITTY_ACTOR` unconditionally before checking `_SESSION_IDENTITIES`. When a person exports `CHITTY_ACTOR=human` in their shell and launches a coding agent (Claude Code, Pi, Codex, or Antigravity), the agent inherits `CHITTY_ACTOR=human` alongside its session identity variable, so `chitty whoami` and every write record `human` instead of the session's readable agent name.

Meanwhile, `chitty edit --human` (`src/chitty/cli.py:874-888`) currently works by temporarily setting `os.environ["CHITTY_ACTOR"] = "human"`, which would lose to a session identity variable once `actor()` prefers session identities over `CHITTY_ACTOR=human`.

Changes:

1. `src/chitty/actor.py` (`actor`):
   - Strip `CHITTY_ACTOR`. If non-empty and not `"human"`, return it immediately (so non-human overrides such as `chitty run`'s `run_actor` and test fixtures still take precedence over `_SESSION_IDENTITIES`).
   - Otherwise check `_SESSION_IDENTITIES` in order and return `_readable_name(source, identity)` for the first non-empty (after stripping) identity.
   - If no session identity is set and `CHITTY_ACTOR` stripped to `"human"`, return `"human"`. Otherwise raise `ChittyError` as today.
2. `src/chitty/store.py` (`Repo._edit_stored`) and `src/chitty/cli.py` (`edit`):
   - In `Repo._edit_stored`, compute `edit_actor = "human" if edit.human else actor()` and pass it to `claim_refusal`, `check_edit`, and the history/change actor assignment (keeping `Change.actor` as `None` when nothing changed).
   - Remove the temporary `os.environ["CHITTY_ACTOR"] = "human"` mutation and restoration in `src/chitty/cli.py`. Explicit `--human` edits now record `"human"` even when a session identity variable is set, without mutating `os.environ`.

Tests:

- `tests/test_actor.py`: Hypothesis property test over subsets of `_SESSION_IDENTITIES` (non-blank or blank), `"human"` with optional whitespace, and non-blank non-`"human"` `CHITTY_ACTOR` values, checking the three precedence rules above.
- `tests/test_cli.py` (`TestIdentity`): `chitty whoami` with `CHITTY_ACTOR=human` and a session identity variable prints the session's readable name rather than `human`.
- `tests/test_edit_human.py`: test `Repo.edit` with `Edit(..., human=True)` when `CHITTY_ACTOR` is unset and a session identity variable is set (records `human` directly), plus regression tests for `chitty edit --human` with a session identity variable set (both with `CHITTY_ACTOR=human` and with `CHITTY_ACTOR` unset) verifying History records `human` and `os.environ` is unchanged.

Out of scope: `pi_session_environment_missing`, `locks.py`, warning messages, and non-`edit` commands gaining a `--human` flag.

## Acceptance Criteria

- [x] `tests/test_actor.py` has the Hypothesis property test covering `CHITTY_ACTOR=human` with and without `_SESSION_IDENTITIES` and non-`"human"` `CHITTY_ACTOR` overrides; it fails before the `actor()` change and passes after it
- [x] `tests/test_cli.py` (`TestIdentity`) tests `chitty whoami` with `CHITTY_ACTOR=human` and a session identity variable (printing the session readable name rather than `human`), and `tests/test_edit_human.py` tests `Repo.edit` with `Edit(..., human=True)` when `CHITTY_ACTOR` is unset and a session identity variable is set (recording `human` directly); both fail before the change and pass after it
- [x] Regression tests: `tests/test_edit_human.py` checks `chitty edit --human` with a session identity variable set (both with `CHITTY_ACTOR=human` and with `CHITTY_ACTOR` unset) records `human` and leaves `os.environ` unchanged; existing tests in `tests/test_actor.py`, `tests/test_edit_human.py`, `tests/test_cli.py`, and `make check` pass

## Plan

Strengthen the CLI regression to check each edit history event independently, demonstrate it detects the reviewed mutation, then run checks and hand off.

## Notes

Before the fix, the new actor property, whoami, and direct human edit tests failed as expected; the CLI human regression passed.

Review failed (tests): The CLI human regression does not verify attribution independently for both overrides.
1: pass - The property test passes in `make check`; applying the test diff at the merge base and running `pytest -q tests/test_actor.py::TestActor::test_identity_precedence` fails with `human != brisk-coral-dormouse`.
2: pass - Both tests pass in `make check`; at the merge base `pytest -q tests/test_cli.py::TestIdentity::test_whoami_prefers_session_to_human tests/test_edit_human.py::TestHumanEdit::test_repo_human_edit_uses_human_actor` fails with `human != honest-ochre-adder` and `honest-ochre-adder != human`, respectively.
3: fail - `make check` passes (1355 tests), but the second subtest can match the first subtest's history entry rather than checking its own. In a temporary worktree, changing `edit_actor` to use `actor()` for human edits when `CHITTY_ACTOR` is unset still gives `pytest -q tests/test_edit_human.py::TestHumanEdit::test_cli_human_edit_preserves_environment_with_session`: `1 passed, 2 subtests passed`. Assert the new history event separately for each edit, or use independent tickets.

The strengthened CLI regression fails for the unset override when edit attribution is deliberately mutated to use the session actor, and passes with the fix restored.

Reviewed: The implementation meets the criteria; the earlier regression-test finding is resolved by checking each new history event independently.
1: pass - make check passes; applying the test diff at the merge base and running pytest tests/test_actor.py::TestActor::test_identity_precedence fails with human != brisk-coral-dormouse.
2: pass - make check passes; at the merge base pytest on TestIdentity::test_whoami_prefers_session_to_human and TestHumanEdit::test_repo_human_edit_uses_human_actor fails with human != honest-ochre-adder and honest-ochre-adder != human respectively.
3: pass - make check passes (1359 tests, 726 subtests); the CLI regression independently checks each new human history event and unchanged environment for both overrides.

## Summary

Session identities override inherited human attribution; explicit human edits retain human attribution without environment mutation. Regression checks now independently verify each CLI edit history event. make check passed.

## History

- 2026-11-27T08:48:57Z mellow-amber-wren → backlog
- 2026-11-27T08:48:58Z mellow-amber-wren: changed notes
- 2026-11-27T10:51:17Z eager-bronze-dormouse backlog → planning
- 2026-11-27T10:54:20Z eager-bronze-dormouse: changed title, labels, description, acceptance criteria
- 2026-11-27T10:54:20Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T10:57:08Z eager-bronze-dormouse: replaced notes; changed description, acceptance criteria
- 2026-11-27T10:57:08Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T10:57:16Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T10:59:54Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T10:59:54Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T11:00:08Z eager-bronze-dormouse planning → todo
- 2026-11-27T11:44:15Z friendly-hazel-urchin todo → doing
- 2026-11-27T11:47:59Z friendly-hazel-urchin: wrote the plan
- 2026-11-27T11:48:55Z friendly-hazel-urchin: changed notes
- 2026-11-27T11:53:59Z friendly-hazel-urchin: changed summary
- 2026-11-27T11:57:02Z friendly-hazel-urchin doing → review
- 2026-11-27T12:15:03Z nimble-coral-yellowhammer: changed acceptance criteria, notes
- 2026-11-27T12:15:03Z nimble-coral-yellowhammer review → doing
- 2026-11-27T12:40:41Z sunny-violet-crane: wrote the plan
- 2026-11-27T12:45:17Z sunny-violet-crane: changed notes, summary
- 2026-11-27T12:49:05Z sunny-violet-crane doing → review
- 2026-11-27T13:27:18Z tidy-coral-adder: changed notes; ticked acceptance criteria
- 2026-11-27T13:27:18Z tidy-coral-adder review → done
