---
title: '`chitty land` message: cap IDs, keep commit subjects'
status: todo
priority: low
created: 2026-12-12
moved_from: TASK-T38SDC
---

## Description

`land` in `src/chitty/land.py` squashes a `plan/` or ticket branch into one commit with the subject `chitty: plan <every changed ticket ID>` and no body. A branch that also ran a bulk fix lists dozens of IDs, which makes the subject unreadable, and the branch's own commit messages (for example `chitty: migrate legacy owner keys to labels`) are lost.

Change the squash commit message:

- Subject: `chitty: plan ` then the sorted changed IDs, at most `LAND_SUBJECT_ID_LIMIT` (a module constant, 5) of them; when there are more, the first 5 followed by ` and <K> more`, for example `chitty: plan TASK-1, TASK-2, TASK-3, TASK-4, TASK-5 and 62 more`.
- Body (after a blank line): the first line of each branch commit left after the rebase (non-merge, oldest first), one per line, each distinct line once. No body when there are no subjects.

The subject does not try to pick out the "really" planned tickets; the body carries the branch's intent (its `chitty: edit <ID> <title>` and other commit lines).

Build the message in a pure function `land_message(ticket_ids: Sequence[str], subjects: Sequence[str]) -> str` in `src/chitty/land.py`; `ticket_ids` is never empty (`land` already refuses an empty diff). In `land`, read the subjects with `git.branch_commits(root, base)` (it excludes merges and accepts a SHA) right after the rebase, before `repo.renumber_provisional()` (which may autocommit its own renumbering), then pass the message to `git commit -m`.

Out of scope: classifying tickets as planned versus mechanically changed; having `chitty land` run `chitty fix` itself (landing a bulk fix inside a plan commit is what caused this).

Regression tests: `tests/test_land.py::test_land_tickets` (subject for 1–3 IDs is unchanged).

## Acceptance Criteria

- [ ] Hypothesis property test `tests/test_land.py::test_land_message` varies unique IDs (1–20) and subjects (0–10, with repeats): subject names the first `min(5, n)` sorted IDs, adds `and <n-5> more` only when n > 5, body lists distinct subjects once in first-seen order.
- [ ] `tests/test_land.py::test_land_tickets` also asserts the landed commit body (`git log -1 --format=%b`, stripped) equals `tickets`, the branch commit's subject.

## History

- 2026-12-12T11:18:00Z plucky-zinc-wren → backlog
- 2026-12-12T11:18:00Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:20Z plucky-zinc-wren: changed title, priority
- 2026-12-12T11:20:20Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-T38SDC
- 2026-12-12T12:13:25Z plan-loop: changed owner
- 2026-12-12T12:13:25Z plan-loop to-plan → planning
- 2026-12-12T12:14:26Z plan-loop planning → cold-read
- 2026-12-12T12:14:48Z plan-loop: cold read
- 2026-12-12T12:14:49Z plan-loop cold-read → planning
- 2026-12-12T12:15:00Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-12T12:15:02Z plan-loop planning → cold-read
- 2026-12-12T12:15:23Z plan-loop: cold read
- 2026-12-12T12:15:24Z plan-loop cold-read → planning
- 2026-12-12T12:15:34Z plan-loop: changed description, acceptance criteria
- 2026-12-12T12:15:36Z plan-loop planning → cold-read
- 2026-12-12T12:16:02Z plan-loop: cold read
- 2026-12-12T12:16:03Z plan-loop cold-read → planning
- 2026-12-12T12:16:11Z plan-loop: changed description
- 2026-12-12T12:16:12Z plan-loop planning → cold-read
- 2026-12-12T12:16:33Z plan-loop: cold read
- 2026-12-12T12:16:34Z plan-loop cold-read → planning
- 2026-12-12T12:16:38Z plan-loop planning → to-approve
- 2026-12-12T15:04:32Z human to-approve → todo
- 2026-12-12T17:05:58Z lively-bronze-quail: changed owner
