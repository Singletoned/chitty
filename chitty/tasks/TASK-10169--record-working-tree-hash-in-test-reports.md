---
title: Record working-tree hash in test reports
status: planning
labels:
  - epic:TASK-10152
priority: first
owner: plan-loop
created: 2026-12-01
moved_from: TASK-GZP2JD
---

## Description

Decided with the person, 2026-12-01, very high priority: each JUnit report that `make check` and `make test` save in `.git/chitty/test-runs/` (`Makefile`, `TASK-591`) must say exactly which code it tested. Today the file name gives only `HEAD`'s short commit, even when the working tree has uncommitted changes. So a test that fails and then passes at one commit cannot be told apart as flaky (same code, different result) or useful (it caught a change that was then fixed). Of 213 tests that failed between 2026-11-28 and 2026-12-01, 207 look like that.

Record a hash of the working tree as tested, including uncommitted and untracked files that Git does not ignore. One way: `git add -A` into a temporary index (`GIT_INDEX_FILE`), then `git write-tree`. A clean tree then gives the same hash as `HEAD^{tree}`. While planning, decide where it goes: in the file name, or as a JUnit property, which leaves the name pattern that `TASK-592`'s `scripts/test_timings.py` parses unchanged. Old reports have no hash; readers must treat them as unknown, not as clean.

`TASK-10167` (utility against time) needs this to count failures caught on changed code.

## History

- 2026-12-01T15:16:48Z plan-loop → to-plan
- 2026-12-01T15:16:53Z plan-loop: renumbered from TASK-GZP2JD
- 2026-12-01T16:40:06Z plan-loop: changed owner
- 2026-12-01T16:40:06Z plan-loop to-plan → planning
