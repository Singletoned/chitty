---
title: Use fewer subprocesses in the Hypothesis profile test
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

`tests/test_hypothesis_profile.py::test_examples_and_database` starts 18 Python processes: 6 cases, each with 2 probe runs and 1 database probe. It takes about 3 s alone but about 19 s under parallel load.

It protects something real: `make test` must repeat exactly, and must not pick up Hypothesis's own `ci` profile when `CI` is set. One subprocess per case (6) could run the probe twice and report the database setting. Check that running the probe twice in one process still tells repeatable profiles from random ones; if not, keep the second process for the cases that need it.

## History

- 2026-12-03T23:00:25Z zesty-jade-newt → to-plan
- 2026-12-04T09:31:52Z plan-loop: changed owner
- 2026-12-04T09:31:52Z plan-loop to-plan → planning
