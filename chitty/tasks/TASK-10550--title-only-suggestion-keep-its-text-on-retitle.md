---
title: 'Title-only suggestion: keep its text on retitle'
status: done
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

- [x] In `tests/test_property_inbox.py`, the Hypothesis properties `test_accepted_suggestion_pulls_with_the_same_title_and_description` and `test_observation_is_listed_and_never_pulled` (varying title and an optional description) expect a suggestion or observation with no description, or a blank one, to carry its title stored as a description: in the pulled ticket and in the observations list.
- [x] Explicit examples in those tests show that title-only `a*b` and `Plain words` are accepted with their title as description, and that title-only `# x` raises an error asking for a description and leaves no file.
- [x] `docs/plan/cli.md` says what a title-only suggestion's description is.

## Plan

Update inbox properties and explicit examples first, confirm failure, then normalize title as the fallback description before existing storage validation, document the behavior, and run checks and tests.

## Notes

### 2026-12-18T00:38:28Z daring-lilac-jay

Before the fix, the focused inbox tests failed for title-only a\*b and Plain words (placeholder or empty description) and # x (no error). After the fix all 18 inbox property tests pass. make check passed; make test passed 2106 tests and 769 subtests but its coverage floor failed: 93.5225% versus the recorded main baseline 93.5788%.

### 2026-12-18T00:41:14Z daring-lilac-jay

Review transition check failed: tests/test_next.py::test_run_overlaps_one_worker_and_one_reviewer passed in the preceding full run but failed on the same code with a concurrent Git index.lock; reported as suggestion 4da2012e5bcc4e118d39e76ae37ad025. The preceding full run also failed the coverage floor despite all tests passing.

### 2026-12-18T09:08:11Z brisk-khaki-eel

Retry review: rebased onto main, resolving a conflict with the new code-span check in `suggest` (both kept). The coverage floor failed for two reasons: the title-only branch inside the Description round-trip check could never be reached, and the placeholder fallback in `list_observations` for older observations without a description lost its only test. Both round-trip failures now go through one title-only wrapper (no behaviour change), and a regression test, `test_waiting_observation_without_description_lists_placeholder`, covers the fallback (it fails when the fallback is removed). The `index.lock` flake was reported separately.

### 2026-12-18T09:20:22Z plucky-violet-urchin

Reviewed: checks and full suite passed; an unrelated non-blocking error-message improvement was suggested separately.
1: pass - Both properties pass in `.venv/bin/python -m pytest tests/test_property_inbox.py -q` (21 passed); with the test diff applied to the merge base, both failed for `a*b` because the placeholder was returned instead of `a\*b`.
2: pass - The focused test covers both suggestion and observation examples; on the merge base, `a*b` and `Plain words` returned empty descriptions and `# x` did not raise (8 failures overall).
3: pass - `docs/plan/cli.md` documents the trimmed title fallback, escaping, observations and invalid titles. `make check` and `make test` passed (2143 tests, 769 subtests; coverage 93.63%).

## Summary

Preserves the normalized title as the description of title-only suggestions and observations, rejecting titles that cannot be stored as descriptions. Implementation and focused tests are committed. Review is blocked by the full-suite coverage floor (93.5225% vs 93.5788%) and an unrelated intermittent worker/reviewer Git index lock failure. Resolve the coverage gap and concurrent test defect before moving to review; the latter has been suggested to chitty.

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
- 2026-12-18T00:29:55Z daring-lilac-jay todo → doing
- 2026-12-18T00:34:03Z daring-lilac-jay: ran work with agent_command
- 2026-12-18T00:34:15Z daring-lilac-jay: wrote the plan
- 2026-12-18T00:38:28Z daring-lilac-jay: changed notes, summary
- 2026-12-18T00:41:14Z daring-lilac-jay: changed notes, summary
- 2026-12-18T00:41:14Z daring-lilac-jay doing → blocked
- 2026-12-18T09:08:11Z brisk-khaki-eel: changed owner, notes
- 2026-12-18T09:08:11Z brisk-khaki-eel blocked → review
- 2026-12-18T09:16:49Z plucky-violet-urchin: ran review with agent_command
- 2026-12-18T09:20:22Z plucky-violet-urchin: changed notes; ticked acceptance criteria
- 2026-12-18T09:20:22Z plucky-violet-urchin review → done
