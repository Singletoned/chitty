---
title: Make the coverage floor repeatable across work and review
status: backlog
labels:
  - bug
  - epic:TASK-10152
created: 2026-12-14
moved_from: TASK-Z53DDS
---

## Description

The review check for `TASK-10477` passed all 2,023 tests and 767
subtests but hit the exact coverage floor: 93.3689299372249% versus
93.37714863498483% on `main`. The saved passing record for the same
`src` and `tests` tree hashes had 93.38336099285662%. The reports agree on
statement and branch totals and on covered branches, but the review
covered 9,331 statements versus 9,333 in the saved record. This shows
variation for identical source and test trees, not what caused it.

Identify the two statements and the conditions that change their measured
coverage. Make `make test` repeatable across work and review, and verify
that the floor still rejects a real coverage drop. Keep the strict floor
from `TASK-10504`; do not lower or remove the saved baseline as a workaround.

Evidence: `.git/chitty/run/TASK-10477-20261214223853981262Z.log`,
`.worktrees/task-10477/tmp/coverage.json` (may be overwritten on retry),
and the `d38f1a7f5998d72c96670ae4975b7f3696e4602c-090b9858a4142ac72c88d5ce275f233f883fd75d.json`
record under `.git/chitty/coverage/`.

## History

- 2026-12-14T22:43:12Z zesty-navy-yellowhammer → backlog
- 2026-12-14T22:43:38Z zesty-navy-yellowhammer: renumbered from TASK-Z53DDS
