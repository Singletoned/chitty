---
title: Release the claimed ticket when a planning session fails
status: planning
labels:
  - epic:plan-loop
  - bug
owner: plan-loop
created: 2026-12-01
---

## Description

When the agent command in `scripts/plan_loop.py run` exits non-zero, `run` raises `CalledProcessError` and leaves the ticket in `planning`, owned by `plan-loop`, with its worktree, branch and `.lock` file. The loop never picks up a ticket it already owns, so the ticket is stuck until someone releases it by hand.

Seen 2026-12-01: Claude hit its 5-hour usage limit ("You've hit your 5-hour limit · resets 5:40pm") as the TASK-66 session started. The worktree had no changes or commits and no record had been written. It was released by hand with `CHITTY_ACTOR=plan-loop chitty edit TASK-66 -s to-plan --owner ''`, then removing the worktree, the branch and `var/plan-loop/TASK-66.lock`.

Wanted: if the session fails and wrote no record, and the worktree has no changes or commits beyond `main`, return the ticket to `to-plan` with no owner, remove the worktree and branch, and exit non-zero with a one-line message, so that `--loop` stops. If the session did leave work, keep the claim and the worktree and print the `resume` command. A usage limit should stop the loop, not move on to the next ticket.

## History

- 2026-12-01T17:43:23Z vivid-khaki-otter → to-plan
- 2026-12-01T18:09:04Z plan-loop: changed owner
- 2026-12-01T18:09:04Z plan-loop to-plan → planning
