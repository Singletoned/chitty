---
title: Detect when the check step itself dirties the ticket worktree
status: planning
created: 2026-11-28
---

## Description

In circuitry on 2026-11-27, five tickets (CIRCUIT-108, 109, 110, 112, and earlier ones) went to `blocked` or `error` with "pre-existing uncommitted chitty.toml change". The change was not pre-existing: `main`'s `chitty.toml` was not taidy-formatted (commit `ed753b2` added a `review_model` line without reformatting), and the configured check (`make check`, which runs `taidy .`) re-aligned its comments in every ticket worktree. Chitty then refused the review transition because the worktree was dirty, and workers (forbidden to touch `chitty.toml`) burned 5 continuations each asking a human for help.

What would have prevented it: after running `setup`/`check`, if the worktree has new changes that the agent did not make, report "the check command modified <files>; main is probably not formatted" instead of a generic dirty-worktree refusal. Better still, before starting any ticket, run the check's formatter on `main` (or verify `main` is clean after check) and refuse to start tickets with a clear error.

## Notes

Suggestion origin: circuitry

## History

- 2026-11-28T13:02:03Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:03Z mellow-pearl-adder: changed notes
- 2026-11-28T20:08:39Z mellow-pearl-adder backlog → planning
