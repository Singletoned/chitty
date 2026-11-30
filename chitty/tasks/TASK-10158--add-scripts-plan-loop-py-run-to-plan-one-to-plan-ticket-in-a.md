---
title: Add `scripts/plan_loop.py run` to plan one `to-plan` ticket in a Claude session
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10159
created: 2026-11-30
moved_from: TASK-GGBS64
---

## Description

First part of the planning loop (`epic:plan-loop`): a script that plans one `to-plan` ticket in its own Claude session, so a person only reads finished plans and answers questions. A script first (decided with the person, 2026-11-30); `chitty run --mode plan` is the long-term home.

`scripts/plan_loop.py run` works on the repository containing the current directory, in its main checkout (first path of `git worktree list`). It runs the `chitty` beside its own Python (`Path(sys.executable).parent`), as `chitty run` does, and puts that directory first on the agent's `PATH`. Every Chitty command it runs, and the agent, use `CHITTY_ACTOR=plan-loop`: Chitty refuses edits to a `planning` ticket from any actor but the one that claimed it (`claim_refusal` in `src/chitty/model.py`).

1. Claim the first unowned ticket from `chitty list -s to-plan --json`: `chitty edit <ID> -s planning --owner plan-loop`. None: say so and exit 3, as `chitty run` does when idle.
2. Make worktree `.worktrees/plan-loop-<id>` (lower-case ID) on new branch `plan/loop-<id>` from `main`.
3. Run there:
   - the words of `AGENT_COMMAND`, a module constant: `claude --model opus --permission-mode bypassPermissions --disallowedTools "Bash(git push *)"`; environment variable `PLAN_LOOP_AGENT_COMMAND` replaces it, split like a shell (`shlex.split`) (tests use a fake agent that reads the record path from the prompt);
   - then `--session-id <uuid4> --name "plan <ID>" -p <prompt>`.
4. Validate the record the agent wrote (criterion 2).

The prompt is `scripts/plan_loop_prompt.md`, with ticket ID, session ID, worktree and record path filled in, then `chitty guide plan`. It tells the agent: check the ticket against the code rather than trusting it; split if needed; cold-read with the `cold-reader` agent; stop and ask as soon as a decision belongs to the person; leave tickets owned by others alone; finish with one outcome and one record per ticket finished (split-off tickets included). Outcomes: `ready` (ticket in `to-approve`, plan branch landed with `chitty land`), `questions` (left in `planning`, nothing landed), `drop` (left in `planning` for the person).

Record: `var/plan-loop/<ID>.yaml` in the main checkout; add `/var/` to `.gitignore`. Required fields: `id`, `session`, `cwd` (the worktree), `outcome`, `summary` (3-5 plain sentences), `changes` (what changed from the original ticket and why), `cold_read` (one line), `questions` (list of strings). Later tickets add optional `answers` and `discuss`. Validate with a pure function `validate_record(data)`.

Add a short plan-loop section to `scripts/README.md`.

Out of scope (other `epic:plan-loop` tickets): `--loop` and the waiting limit, resuming after answers, the review page, joining a session by hand. The loop claims one ticket per session and never removes worktrees.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_claims_ticket_and_starts_session`: in a temporary repository with two unowned `to-plan` tickets and a fake agent, `run` claims only the first in `chitty list -s to-plan --json` order (status `planning`, owner `plan-loop`, actor `plan-loop`), starts the agent once in worktree `.worktrees/plan-loop-<id>` on branch `plan/loop-<id>` with `CHITTY_ACTOR=plan-loop`, `--session-id <uuid>` and a `-p` prompt naming the ticket and record path, and exits 0 after the agent writes a valid record. With no unowned `to-plan` ticket, `run` exits 3 and starts no agent.
- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_missing_or_invalid_record_fails_loudly`: `validate_record` refuses (property test with Hypothesis) any record missing a required field, with an empty `summary` or `changes`, with an unknown `outcome`, or whose `questions` is empty for outcome `questions` or non-empty otherwise; and when the agent writes no record or an invalid one, `run` exits non-zero naming the ticket and record path, leaving the ticket `planning` owned by `plan-loop`.

## Plan

Update the fake agent to append each invocation and assert exactly one invocation; verify the test rejects a duplicated agent call, then run formatting and checks.

## Notes

Review failed (tests): The session test does not establish that the agent starts exactly once.
1: fail - Make the fake agent append invocations and assert their count. In a temporary worktree I duplicated the agent subprocess call; `.venv/bin/python -m pytest -q <worktree>/tests/test_plan_loop.py::TestPlanLoopRun::test_claims_ticket_and_starts_session` still passed (1 passed), because the fake overwrites its log. Reversing ticket selection made the same test fail with the wrong worktree.
2: pass - `make check` passed (1471 tests); fault-injecting a no-op `validate_record` made `test_missing_or_invalid_record_fails_loudly` fail with `ValueError not raised`, and bypassing record validation made `test_agent_missing_or_invalid_record` fail for both missing and invalid records (`0 == 0`).

The updated invocation-count test failed with 2 != 1 when a duplicate agent subprocess was injected, and passed after restoring the runner.

Reviewed: `make check` passed (1471 tests).
1: pass - `test_claims_ticket_and_starts_session` passed; in a temporary merge-base worktree duplicating the agent invocation made it fail with `AssertionError: 2 != 1`, resolving the earlier review finding.
2: pass - The record tests passed; in a temporary merge-base worktree a no-op `validate_record` made `test_missing_or_invalid_record_fails_loudly` fail with `ValueError not raised`, and bypassing record validation made `test_agent_missing_or_invalid_record` fail for both modes with `0 == 0`.

## Summary

Added the single-ticket planning runner and validated records. Strengthened the session test to verify the agent starts exactly once; make check passed.

## History

- 2026-11-30T21:37:51Z vivid-khaki-otter → planning
- 2026-11-30T21:38:02Z vivid-khaki-otter: changed description
- 2026-11-30T21:38:54Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:39:13Z vivid-khaki-otter: changed description
- 2026-11-30T21:40:42Z vivid-khaki-otter: changed title, description, acceptance criteria
- 2026-11-30T21:42:24Z vivid-khaki-otter: changed description
- 2026-11-30T21:42:35Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:36Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-GGBS64
- 2026-11-30T22:03:53Z witty-umber-raven todo → doing
- 2026-11-30T22:06:29Z witty-umber-raven: wrote the plan
- 2026-11-30T22:11:18Z witty-umber-raven: changed summary; ticked acceptance criteria
- 2026-11-30T22:13:30Z witty-umber-raven doing → review
- 2026-11-30T22:19:18Z rosy-khaki-falcon: changed acceptance criteria, notes
- 2026-11-30T22:19:18Z rosy-khaki-falcon review → doing
- 2026-11-30T22:22:31Z nimble-khaki-ibis: wrote the plan
- 2026-11-30T22:25:07Z nimble-khaki-ibis: changed notes, summary
- 2026-11-30T22:25:17Z nimble-khaki-ibis: ticked acceptance criteria
- 2026-11-30T22:27:21Z nimble-khaki-ibis doing → review
- 2026-11-30T22:33:11Z sunny-navy-jay: changed notes
- 2026-11-30T22:33:11Z sunny-navy-jay review → done
