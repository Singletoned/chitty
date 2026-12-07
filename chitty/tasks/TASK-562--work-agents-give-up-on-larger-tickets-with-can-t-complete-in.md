---
title: Work agents give up on larger tickets with "can't complete in this turn"
status: dropped
labels:
  - epic:TASK-10149
  - owner:plan-loop
created: 2026-11-22
---

## Description

Seen 2026-11-21 with `chitty run --loop --mode work -- --model gpt-6.1-terra` (Pi, `pi -p`). On `TASK-519` and `TASK-393` the first session recorded a plan, then every continuation answered only "I can't complete TASK-<n> in this turn/response ... it remains in doing" with no code, until the runner set `error` (`was unchanged`). Runs lasted about 100 s. Logs: `.git/chitty/run/TASK-519-20261121230420816936Z.log` and the latest `TASK-393-*.log`. Smaller tickets (`TASK-520`, 135 s) passed with the same model. Splitting the tickets worked around it. Ideas: say in the work guide and `continuation_prompt` (`src/chitty/run.py`) that the session has no turn limit and the agent should keep making tool calls and commit progress in steps; stop the loop or flag the model when several consecutive sessions end with no commit and this phrasing; record session count and commits in the usage log so the pattern is visible.

## Notes

Suggestion origin: chitty

Triage 2026-11-24: two more reports of the same pattern, on 2026-11-23. TASK-663: TASK-629 and TASK-599 ended in `error` right after planning moved them to `todo`, with sessions of about 11 s and notes like "I cannot honestly classify it as ready for review, defective, or externally blocked"; both are large, so "too large" may be what the agent meant but did not say. TASK-683: TASK-557 and TASK-598 went to `error` after 5 continuations with no new commits (sessions of about 23 s); TASK-557 was then finished by hand in one session, so the worker was stopping by choice. Check what the continuation prompt and work guide tell the agent, and whether a continuation should say plainly to keep going or return the ticket to planning with a reason.

## Summary

The problem this ticket reports has stopped happening, so I recommend dropping it.
Work agents last answered "can't complete in this turn" on 2026-11-25 (`TASK-692`).
The runner has run about 350 sessions since then with the same work model
(`openai-codex/gpt-6.1-terra`), and none of them gave up this way. Since 2026-11-24,
no work session has ended in `error`. The fixes that landed on 2026-11-23 and
2026-11-25 already cover the ticket's first idea.

## History

- 2026-11-22T09:47:34Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:34Z friendly-jade-stoat: changed notes
- 2026-11-24T22:39:47Z zesty-coral-newt: changed notes
- 2026-11-30T20:29:32Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:33Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:31Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:24:34Z plan-loop: changed owner
- 2026-12-02T14:24:34Z plan-loop to-plan → planning
- 2026-12-02T15:11:46Z human: changed summary
- 2026-12-02T15:11:46Z human planning → dropped
