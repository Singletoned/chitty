---
title: Count only continuations without a new commit toward the continuation cap
status: done
created: 2026-11-23
---

## Description

`_agent_sessions` (`src/chitty/run.py`, around line 745) continues an agent whose ticket status did not change, at most `MAX_CONTINUATIONS` (5, `run.py:62`) times, then raises `<ID> was unchanged; only committed changes are visible to `chitty run\`\` and the ticket goes to `error`. The cap is meant to stop an idle agent, but it also counts productive sessions. In taidy (2026-11-23, Chitty 0.7.0) an agent ended each turn after one step yet committed regression tests, the implementation and a Docker fixture across its continuations; after 5 it was set to `error`, with a message saying "unchanged" although the branch had three new commits.

Change:

- A session made progress when it committed a change outside the ticket directories. Record HEAD (`git.ref_commit(worktree, "HEAD")`) before and after each session, and pass the paths changed between the two commits to the existing `has_work_beyond_tickets` (`run.py:109`). Use a two-dot comparison (a new helper in `git.py`, for example `paths_between(root, old, new)` running `git diff -z --no-renames --name-only old new`), not `git.changed_paths`, whose three-dot diff reports an amended commit's old work as new. Build the ticket directories as the repair path does (`run.py:674-677`): `PurePosixPath(context.directory.relative_to(main_root).as_posix())` for each of `main_repo.contexts()`. A session that only adds notes (each `chitty` write autocommits) or makes an empty commit is not progress, so an idle agent that keeps noting still reaches the cap. If either commit is `None` (unborn HEAD) or they are equal, the session made no progress and no diff runs.
- Decide whether to continue in a pure function in `run.py`, `continuation_step(progress: Sequence[bool], cap: int) -> Literal["continue", "stop"]`, with one entry per session so far (never empty): stop only when the last `cap + 1` entries are all `False`. Progress resets the count. The status check stays as today: any status change ends the loop first. This is shared by work and review sessions (`_agent_sessions` runs for every mode).
- Reword the stop error to `<ID> is still `<status>`after <N> continuations with no new work committed; only committed changes are visible to`chitty run\`\`.
- Keep the `_accepts_prompt` case (an agent that cannot be continued) stopping after its first session, with the new wording (`after 0 continuations`).

Existing test: `test_unchanged_ticket_is_continued_five_times_then_fails` (`tests/test_run_continue.py:101`) uses a fake agent that commits with `--allow-empty` each session; that is not progress, so the test keeps its stdout and invocation assertions, and gains an assertion on the new note text (read with `self.json("show", ticket)["notes"]` or the file's own helper).

Property tool: Hypothesis.

Out of scope: leaving the ticket in `doing` instead of `error` when the cap is hit after progress (TASK-613's requeue idea): under `chitty run --loop` the same ticket would be picked straight away and could repeat forever. Also out of scope: a cap on total sessions; each session is already bounded by `agent_timeout`.

## Acceptance Criteria

- [ ] A Hypothesis property test of `continuation_step(progress, cap)` in a new file `tests/test_continuation_step.py` draws a non-empty list of booleans (one per session) and a cap from 0 to 6. It asserts the result is `stop` exactly when the list ends with more than `cap` consecutive `False` values, otherwise `continue`; appending `True` never gives `stop`.
- [ ] A work-mode test in `tests/test_run_continue.py` (its fake-agent fixture, which logs invocations) uses an agent that, in each of its first 7 sessions, writes and `git add`s a new non-ticket file named from its invocation count (so each commit differs) and commits it without changing the ticket, then sets `review` on the 8th. `chitty run --ticket` prints `doing → review` and the fixture saw 8 invocations. This fails on `main`, where the 6th unchanged session sets `error`.
- [ ] In `tests/test_run_continue.py`, an agent that only appends a note through `chitty note` each session (moving HEAD but changing only the ticket file) ends `doing → error` after 6 invocations, and the ticket's note reads ``<ID> is still `doing` after 5 continuations with no new work committed; only committed changes are visible to `chitty run` ``; `test_unchanged_ticket_is_continued_five_times_then_fails` asserts the same new wording.
- [ ] In `tests/test_run_continue.py`, an agent that commits one non-ticket file in its first session and then runs `git commit --amend --no-edit --allow-empty` in every later session ends `doing → error` after 7 invocations (1 productive + 6 idle); a three-dot diff would never stop it.
- [ ] A fake agent whose `agent_command` lacks `{prompt}` (as in `test_command_without_prompt_is_not_continued`) and makes no change ends `doing → error` after 1 invocation, with a note containing `after 0 continuations with no new work committed`.

## Plan

Strengthen both criterion 3 assertions to check the complete error note, verify against the original implementation, and run the project checks.

## Notes

Suggestion origin: taidy

Folded in from TASK-613: when a work run ends with the ticket still `doing`, prefer requeueing it over `error`, since nothing is broken.

Regression tests for productive sessions, amendments, notes and stop wording fail against the original implementation (5 failures).

Review failed (tests): Newly discovered incomplete assertion for criterion 3; no earlier review findings.
1: pass - make check: 1167 passed; baseline pytest tests/test_continuation_step.py fails collection because continuation_step is absent.
2: pass - make check passed; baseline pytest tests/test_run_continue.py fails test_productive_sessions_continue.
3: fail - Both tests assert only the substring after 5 continuations, not the required complete note including ticket ID, status and committed-changes explanation. Assert the complete required text in both tests. make check passed; baseline pytest tests/test_run_continue.py reports both tests failed on the old wording, but does not verify the rest of the required wording.
4: pass - make check passed; baseline pytest tests/test_run_continue.py fails test_amended_commit_is_not_progress.
5: pass - make check passed; baseline pytest tests/test_run_continue.py fails test_command_without_prompt_is_not_continued.
Baseline integration run: 5 failed, 2 passed. No Decided note was present.

Both strengthened criterion 3 tests fail against the original run.py with the old error wording; make check passes with the implementation.

Reviewed: make check passed (1170 passed); no Decided note. The prior criterion 3 assertion finding is resolved.
1: pass - make check passed; baseline pytest tests/test_continuation_step.py failed collection: cannot import continuation_step.
2: pass - make check passed; baseline pytest tests/test_run_continue.py failed test_productive_sessions_continue.
3: pass - make check passed; baseline pytest tests/test_run_continue.py failed test_notes_are_not_progress and test_unchanged_ticket_is_continued_five_times_then_fails; both now assert the complete wording.
4: pass - make check passed; baseline pytest tests/test_run_continue.py failed test_amended_commit_is_not_progress.
5: pass - make check passed; baseline pytest tests/test_run_continue.py failed test_command_without_prompt_is_not_continued.
Baseline tests ran with PYTHONPATH=src in a temporary merge-base worktree: 5 failed, 2 passed for test_run_continue.py.

## Summary

Strengthened both error-note assertions after review. Both fail against the original implementation; make check passes.

## History

- 2026-11-23T10:24:13Z witty-russet-gannet → backlog
- 2026-11-23T10:24:14Z witty-russet-gannet: changed notes
- 2026-11-23T10:27:32Z witty-russet-gannet: changed notes
- 2026-11-23T10:33:24Z witty-russet-gannet: changed title, description, acceptance criteria
- 2026-11-23T10:33:24Z witty-russet-gannet backlog → planning
- 2026-11-23T10:33:33Z witty-russet-gannet planning → cold-read
- 2026-11-23T10:35:50Z witty-russet-gannet: changed description, acceptance criteria
- 2026-11-23T10:35:50Z witty-russet-gannet cold-read → planning
- 2026-11-23T10:35:52Z witty-russet-gannet: changed description
- 2026-11-23T10:35:52Z witty-russet-gannet planning → cold-read
- 2026-11-23T10:35:54Z witty-russet-gannet: changed acceptance criteria
- 2026-11-23T10:37:30Z witty-russet-gannet: changed description, acceptance criteria
- 2026-11-23T10:37:30Z witty-russet-gannet cold-read → planning
- 2026-11-23T10:37:32Z witty-russet-gannet planning → cold-read
- 2026-11-23T10:38:31Z witty-russet-gannet: changed acceptance criteria
- 2026-11-23T10:38:31Z witty-russet-gannet cold-read → planning
- 2026-11-23T10:38:33Z witty-russet-gannet planning → todo
- 2026-11-23T11:26:27Z friendly-teal-crane todo → doing
- 2026-11-23T11:29:16Z friendly-teal-crane: wrote the plan
- 2026-11-23T11:30:11Z friendly-teal-crane: changed notes
- 2026-11-23T11:32:28Z friendly-teal-crane: changed summary
- 2026-11-23T11:34:09Z friendly-teal-crane doing → review
- 2026-11-23T11:40:19Z eager-violet-dormouse: changed acceptance criteria, notes
- 2026-11-23T11:40:19Z eager-violet-dormouse review → doing
- 2026-11-23T11:46:19Z honest-ebony-gannet: wrote the plan
- 2026-11-23T11:49:04Z honest-ebony-gannet: changed notes, summary
- 2026-11-23T11:51:11Z honest-ebony-gannet doing → review
- 2026-11-23T11:56:43Z youthful-lilac-marten: changed notes
- 2026-11-23T11:56:43Z youthful-lilac-marten review → done
- 2026-12-06T13:28:17Z plan-loop: changed acceptance criteria
