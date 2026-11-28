---
title: Clear the escalation owner when an escalated ticket is replanned
status: planning
created: 2026-11-28
---

## Description

In echonomicon, TASK-217 was escalated after 3 failed reviews (status blocked, owner set to human). A planner then rewrote it and moved it blocked -> cold-read -> planning -> todo, but owner: human stayed, so the ticket sat in todo looking like human work (chitty list showed the human icon) although it needed none. Prevent: when a ticket leaves blocked for planning or todo, clear an owner of human that the escalation set, or have chitty check warn on status todo with owner human for a non-HUMAN ticket. Also: chitty edit from main refused with 'latest committed version is on branch task-217; run Chitty in worktree ...', which was clear and helpful.

## Notes

Suggestion origin: echonomicon

## History

- 2026-11-28T13:02:05Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:05Z mellow-pearl-adder: changed notes
- 2026-11-28T18:26:57Z witty-white-ibis backlog → planning
