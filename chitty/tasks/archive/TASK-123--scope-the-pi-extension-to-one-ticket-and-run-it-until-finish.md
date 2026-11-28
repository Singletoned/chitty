---
title: Scope the Pi extension to one ticket and run it until finished
status: done
labels:
  - epic:TASK-106
priority: high
created: 2026-11-03
---

## Description

Make `pi --chitty-work TASK-12` and `pi --chitty-review TASK-12` take one ticket, keep going until that ticket has left the stage, then exit. Each ticket gets its own process, so its own actor, which is what makes reviews independent.

File: `src/chitty/integrations/pi/chitty.ts`, tests in `src/chitty/integrations/pi/tests/chitty.test.ts`. Pi's API is in the installed `@earendil-works/pi-coding-agent` package: `dist/core/extensions/types.d.ts` and `docs/extensions.md`.

Decisions:

- `chitty-work` and `chitty-review` become `type: "string"` flags, and `/chitty` becomes `/chitty work|review ID`. An ID is required. A flag with no ID, or an unknown ticket, is a loud error. Pass the ID to `chitty`, which accepts `task-12` and `12`.
- Remove the queue-draining mode: `hasActionableTickets`, `isActionableTicket`, the `NO MORE WORK` handling, and prompt text about choosing or moving on to other tickets. An agent works only the named ticket and does not pick another.
- Finished is read from the ticket, never from the agent's words: `chitty show ID --json` on `agent_settled`. Work is finished when status is no longer `todo` or `doing`. Review is finished when status is no longer `review`.
- If it is not finished, send a continuation prompt, as `/auto-continue` does. The prompt says that a question for a person means a note and `-s blocked`, not ending the turn. A module-level constant caps continuations at 5, as `auto-continue.ts` does, so a stuck agent cannot spend without limit.
- When finished, or at the cap, or when the last response has `stopReason` `error` (for example out of credits), call `ctx.shutdown()`. Say why first with `ctx.ui.notify`.
- If the human aborts (`event.aborted`), stop continuing and stay open: the human has taken over.

Pi's interactive `shutdown` always exits 0, so nothing can rely on the exit code. The caller compares ticket state instead (see the `chitty run` ticket).

Out of scope: choosing a ticket, looping, model selection per stage, creating worktrees for the agent.

## Acceptance Criteria

- [x] Node tests cover flag and `/chitty` parsing: valid ID, missing ID, and unknown mode
- [x] Node tests cover the decision after settling, for each mode: finished, unfinished, cap reached, `error`, and aborted
- [x] A review prompt and a work prompt name the ticket and contain no instruction to select another ticket, with Node tests asserting it
- [x] Run by hand against a scratch ticket: `pi --chitty-work <ID>` continues past a turn that leaves the ticket in `doing`, and exits once it reaches `review`. Record the result in a note
- [x] `README.md` describes the new usage, and `__version__` is bumped so `chitty init` installs the extension

## Plan

Inspect the current Pi extension and its Node tests, then add focused parser, prompt, and settlement tests before implementing the one-ticket continuation loop. Update the extension, documentation, and version; verify the requested scratch-ticket flow and `make check` before handing the ticket to review.

## Notes

Manual verification: in scratch repository `/tmp/chitty-task-123-TLk9qR`, launched `pi --no-extensions --extension /Users/singletoned/src/singletoned/chitty/.worktrees/task-123/src/chitty/integrations/pi/chitty.ts --chitty-work TASK-1`. The first turn committed `TASK-1` as `doing`; the extension sent its continuation; the next turn moved it to `review`; Pi notified `ticket left work with status review` and shut down with exit `0`.

Review failed: an unknown `--chitty-work` or `--chitty-review` ID starts an agent turn before `ticketStatus()` runs at `agent_settled`; only after that turn does `chitty show <ID> --json` fail. Validate the named ticket before `start()` sends its prompt, and add a regression test proving an unknown ID is rejected without starting an agent turn.

Verified unknown --chitty-work and --chitty-review IDs fail during session startup before any agent turn; regression test added. Ran npm test and make check.

Review failed: starting  for a ticket already outside / (or  for one outside ) still sends an agent turn.  reads and discards the status before , so it cannot immediately notify and shut down as required once the named ticket has left its stage. Handle inactive status at startup and add a regression test that verifies no agent turn starts.

Review clarification: the preceding note lost its code spans because the review command shell expanded backticks. Starting `pi --chitty-work` for a ticket already outside `todo`/`doing` (or `pi --chitty-review` for one outside `review`) still sends an agent turn. `start()` reads and discards the status before `sendUserMessage()`, so it cannot immediately notify and shut down once the named ticket has left its stage. Handle inactive status at startup and add a regression test that verifies no agent turn starts.

Regression test first failed against the prior startup path because it sent an agent prompt for a ticket already outside its stage. Startup now applies the same settlement decision before sending a prompt; both modes notify and shut down without starting an agent turn. Verified with `npm test` and `make check`.

Reviewed: verified all criteria independently; `npm test` (15 tests) and `make check` pass.

Retro: both failed reviews trace to the ticket, which I wrote, so cause `design`. Failure 1, unknown ID: the Decisions said it must be a loud error, but no criterion covered it, and criterion 1 listed only valid ID, missing ID and unknown mode. Failure 2, starting on a ticket already outside its stage: the ticket never mentioned that starting state. Each cost about an hour and a full review. Two possible rules for the retro: every stated behaviour needs a criterion, and tickets list the starting states to handle (unknown, already finished). Separately, a review note lost its code spans to shell backtick expansion and needed a second note, which is more evidence for `TASK-67`.

Correction to the retro note above: the cost was not about an hour each. From failure to the next verdict took about 80 minutes the first time and 18 the second, including any waiting between sessions, plus a full review each.

## Summary

Startup now exits before starting an agent turn when a `--chitty-work` or `--chitty-review` ticket has already left its stage. Added a regression test for both modes. Verification: `npm test`; `make check`.

## History

- 2026-11-03T12:40:38Z lively-panda → todo
- 2026-11-03T13:28:06Z kind-badger: wrote the plan
- 2026-11-03T13:28:06Z kind-badger todo → doing
- 2026-11-03T14:00:10Z kind-badger: changed notes; ticked acceptance criteria
- 2026-11-03T14:01:49Z kind-badger: changed summary
- 2026-11-03T14:01:49Z kind-badger doing → review
- 2026-11-03T14:27:01Z lively-lynx: changed acceptance criteria, notes
- 2026-11-03T14:27:01Z lively-lynx review → doing
- 2026-11-03T15:35:39Z jolly-badger: ticked acceptance criteria
- 2026-11-03T15:35:52Z jolly-badger: changed notes
- 2026-11-03T15:35:52Z jolly-badger doing → review
- 2026-11-03T15:47:15Z lively-koala: changed acceptance criteria, notes
- 2026-11-03T15:47:15Z lively-koala review → doing
- 2026-11-03T15:47:27Z lively-koala: changed notes
- 2026-11-03T15:55:55Z mellow-quail: changed notes, summary; ticked acceptance criteria
- 2026-11-03T15:55:55Z mellow-quail doing → review
- 2026-11-03T16:05:47Z amber-badger: changed notes
- 2026-11-03T16:05:47Z amber-badger review → done
- 2026-11-03T16:08:30Z lively-panda: changed notes
- 2026-11-03T16:08:37Z lively-panda: changed notes
- 2026-11-05T14:44:52Z vivid-wren done → archived
