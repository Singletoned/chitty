---
title: Same work process for humans and agents (parent)
status: todo
labels:
  - parent
  - untestable
created: 2026-12-02
moved_from: TASK-VQAEEE
---

## Description

The person decided (2026-12-02): the process of work should be as similar as possible for humans and agents. A command that does a step for a human can do it for an agent too. Order of preference: automation > agent > human.

This is a parent with no work of its own. The review it asked for was done on 2026-12-03 by reading the guides, runner, landing code and planning scripts. Each step still done by hand has a ticket labelled `epic:TASK-10260` (`chitty list --by-epic`), or one named below. Close this when they are all done or dropped.

- Work: `chitty worktree` is done (`TASK-10236`, `TASK-10282`) and the guides follow (`TASK-10283`). Claiming and rebasing hand-started work: new ticket.
- Review: preparing the branch by hand: new ticket. Temporary merge-base worktrees: `TASK-10290`, `TASK-10294`.
- Land: ticket branches are done (`TASK-10075`). `hotfix/` branches, and removing landed `plan/` worktrees: new tickets. Failed landings: `TASK-10265`.
- Plan: the loop moves into `chitty run` under `TASK-10157`. Searching archived tickets: new ticket.
- Cold read: `chitty cold-read` exists; its status moves, and this repository's setting: new tickets.
- Repair: finding a lost review branch: new ticket.
- Inbox triage: `TASK-635`, `TASK-10162`. Error triage already runs inside `chitty run`.
- Runner setup: `TASK-10217`, `TASK-10298`, `TASK-10299`, `TASK-10300`, `TASK-331`.

Out of scope: building the commands here.

## History

- 2026-12-02T17:14:09Z kind-ebony-gannet → to-plan
- 2026-12-02T17:14:15Z kind-ebony-gannet: renumbered from TASK-VQAEEE
- 2026-12-03T20:23:56Z plan-loop: changed owner
- 2026-12-03T20:23:56Z plan-loop to-plan → planning
- 2026-12-03T20:26:42Z plan-loop: changed labels, owner, description
- 2026-12-03T20:26:42Z plan-loop planning → to-approve
- 2026-12-03T22:50:09Z human: changed owner
- 2026-12-03T22:50:09Z human to-approve → todo
