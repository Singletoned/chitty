---
title: Serve shows recovery for a stranded plan session
status: done
labels:
  - bug
  - epic:plan-loop
difficulty: low
created: 2026-12-07
moved_from: TASK-F7HFNE
---

## Description

A planning record whose saved `cwd` is missing and not named `plan-loop-*` (for example an old `.worktrees/task-331`) cannot be resumed: `restore_cwd` in `src/chitty/planning.py` raises `UnrestorableWorktree`, `resume_answered` skips it with a warning, and `join_session` fails with the bare error. Yet `chitty serve` shows such a card as "Waiting for the planner" with "Resume: `chitty join <ID>`", so the person waits for something that never happens.

Add a pure function `recovery_command(record) -> str | None` in `src/chitty/planning.py`. It returns `None` exactly when `restore_cwd` would not refuse the record: the saved `cwd` is a directory (`is_dir()`), or its name starts with `plan-loop-`. Otherwise it returns `"git worktree prune && " + shlex.join(["git", "worktree", "add", "-b", f"plan/recover-{record['id']}", str(saved), "main"])`. The prune clears Git's entry for a deleted but still-registered worktree, which otherwise makes `git worktree add` fail. After the command runs, `restore_cwd` returns early and the loop or `chitty join` resumes the session. The branch is named from the ticket ID, which is always a valid branch name, unlike the saved directory name. If the branch already exists, Git's own error is enough.

Use it in two places:

- `_render_actions` in `src/chitty/page.py`: when `needs_resume(record)` and the function returns a command, show "Can't be resumed automatically. Recover the worktree, then the planner resumes it:" followed by the command in a copyable `<code>` (same `data-copy` style as `_render_resume_footer`), instead of "Waiting for the planner".
- The `UnrestorableWorktree` message raised by `restore_cwd` (keep its "is not a plan-loop worktree" text), so `chitty join` and the loop's skip warning both print the command.

Out of scope: recreating such worktrees automatically (`TASK-10385` keeps the refusal), the "Resume" footer, badges and counts.

Regression tests: `tests/test_planning.py::test_legacy_record_waits_for_planner_unless_discussed` and `tests/test_planning.py::test_feedback_form_and_waiting_card` expect "Waiting for the planner" from records built on `VALID`, whose `cwd` is `/tmp/worktree`. Override `cwd` in those two tests only with `tmp_path / "plan-loop-task-1"` (do not change `VALID`); they must then pass.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_recovery_command_round_trips` (Hypothesis): for missing paths under `tmp_path` with varied final names (including spaces and quotes, never ` && `) not starting with `plan-loop-`, the command splits on ` && ` into `git worktree prune` and a part whose `shlex.split` is `["git", "worktree", "add", "-b", "plan/recover-<id>", "<path>", "main"]`; it is `None` when the path is a directory or the name starts with `plan-loop-`.
- [ ] `tests/test_planning.py::test_stranded_record_shows_recovery`: `render_page` with a resume-ready record (`feedback` set) whose `cwd` is a missing `tmp_path / "task-1"` gives a card containing the recovery command (HTML-escaped) and not "Waiting for the planner".
- [ ] `tests/test_planning.py::test_restore_cwd_refuses_task_worktree` also asserts the raised message contains `recovery_command` of the record.

## Plan

Add regression tests for recovery command quoting, stranded cards, and refusal messages; verify they fail before implementing the shared command and rendering it. Run formatting, checks, and tests, then hand off for review.

## Notes

### 2026-12-09T08:42:09Z nimble-ebony-puffin

Before the fix, all three acceptance tests failed: the recovery function was missing, the stranded card omitted the command, and the refusal message omitted it.

### 2026-12-09T08:53:46Z honest-dusky-vole

Reviewed: make check and make test pass (1832 tests). Applied the test diff to a detached merge-base worktree and ran the three acceptance tests; all failed before the implementation.
1: pass - test_recovery_command_round_trips passes; on the base it failed with AttributeError for missing recovery_command.
2: pass - test_stranded_record_shows_recovery passes; on the base it failed because the escaped command was absent.
3: pass - test_restore_cwd_refuses_task_worktree passes; on the base it failed with AttributeError for missing recovery_command.

## Summary

Stranded planning sessions now show a copyable worktree recovery command in serve and in restoration errors. Added quoting, card and refusal regression coverage; make check and make test pass (1832 tests).

## History

- 2026-12-07T21:40:22Z kind-ochre-toad → backlog
- 2026-12-07T21:40:23Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-F7HFNE
- 2026-12-07T22:21:02Z kind-ochre-toad backlog → to-plan
- 2026-12-07T22:57:27Z plan-loop: changed owner
- 2026-12-07T22:57:27Z plan-loop to-plan → planning
- 2026-12-07T22:58:32Z plan-loop: replaced notes; changed title, labels, difficulty, description, acceptance criteria
- 2026-12-07T22:58:44Z plan-loop: changed description
- 2026-12-07T22:58:47Z plan-loop planning → cold-read
- 2026-12-07T22:59:57Z plan-loop: changed description, acceptance criteria
- 2026-12-07T22:59:57Z plan-loop cold-read → planning
- 2026-12-07T23:00:07Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:00:17Z plan-loop planning → cold-read
- 2026-12-07T23:00:49Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:00:49Z plan-loop cold-read → planning
- 2026-12-07T23:00:57Z plan-loop planning → to-approve
- 2026-12-09T08:10:51Z human: changed owner
- 2026-12-09T08:10:51Z human to-approve → todo
- 2026-12-09T08:38:46Z nimble-ebony-puffin todo → doing
- 2026-12-09T08:41:05Z nimble-ebony-puffin: ran work with agent_command
- 2026-12-09T08:41:21Z nimble-ebony-puffin: wrote the plan
- 2026-12-09T08:42:09Z nimble-ebony-puffin: changed notes
- 2026-12-09T08:45:17Z nimble-ebony-puffin: changed summary
- 2026-12-09T08:47:35Z nimble-ebony-puffin: changed owner
- 2026-12-09T08:47:35Z nimble-ebony-puffin doing → review
- 2026-12-09T08:50:50Z honest-dusky-vole: ran review with agent_command
- 2026-12-09T08:53:46Z honest-dusky-vole: changed notes
- 2026-12-09T08:53:46Z honest-dusky-vole review → done
