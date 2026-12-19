---
title: '`chitty forget` removes a registration'
status: done
labels:
  - bug
created: 2026-12-17
moved_from: TASK-X7PC33
---

## Description

Running `chitty init` in a throwaway Git repository registers the project for the whole machine: a shared record under `$XDG_DATA_HOME/chitty/shared/projects/` (`record_project` in `src/chitty/shared_state.py`) and an inbox directory (`inbox_path` in `src/chitty/config.py`). Deleting the repository removes neither. So `chitty check` in a real repository with the same prefix keeps warning `prefix TASK is also used by <throwaway>`, and `chitty insist` keeps offering the throwaway. Today the only cleanup is deleting hash-named files by hand.

Add a command, `chitty forget <project>`, that removes one project's registration from this machine:

- It deletes the project's shared record and its inbox directory, whichever exist, and prints what it removed.
- It refuses, changing nothing, while the inbox holds any waiting suggestion or observation (`suggestion-*.md` or `observation-*.md`), and says how many are waiting in total.
- A name is known if it has a shared record, an inbox directory, or both, including an inbox whose checkout has gone (which `registered_projects()` hides). It refuses a name not matching `PROJECT_NAME_RE` before touching any file, and refuses an unknown name, listing the known ones by this rule.

Behaviour lives in shared code, not `cli.py`. MCP does not need the command.

When `chitty init` registers the project's inbox, it prints one line saying project `<name>` is registered on this machine and that `chitty forget <name>` removes it, instead of today's bare `updated <inbox path>` line. Wording is the worker's choice.

Chitty never removes a record by itself because a checkout has gone: records stay independent of other checkouts (TASK-10473). A forgotten project whose checkout still exists is recorded again by its next main-checkout `chitty init` or whole-repository `chitty check`; the command's help says so.

Out of scope: shell completion, requests to or from the project, dismissal and usage history, and `chitty init --dry-run` (a temporary `XDG_DATA_HOME` already previews it).

## Acceptance Criteria

- [x] Example tests in `tests/test_check.py`: after `chitty init` in a second temporary repository with the first's prefix, and deleting that repository, `chitty forget <second>` succeeds, its inbox directory is gone, it is gone from `project_prefixes()`, and `chitty check` in the first repository no longer warns that the prefix is shared. Two more cases each forget a name that has only a shared record, and only an inbox whose checkout has gone.
- [x] A Hypothesis property test in `tests/test_inbox.py`: for any number of waiting suggestion files and observation files (at least one in total, so suggestion-only, observation-only and mixed inboxes all occur), `chitty forget` exits non-zero, its message gives the total count, and the shared record's bytes and the inbox's file names and bytes are unchanged.
- [x] Tests in `tests/test_inbox.py` and `tests/test_cli.py` show that `chitty forget` exits non-zero with no file changed for an invalid name such as `../x` and for an unknown name, whose error lists a project that has only an inbox whose checkout has gone, and that `chitty init` in a new repository prints a line naming the project and `chitty forget`, which a second `chitty init` does not print again.

## Plan

Strengthen the invalid and unknown name regression test to snapshot shared project records as well as the orphan inbox, then run checks and hand off for review.

## Notes

### 2026-12-19T21:36:59Z intrepid-zinc-adder

Regression test before implementation failed because forget was not a command. The first property run exposed an overbroad test snapshot: CLI call logging changes independently, so the test now snapshots only shared project records and the inbox, as required.

### 2026-12-19T21:56:21Z eager-maroon-badger

Review failed (tests): The invalid/unknown-name test does not establish that registration files are unchanged outside the orphan inbox.
1: pass - `make test` passes; both added `test_check.py` cases fail against the merge base with `No such command 'forget'`.
2: pass - `make test` passes; `test_forget_refuses_waiting_inbox` fails against the merge base for 0 suggestions and 1 observation because the error lacks the total.
3: fail - `test_forget_invalid_and_unknown_leave_registration_alone` snapshots only the orphan inbox, and creates no shared record; a command that alters or deletes shared records would still pass. Create a shared record and snapshot all project registration records as well as the orphan inbox before each invocation, then assert they are unchanged. The combined test and `test_init` fail against the merge base; `make check` and `make test` pass on this branch (2194 tests).

### 2026-12-19T22:23:54Z mellow-umber-adder

