---
title: 'Cross-project sends: state the need, receiver plans'
status: todo
labels:
  - untestable
  - epic:cross-project
  - owner:agy
priority: medium
created: 2026-12-16
moved_from: TASK-BG6Q2Q
---

## Description

When an agent sends work to another project (`chitty insist` or `chitty suggest`), nothing tells it how much to write. Agents in `echonomicon` have sent fully worked proposals: designs, file names and steps for code they cannot see (for example `make-mate` `TASK-NZ7QD5`). The receiver re-plans anyway, since a request arrives in `to-plan` and a suggestion in `backlog`, and the sender's guesses cost both sides time.

Tell senders to write a short summary instead: what they need, why, and the evidence (an error, a command, what it blocks). Planning, criteria and design belong to the receiving project.

Where it goes:

- `src/chitty/guide.md`: the `chitty insist` line, and the `chitty suggest` line if it fits in a few words. This guide is read in every session, so add one short clause, not a new paragraph, and cut words elsewhere in those lines if you can.
- The `--help` text of `chitty insist` and `chitty suggest` (and the matching MCP tool descriptions in `src/chitty/mcp.py`, if they exist).
- `docs/plan/cli.md`, the line on `suggest` and `insist`: record the decision.

Out of scope: any length limit or check on descriptions (a fixed limit would refuse valid long evidence); changing what `inbox --pull` creates; editing the managed block in `AGENTS.md`, which `chitty init` refreshes after landing.

## History

- 2026-12-16T20:55:03Z golden-white-urchin → backlog
- 2026-12-16T20:55:04Z golden-white-urchin: changed notes
- 2026-12-16T20:59:32Z golden-white-urchin: changed title, labels, priority
- 2026-12-16T20:59:32Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-BG6Q2Q
- 2026-12-17T11:23:02Z plan-loop: changed owner
- 2026-12-17T11:23:02Z plan-loop to-plan → planning
- 2026-12-17T11:24:46Z plan-loop: changed title, description
- 2026-12-17T11:24:51Z plan-loop: replaced notes
- 2026-12-17T11:24:52Z plan-loop planning → cold-read
- 2026-12-17T11:25:15Z plan-loop: cold read
- 2026-12-17T11:25:17Z plan-loop cold-read → planning
- 2026-12-17T11:25:21Z plan-loop planning → to-approve
- 2026-12-17T11:25:37Z plan-loop: changed owner
- 2026-12-17T17:35:41Z human: changed owner
- 2026-12-17T17:35:41Z human to-approve → todo
