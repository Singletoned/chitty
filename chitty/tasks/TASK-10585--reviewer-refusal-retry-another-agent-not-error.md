---
title: 'Reviewer refusal: retry another agent, not `error`'
status: planning
labels:
  - epic:agent-refusals
priority: medium
created: 2026-12-21
moved_from: TASK-P8VF5N
---

## Description

Need: when a review agent declines to review on policy grounds (not a defect in the ticket), `chitty run` should retry the review with a different configured agent/model, or mark it as needing another reviewer, rather than setting the ticket to `error`.

Why: in echonomicon, TASK-280 (remove invites) was implemented and passed `mate check`, but the runner's reviewer (`openai-codex/gpt-6.1-terra`) exited after 4s with "The review involves removing a cryptographic credential check. Another reviewer should assess". The runner set the ticket to `error`; `chitty run --errors` would start a repair agent, but nothing needs repairing. Because TASK-280 blocks others, `chitty next` returned "No next ticket" and all work stalled until the owner noticed.

Evidence: echonomicon `.git/chitty/run/TASK-280-20261219233023777869Z.log`; note by jolly-quartz-newt on 2026-12-19T23:31:31Z. Same ticket was earlier refused by an implementer (rosy-quartz-quail), also reported as blocked.

## Notes

### 2026-12-21T20:41:43Z quick-zinc-ibis

Suggestion origin: echonomicon

## History

- 2026-12-21T20:41:43Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:43Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:44Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:44Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-P8VF5N
- 2026-12-21T22:23:24Z plan-loop to-plan → planning
