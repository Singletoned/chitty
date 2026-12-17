---
title: 'Title-only suggestion: keep its text on retitle'
status: todo
labels:
  - bug
created: 2026-12-17
moved_from: TASK-TWXR2W
---

## Description

A suggestion sent with only a title (`chitty suggest <project> "<title>"`, CLI or MCP) becomes a `backlog` ticket whose description is the placeholder `This ticket needs refining.` Triage often shortens the title, and then the sender's words survive only in Git history. TASK-10521 lost its long title this way, and its planner had to dig it out of agent transcripts.

Change `suggest` so that, when no description is given, the title is written as the suggestion's description, stored the same way a description is (trimmed, literal asterisks escaped). The pulled ticket then keeps the original wording in its description whatever its title becomes. A title that cannot be stored as a description (for example `# x`, which would become a heading) is refused with an error that asks for a description, and no file is written.

In scope: suggestions and observations written by `suggest` from now on.

Out of scope: suggestion files already waiting in inboxes; `chitty add -s backlog` without a description, which keeps the placeholder.

## Acceptance Criteria

- [ ] In `tests/test_property_inbox.py`, the Hypothesis properties `test_accepted_suggestion_pulls_with_the_same_title_and_description` and `test_observation_is_listed_and_never_pulled` (varying title and an optional description) expect a suggestion or observation with no description, or a blank one, to carry its title stored as a description: in the pulled ticket and in the observations list.
- [ ] Explicit examples in those tests show that title-only `a*b` and `Plain words` are accepted with their title as description, and that title-only `# x` raises an error asking for a description and leaves no file.
- [ ] `docs/plan/cli.md` says what a title-only suggestion's description is.

## History

- 2026-12-17T20:20:55Z able-zinc-jay → backlog
- 2026-12-17T20:20:55Z able-zinc-jay: changed notes
- 2026-12-17T20:22:25Z able-zinc-jay: changed labels
- 2026-12-17T20:22:28Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-TWXR2W
- 2026-12-17T20:30:10Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:46:12Z plan-loop: changed owner
- 2026-12-17T21:46:12Z plan-loop to-plan → planning
- 2026-12-17T21:47:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T21:48:01Z plan-loop planning → cold-read
- 2026-12-17T21:48:23Z plan-loop: cold read
- 2026-12-17T21:48:25Z plan-loop cold-read → planning
- 2026-12-17T21:48:35Z plan-loop: changed acceptance criteria
- 2026-12-17T21:48:38Z plan-loop planning → cold-read
- 2026-12-17T21:49:04Z plan-loop: cold read
- 2026-12-17T21:49:06Z plan-loop cold-read → planning
- 2026-12-17T21:49:09Z plan-loop planning → to-approve
- 2026-12-17T21:49:26Z plan-loop: changed owner
- 2026-12-17T23:16:09Z human to-approve → todo
