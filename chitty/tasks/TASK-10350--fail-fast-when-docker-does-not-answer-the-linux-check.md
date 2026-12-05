---
title: Fail fast when Docker does not answer the Linux check
status: todo
labels:
  - bug
created: 2026-12-05
moved_from: TASK-MM8Q9K
---

## Description

Landing **Stop root search at the Git top level** (`TASK-10334`) on 2026-12-05 lost an hour after review passed. Its `.chitty/check.log` shows `sh scripts/check_linux.sh` was still waiting on the OrbStack Docker socket's `/_ping` when the runner killed it at 3600 seconds. The log does not establish why the daemon was unresponsive. Sump occurrence: `887293b1528a4e7f99be7d1818408c82`.

In `scripts/check_linux.sh`, add a short, bounded Docker readiness check before building. If Docker is unavailable or does not respond, exit nonzero with a message that tells the operator to check the Docker service or context. Keep the existing timeout for the actual build and Linux checks; no changes to runner status handling. The readiness check must work on macOS and Linux.

## Acceptance Criteria

- [ ] Regression test: run the script with a fake Docker CLI on PATH that hangs on daemon access. Verify the script exits nonzero within a short test deadline, prints an actionable Docker error, and never starts the build. No real Docker service is required.

## Notes

### 2026-12-05T04:13:42Z able-umber-puffin

Second occurrence on 2026-12-05: **Plan loop: plan tickets on their own branch** (`TASK-10336`) passed review but lost another hour in landing. Its `.chitty/check.log` shows `sh scripts/check_linux.sh` still waiting on `/_ping` at the OrbStack Docker socket when the runner killed it at 3600 seconds. Sump occurrence: `ea503f253dc8456bb310e82cbcb4ea6c`. The reason Docker did not answer is still unknown. Retrying landing without another review is tracked separately in `TASK-10265`.

## History

- 2026-12-05T02:56:53Z brisk-navy-zander → todo
- 2026-12-05T02:56:58Z brisk-navy-zander: renumbered from TASK-MM8Q9K
- 2026-12-05T04:13:42Z able-umber-puffin: changed notes
