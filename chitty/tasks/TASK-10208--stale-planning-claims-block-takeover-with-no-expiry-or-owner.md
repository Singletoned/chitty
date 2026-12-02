---
title: Stale planning claims block takeover with no expiry or owner check
status: backlog
created: 2026-12-02
---

## Description

In shelfpath, TASK-1 and TASK-7 were claimed for planning by actors (golden-zinc-raven on 2026-11-23, plucky-pearl-jay) whose sessions had long ended. Every edit by a new agent was refused with 'is being planned by X; leave it alone, or release it with chitty edit -s to-plan --note'. The only way in was to release to to-plan and immediately reclaim (two commits and a History entry) on the user's say-so that no one else was active. Suggest: show the claim's age in the refusal, and offer a single takeover command (e.g. chitty edit ID --take-over --note <reason>) that records who took over from whom. Also: 'chitty guide cold-read' refuses on a todo ticket, which is right, but my slip of moving tickets to todo before the cold read meant four reader agents ran without the guide; 'chitty edit -s todo' could warn when the ticket has never been through cold-read.

## Notes

### 2026-12-02T15:48:14Z kind-ebony-gannet

Suggestion origin: shelfpath

## History

- 2026-12-02T15:48:13Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:14Z kind-ebony-gannet: changed notes