Reviewed: The earlier review's registration snapshot finding is resolved. `make check` and `make test` pass (2196 tests).
1: pass - Both `test_forget_deleted_checkout_clears_prefix` and `test_forget_record_or_orphan_inbox` pass; applying branch tests to the merge base and running them with `uv run --all-extras pytest -q` fails with `No such command 'forget'`.
2: pass - `test_forget_refuses_waiting_inbox` passes; on the merge base it fails for zero suggestions and one observation because the output does not contain the total.
3: pass - `test_forget_invalid_and_unknown_leave_registration_alone` snapshots shared records and orphan inbox; `test_init` checks first and second output. Both pass, and on the merge base fail respectively on the missing orphan name and missing init guidance.

## Summary

Added forget for local project records and inboxes, with waiting-feedback protection and init guidance. Strengthened invalid and unknown name tests to verify shared records and orphan inbox remain unchanged. make check and make test pass (2194 tests).

## History

- 2026-12-17T20:20:49Z able-zinc-jay → backlog
- 2026-12-17T20:20:50Z able-zinc-jay: changed notes
- 2026-12-17T20:22:26Z able-zinc-jay: changed labels
- 2026-12-17T20:22:30Z able-zinc-jay: changed title, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-X7PC33
- 2026-12-17T20:30:17Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:50:39Z plan-loop: changed owner
- 2026-12-17T21:50:39Z plan-loop to-plan → planning
- 2026-12-17T21:51:51Z plan-loop: changed title, description, acceptance criteria
- 2026-12-17T21:52:00Z plan-loop: replaced notes
- 2026-12-17T21:52:10Z plan-loop planning → cold-read
- 2026-12-17T21:52:43Z plan-loop: cold read
- 2026-12-17T21:52:45Z plan-loop cold-read → planning
- 2026-12-17T21:53:22Z plan-loop: changed title, description, acceptance criteria
- 2026-12-18T15:24:18Z plan-loop: changed title, description, acceptance criteria
- 2026-12-18T15:24:23Z plan-loop planning → cold-read
- 2026-12-18T15:24:50Z plan-loop: cold read
- 2026-12-18T15:24:51Z plan-loop cold-read → planning
- 2026-12-18T15:25:10Z plan-loop planning → cold-read
- 2026-12-18T15:25:30Z plan-loop: cold read
- 2026-12-18T15:25:31Z plan-loop cold-read → planning
- 2026-12-18T15:25:43Z plan-loop: changed description, acceptance criteria
- 2026-12-18T15:25:45Z plan-loop planning → cold-read
- 2026-12-18T15:26:09Z plan-loop: cold read
- 2026-12-18T15:26:12Z plan-loop cold-read → planning
- 2026-12-18T15:26:26Z plan-loop: changed description, acceptance criteria
- 2026-12-18T15:26:29Z plan-loop planning → cold-read
- 2026-12-18T15:26:56Z plan-loop: cold read
- 2026-12-18T15:26:59Z plan-loop cold-read → planning
- 2026-12-18T15:27:16Z plan-loop: changed description, acceptance criteria
- 2026-12-18T15:27:18Z plan-loop planning → cold-read
- 2026-12-18T15:27:48Z plan-loop: cold read
- 2026-12-18T15:27:50Z plan-loop cold-read → planning
- 2026-12-18T15:27:55Z plan-loop planning → to-approve
- 2026-12-18T15:28:16Z plan-loop: changed owner
- 2026-12-19T19:01:42Z human to-approve → todo
- 2026-12-19T21:30:45Z intrepid-zinc-adder todo → doing
- 2026-12-19T21:35:21Z intrepid-zinc-adder: ran work with agent_command
- 2026-12-19T21:35:32Z intrepid-zinc-adder: wrote the plan
- 2026-12-19T21:36:59Z intrepid-zinc-adder: changed notes
- 2026-12-19T21:45:33Z intrepid-zinc-adder: changed owner, summary
- 2026-12-19T21:45:33Z intrepid-zinc-adder doing → review
- 2026-12-19T21:51:39Z eager-maroon-badger: ran review with agent_command
- 2026-12-19T21:56:21Z eager-maroon-badger: changed acceptance criteria, notes
- 2026-12-19T21:56:21Z eager-maroon-badger review → doing
- 2026-12-19T22:05:45Z witty-ebony-falcon: ran work with agent_command
- 2026-12-19T22:05:52Z witty-ebony-falcon: wrote the plan
- 2026-12-19T22:14:28Z witty-ebony-falcon: changed owner, summary
- 2026-12-19T22:14:28Z witty-ebony-falcon doing → review
- 2026-12-19T22:20:33Z mellow-umber-adder: ran review with agent_command
- 2026-12-19T22:23:54Z mellow-umber-adder: changed notes; ticked acceptance criteria
- 2026-12-19T22:23:54Z mellow-umber-adder review → done
