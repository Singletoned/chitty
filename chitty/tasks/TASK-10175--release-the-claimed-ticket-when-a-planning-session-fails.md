---
title: Release the claimed ticket when a planning session fails
status: done
labels:
  - epic:plan-loop
  - bug
created: 2026-12-01
---

## Description

When the agent command in `scripts/plan_loop.py run` exits non-zero, `run()` raises `CalledProcessError` (`check=True`). This leaves the ticket in `planning`, owned by `plan-loop`, with its worktree and branch. The loop never picks up a ticket it already owns, so the ticket stays stuck until someone releases it by hand.

Seen 2026-12-01: Claude hit its 5-hour usage limit as the TASK-66 session started. The worktree had no changes or commits and no record had been written. Someone released it by hand with `CHITTY_ACTOR=plan-loop chitty edit TASK-66 -s to-plan --owner ''` and then removed the worktree and branch.

Change `run()` in `scripts/plan_loop.py` to call the first agent session with `check=False` and, when it exits non-zero:

- If there is no record file at `var/plan-loop/<ID>.yaml` in the main checkout, `git status --porcelain --ignored` in the worktree is empty, and `git rev-list main..HEAD` in the worktree is empty: remove the worktree, delete the branch with `git branch -d plan/loop-<id>`, and only then run `chitty edit <ID> -s to-plan --owner ''` in the main checkout. If a removal fails, the claim stays in place.
- Otherwise keep the claim, worktree, branch and record.
- In both cases print one line to stderr, with no traceback, naming the ticket and the agent exit code, and return 1. When the claim is kept, the line also gives the command to continue: `cd <worktree> && <agent command> --resume <session>`, quoted with `shlex.quote` and `shlex.join`. Do not suggest `scripts/plan_loop.py resume`, because it needs a valid record.

A non-zero exit already stops `run --loop`, so a usage limit stops the loop rather than moving on to the next ticket.

Out of scope: a session that exits 0 without a valid record (it keeps failing loudly as now), failures in `resume_answered` (a record already exists there), and removing `.lock` files.

No property test: the agent is an external process and the cases are the small fixed set listed in the criteria. Add a failing mode to the fake agent in `PlanLoopCase.setUp` in `tests/test_plan_loop.py`.

Regression tests: `tests/test_plan_loop.py::TestPlanLoopRun::test_agent_missing_or_invalid_record`, `tests/test_plan_loop.py::TestPlanLoopRun::test_loop_repeats_until_non_zero`, `tests/test_plan_loop.py::TestPlanLoopRun::test_claims_ticket_and_starts_session`.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_failed_session_releases_clean_claim` passes: the fake agent exits 1 without a record or changes; `run --loop` starts the agent once, exits 1 with exactly one stderr line and no `Traceback`, and the ticket is `to-plan` with no owner, with its worktree directory and `plan/loop-<id>` branch gone.
- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_failed_session_with_work_keeps_claim` passes, with a subtest each for an uncommitted file in the worktree, a commit on the branch, and a written record before the agent exits 1: `run` exits 1, the ticket stays `planning` owned by `plan-loop`, the worktree remains, and stderr contains `--resume <session>` and the worktree path.

## Plan

Add fake-agent failure scenarios and prove the new tests fail, then release only untouched failed sessions and report safe resume commands for retained work. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-01T20:51:10Z friendly-zinc-urchin

Before the fix, both new tests failed: the clean case produced a traceback and all three retained-work subtests lacked a resume command. Decided: quiet Git worktree creation -> use git worktree add -q, because its progress message otherwise violates the single stderr line requirement.

### 2026-12-01T21:01:28Z vivid-dusky-ibis

Reviewed:
1: pass - make check passes; the new test on merge-base 68b82a132 fails with 18 stderr lines and CalledProcessError instead of one line.
2: pass - make check passes; the new test on merge-base 68b82a132 fails all file, commit and record subtests because stderr lacks the resume command. Regression tests also pass in make check.

### 2026-12-07T23:26:26Z plucky-dusky-kestrel

Triage, 2026-12-07 23:16 UTC: Claude hit its 5-hour usage limit during `TASK-10412` (confirmed in the session transcript). The plan loop released the claim back to `to-plan`, cleared the owner, and stopped with exit 1 as designed. The loop stop report is Sump occurrence `a65e71fff3a449a392a69afd842295f0`. No new Chitty bug found.

## Summary

Failed planning sessions release untouched claims after removing their worktree and branch; sessions with work retain the claim and print a quoted resume command. New failure tests failed before the fix and pass with it; make check passed.

## History

- 2026-12-01T17:43:23Z vivid-khaki-otter → to-plan
- 2026-12-01T18:09:04Z plan-loop: changed owner
- 2026-12-01T18:09:04Z plan-loop to-plan → planning
- 2026-12-01T18:09:55Z plan-loop: changed description, acceptance criteria
- 2026-12-01T18:09:55Z plan-loop planning → cold-read
- 2026-12-01T18:10:58Z plan-loop: changed description, acceptance criteria
- 2026-12-01T18:10:58Z plan-loop cold-read → planning
- 2026-12-01T18:11:00Z plan-loop planning → to-approve
- 2026-12-01T20:01:58Z human: changed owner
- 2026-12-01T20:01:58Z human to-approve → todo
- 2026-12-01T20:48:20Z friendly-zinc-urchin todo → doing
- 2026-12-01T20:50:34Z friendly-zinc-urchin: wrote the plan
- 2026-12-01T20:51:10Z friendly-zinc-urchin: changed notes
- 2026-12-01T20:53:45Z friendly-zinc-urchin: changed summary
- 2026-12-01T20:55:52Z friendly-zinc-urchin doing → review
- 2026-12-01T21:01:28Z vivid-dusky-ibis: changed notes; ticked acceptance criteria
- 2026-12-01T21:01:28Z vivid-dusky-ibis review → done
- 2026-12-07T23:26:26Z plucky-dusky-kestrel: changed notes
