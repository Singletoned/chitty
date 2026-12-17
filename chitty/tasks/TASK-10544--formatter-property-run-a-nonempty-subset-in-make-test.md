---
title: 'Formatter property: run a nonempty subset in `make test`'
status: todo
created: 2026-12-17
moved_from: TASK-PHVRWZ
---

## Description

`tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed`
checks that moving a ticket to `review` commits exactly the files the
configured `format_command` changed, as one `Format with` commit. It uses
`max_examples=examples(8)`, which is one example under the `check` profile that
`make test` uses. That one derandomised example is `autocommit=False,
subset=set()`: the formatter changes nothing, so the test passes even if the
store never makes the `Format with` commit (the code after
`commands.run_logged("format", ...)` in `src/chitty/store.py`). Only
`make thorough` reaches a nonempty subset.

Make `make test` always run this property with at least one nonempty subset,
for example with Hypothesis `@example` cases. Keep the generated examples.

Out of scope: other property tests, and the example-count scaling in
`tests/__init__.py`.

## Acceptance Criteria

- [ ] With `TEST_TIER=check`, `tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed` fails when the `Format with` commit in `src/chitty/store.py` is temporarily removed, and passes with it in place.

## History

- 2026-12-17T20:20:50Z able-zinc-jay → backlog
- 2026-12-17T20:20:50Z able-zinc-jay: changed notes
- 2026-12-17T20:22:34Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-PHVRWZ
- 2026-12-17T20:30:51Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:22:28Z plan-loop: changed owner
- 2026-12-17T22:22:28Z plan-loop to-plan → planning
- 2026-12-17T22:36:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T22:36:56Z plan-loop: changed title
- 2026-12-17T22:36:57Z plan-loop planning → cold-read
- 2026-12-17T22:37:17Z plan-loop: cold read
- 2026-12-17T22:37:18Z plan-loop cold-read → planning
- 2026-12-17T22:37:28Z plan-loop planning → to-approve
- 2026-12-17T22:37:44Z plan-loop: changed owner
- 2026-12-17T23:15:14Z human to-approve → todo
