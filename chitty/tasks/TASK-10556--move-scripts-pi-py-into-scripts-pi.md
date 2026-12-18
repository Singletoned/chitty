---
title: Move `scripts/pi_*.py` into `scripts/pi/`
status: done
created: 2026-12-17
moved_from: TASK-VBBK9P
---

## Description

The eight Pi session-analysis scripts (`pi_calls.py`, `pi_capture_prompt.py`, `pi_check.py`, `pi_coldstart.py`, `pi_commands.py`, `pi_reads.py`, `pi_tokens.py`, `pi_usage.py`) sit at the top of `scripts/`, making up half of it. They are still needed: Pi is the default agent, they run on current session files, `docs/reference.md` and `docs/plan/next-action-and-runner.md` point to `pi_tokens.py` for spend by model, and `docs/pi-token-usage.md` and open tickets such as `TASK-174` and `TASK-175` rely on re-running them.

Move all eight into `scripts/pi/`, dropping the now redundant `pi_` prefix (`scripts/pi/tokens.py`, `scripts/pi/calls.py`, and so on). Use `git mv` so history follows. Update every reference outside ticket files: `scripts/README.md` (the "Pi token analysis" section, including its example command), `docs/reference.md`, `docs/plan/next-action-and-runner.md`, and the usage line inside the capture-prompt script.

No new tests or property tests: this is a file move with no logic change, checked by the criteria below.

Out of scope: changing what the scripts do, adding tests, moving them into `src/chitty_dev/`, and editing ticket files (done and archived tickets record history; open tickets that only mention the scripts in passing can stay).

## Acceptance Criteria

- [x] `git grep -n 'pi_\(calls\|capture_prompt\|check\|coldstart\|commands\|reads\|tokens\|usage\)\.py' -- ':!chitty/'` prints nothing, and `ls scripts/pi/` lists the eight scripts without the `pi_` prefix.
- [x] On the committed branch, `git diff -M --name-status main -- scripts/` shows only renames into `scripts/pi/`: `R100` for seven scripts, and an `R` line for the capture-prompt script, whose only change is its usage line.

## Plan

Move the eight scripts with git mv, update the documented paths and capture usage line, then verify rename detection and run the project checks.

## Notes

### 2026-12-18T15:44:37Z open-navy-raven

Decided: criterion 2 also shows the required scripts/README.md modification -> retain that change, because the description explicitly requires updating its paths; the eight script entries are the specified renames.

### 2026-12-18T15:58:32Z golden-pearl-yellowhammer

Reviewed: make check passed.
1: pass - git grep found no old script names outside tickets; ls scripts/pi/ lists all eight renamed scripts.
2: pass - git diff -M --name-status main -- scripts/ shows seven R100 and capture_prompt R098; the only other entry is the explicitly required scripts/README.md update. Full diff confirms the capture script changes only its usage line.

## Summary

Moved all eight Pi analysis scripts into scripts/pi/ and updated their documented paths and capture usage. make check passed; git grep found no old paths outside tickets, and rename detection shows seven R100 and one R098.

## History

- 2026-12-17T23:26:02Z eager-white-puffin → to-plan
- 2026-12-17T23:26:25Z eager-white-puffin: renumbered from TASK-VBBK9P
- 2026-12-18T09:10:49Z plan-loop: changed owner
- 2026-12-18T09:10:49Z plan-loop to-plan → planning
- 2026-12-18T09:12:16Z plan-loop: changed title, description
- 2026-12-18T09:12:19Z plan-loop: changed acceptance criteria
- 2026-12-18T09:12:21Z plan-loop: changed acceptance criteria
- 2026-12-18T09:12:29Z plan-loop: changed description
- 2026-12-18T09:12:31Z plan-loop planning → cold-read
- 2026-12-18T09:13:02Z plan-loop: cold read
- 2026-12-18T09:13:03Z plan-loop cold-read → planning
- 2026-12-18T09:13:14Z plan-loop: changed acceptance criteria
- 2026-12-18T09:13:15Z plan-loop planning → cold-read
- 2026-12-18T09:13:44Z plan-loop: cold read
- 2026-12-18T09:13:45Z plan-loop cold-read → planning
- 2026-12-18T09:13:52Z plan-loop: changed acceptance criteria
- 2026-12-18T09:13:53Z plan-loop planning → cold-read
- 2026-12-18T09:14:17Z plan-loop: cold read
- 2026-12-18T09:14:19Z plan-loop cold-read → planning
- 2026-12-18T09:14:27Z plan-loop planning → to-approve
- 2026-12-18T09:14:53Z plan-loop: changed owner
- 2026-12-18T15:13:15Z human to-approve → todo
- 2026-12-18T15:39:25Z open-navy-raven todo → doing
- 2026-12-18T15:43:34Z open-navy-raven: ran work with agent_command
- 2026-12-18T15:43:50Z open-navy-raven: wrote the plan
- 2026-12-18T15:44:37Z open-navy-raven: changed notes, summary
- 2026-12-18T15:51:26Z open-navy-raven: changed owner
- 2026-12-18T15:51:26Z open-navy-raven doing → review
- 2026-12-18T15:58:04Z golden-pearl-yellowhammer: ran review with agent_command
- 2026-12-18T15:58:32Z golden-pearl-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-18T15:58:32Z golden-pearl-yellowhammer review → done
