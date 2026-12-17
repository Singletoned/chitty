---
title: 'Guide: do not change other projects; send work'
status: todo
labels:
  - epic:cross-project
  - untestable
  - owner:agy
depends_on:
  - TASK-10506
created: 2026-12-17
moved_from: TASK-DCZXB9
---

## Description

An agent working in one project sometimes changes another project's files or repository directly (filed from the `cv` project). The person's words: "Projects should be discouraged from directly interfering with each other, and should use chitty to send work to each other." Direct edits skip the other project's planning, review and runner, and can collide with its own agents.

The shared guide, `src/chitty/guide.md`, says to use `chitty insist` when a ticket needs another project's work, but never says not to make the change yourself.

Change: in `src/chitty/guide.md`, tell agents not to change another project's files or repository, unless the person asks them to, and to send the work with `chitty insist` (or `chitty suggest` for optional work) instead. Merge it into the existing `chitty insist` line as one short clause. This guide reaches every session in every project, so add no new paragraph, and cut words elsewhere in that line if you can.

This depends on TASK-10506, which rewrites the same line; edit it after that lands so the line stays one coherent sentence.

Out of scope: any check or refusal in the CLI (Chitty cannot see where an agent writes); reading another project's files; the role guides in `src/chitty/roles/`; editing the managed block in `AGENTS.md`, which `chitty init` refreshes after landing.

## Notes

### 2026-12-17T20:20:57Z able-zinc-jay

Suggestion origin: /Users/singletoned/src/singletoned/cv

## History

- 2026-12-17T20:20:57Z able-zinc-jay → backlog
- 2026-12-17T20:20:57Z able-zinc-jay: changed notes
- 2026-12-17T20:22:35Z able-zinc-jay: changed title, labels, description
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DCZXB9
- 2026-12-17T20:30:57Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:02:36Z plan-loop: changed owner
- 2026-12-17T22:02:36Z plan-loop to-plan → planning
- 2026-12-17T22:03:19Z plan-loop: changed title, labels, dependencies, description
- 2026-12-17T22:03:25Z plan-loop planning → cold-read
- 2026-12-17T22:03:47Z plan-loop: cold read
- 2026-12-17T22:03:49Z plan-loop cold-read → planning
- 2026-12-17T22:03:53Z plan-loop planning → to-approve
- 2026-12-17T22:06:33Z plan-loop: changed owner
- 2026-12-17T23:10:03Z human: changed owner
- 2026-12-17T23:10:03Z human to-approve → todo
