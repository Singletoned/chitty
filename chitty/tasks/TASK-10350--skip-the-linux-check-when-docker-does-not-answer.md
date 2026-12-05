---
title: Skip the Linux check when Docker does not answer
status: done
labels:
  - bug
created: 2026-12-05
moved_from: TASK-MM8Q9K
---

## Description

Landing **Stop root search at the Git top level** (`TASK-10334`) on 2026-12-05 lost an hour after review passed. Its `.chitty/check.log` shows `sh scripts/check_linux.sh` was still waiting on the OrbStack Docker socket's `/_ping` when the runner killed it at 3600 seconds. Two more landings did the same that night. The macOS power log shows the Mac was only in DarkWake from about 22:00 to 08:35 UTC, and OrbStack's VM stays suspended until a full wake. Sump occurrence: `887293b1528a4e7f99be7d1818408c82`.

The Linux check is optional (decided with the person, 2026-12-05): if Docker is not available, skip it and succeed; if Docker is available and the build or tests fail, fail.

In `scripts/check_linux.sh`, add a short, bounded Docker readiness check (10 seconds) before building. If Docker is missing, fails or does not respond, print to stderr that the Linux check is skipped and how to fix Docker (check the service or context), then exit 0 without building. Keep the existing behaviour for the actual build and Linux checks. No changes to runner status handling. The readiness check must work on macOS and Linux.

## Acceptance Criteria

- [x] Tests in `tests/test_check_linux_script.py`, each with a fake Docker CLI on `PATH` and no real Docker: when `docker info` hangs or exits nonzero, the script exits 0 within a short test deadline, prints that it is skipping the Linux check with an actionable Docker message, and never starts the build; when `docker info` succeeds and the build fails, the script exits nonzero after starting the build.

## Plan

Run the 10-second docker info readiness check; on failure print the skip message and exit 0. Test with fake Docker CLIs, verify the skip tests fail against the old script, then run the checks.

## Notes

### 2026-12-05T04:13:42Z able-umber-puffin

Second occurrence on 2026-12-05: **Plan loop: plan tickets on their own branch** (`TASK-10336`) passed review but lost another hour in landing. Its `.chitty/check.log` shows `sh scripts/check_linux.sh` still waiting on `/_ping` at the OrbStack Docker socket when the runner killed it at 3600 seconds. Sump occurrence: `ea503f253dc8456bb310e82cbcb4ea6c`. The reason Docker did not answer is still unknown. Retrying landing without another review is tracked separately in `TASK-10265`.

### 2026-12-05T04:35:04Z able-umber-puffin

Decided: readiness deadline -> 10 seconds using Python subprocess timeout, because Python is already required by this project and GNU timeout is not portable to macOS.

### 2026-12-05T05:00:09Z able-umber-puffin

Regression test failed against the original script with a 15-second TimeoutExpired; after the fix all three fake Docker tests passed.

### 2026-12-05T05:06:55Z kind-maroon-vole

Reviewed: Docker readiness check is bounded and reports an actionable error before building.
1: pass - `.venv/bin/python -m pytest tests/test_check_linux_script.py -q` passed all 3 tests, including the hanging fake Docker regression; `make check` passed.

### 2026-12-05T05:07:14Z kind-maroon-vole

Review failed (integration): after rebasing onto `main`, the landing check failed: landing check exited with status 1; output in `.chitty/check.log`

```text
# chitty landing check: sh scripts/check_linux.sh
Docker readiness check failed: Command '['docker', 'info']' timed out after 10 seconds. Check the Docker service or context.
# exit 1
```

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10350`

### 2026-12-05T05:11:57Z eager-zinc-ibis

Docker readiness still times out after 10 seconds; restore the Docker service or select a working context before retrying landing.

### 2026-12-05T07:06:57Z rosy-silver-puffin

Third occurrence on 2026-12-05: **Let the author withdraw a ticket from review** (`TASK-10338`) passed review, then its landing `sh scripts/check_linux.sh` spent 3600 seconds waiting for `/_ping` on the OrbStack Docker socket before the runner timed out. Evidence: `.worktrees/task-10338/.chitty/check.log`; Sump occurrence `20e3372379b44344a5ce89859cd18b68`. This is the same failure as the two earlier landings; the log does not establish why Docker was unresponsive.

### 2026-12-05T09:01:39Z mellow-ginger-raven

Changed by the person's decision, 2026-12-05: the Linux check is a nice-to-have, so unavailable Docker now skips it with exit 0, and a failing build or test with Docker up still fails. Implemented in `9bfdffb44`; with the old script, the two skip tests fail (exit 1), and all three pass with the change. `make check` passes. `AGENTS.md` documents the rule.

### 2026-12-05T09:04:52Z intrepid-lilac-dormouse

Reviewed: Docker readiness skips unavailable Docker and preserves build failures.
1: pass - `../../.venv/bin/python -m pytest tests/test_check_linux_script.py -q` passed all 3 tests; in a temporary merge-base worktree the same command failed all 3 (hang timed out at 15 seconds, unavailable Docker exited 1, ready Docker lacked the info call). `make check` passed.

## Summary

The Linux check skips and succeeds when Docker is missing or does not answer within 10 seconds, and still fails when Docker is up and the build or tests fail. Fake-Docker tests cover hanging, failing and ready Docker; make check passes.

## History

- 2026-12-05T02:56:53Z brisk-navy-zander → todo
- 2026-12-05T02:56:58Z brisk-navy-zander: renumbered from TASK-MM8Q9K
- 2026-12-05T04:13:42Z able-umber-puffin: changed notes
- 2026-12-05T04:13:57Z able-umber-puffin todo → doing
- 2026-12-05T04:35:04Z able-umber-puffin: changed notes; wrote the plan
- 2026-12-05T05:00:09Z able-umber-puffin: changed notes, summary
- 2026-12-05T05:02:45Z able-umber-puffin: changed owner
- 2026-12-05T05:02:45Z able-umber-puffin doing → review
- 2026-12-05T05:06:55Z kind-maroon-vole: changed notes; ticked acceptance criteria
- 2026-12-05T05:06:55Z kind-maroon-vole review → done
- 2026-12-05T05:07:14Z kind-maroon-vole: changed notes
- 2026-12-05T05:07:14Z kind-maroon-vole done → doing
- 2026-12-05T05:11:57Z eager-zinc-ibis: changed notes, summary
- 2026-12-05T05:11:57Z eager-zinc-ibis doing → blocked
- 2026-12-05T07:06:57Z rosy-silver-puffin: changed notes
- 2026-12-05T09:01:39Z mellow-ginger-raven: changed owner, description, acceptance criteria, notes, summary; wrote the plan
- 2026-12-05T09:01:39Z mellow-ginger-raven blocked → review
- 2026-12-05T09:01:54Z mellow-ginger-raven: changed title
- 2026-12-05T09:04:52Z intrepid-lilac-dormouse: changed notes; ticked acceptance criteria
- 2026-12-05T09:04:52Z intrepid-lilac-dormouse review → done
