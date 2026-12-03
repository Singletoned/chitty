---
title: Plot each test's utility against its run time
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
depends_on:
  - TASK-10169
created: 2026-12-01
moved_from: TASK-ES3JF5
---

## Description

The person wants to see, for every test, how useful it is against its median run time, to decide which tests stay in `make check`, which leave it (`TASK-593`) and which can be deleted (`TASK-10168`). Useful means it tells us a lot or protects critical code; a slow test of an obscure corner case is a candidate for deletion.

Data available on 2026-12-01: 356 JUnit reports in `.git/chitty/test-runs/` (`make check` and `make test`, since 2026-11-28; `TASK-591`), giving per-test times and outcomes. Only 17 runs had a failure; 213 of 1501 tests ever failed, almost always in bursts at one commit. Reports are named after `HEAD` even when the working tree has uncommitted changes, so a test that fails then passes at one commit cannot yet be told apart as flaky (same code, different result) or useful (it caught a change, which was then fixed). Recording a hash of the working tree in each report would fix that.

Questions to settle while planning: how to measure utility (candidates: failures caught on changed code, lines only this test covers via `coverage` dynamic contexts, coverage of code the person calls critical), and the output (a plot in `tmp/`).

## Notes

Person, 2026-12-01: measure utility as both (1) failures a test caught on changed code, using the working-tree hash from `TASK-10169`, and (2) lines only this test covers, from `coverage` dynamic contexts. Plot both against median time.

## History

- 2026-12-01T15:09:37Z plan-loop → to-plan
- 2026-12-01T15:09:45Z plan-loop: changed description
- 2026-12-01T15:09:49Z plan-loop: renumbered from TASK-ES3JF5
- 2026-12-01T15:16:51Z plan-loop: changed dependencies, notes
- 2026-12-03T10:57:19Z plan-loop: changed owner
- 2026-12-03T10:57:19Z plan-loop to-plan → planning
