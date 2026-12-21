---
title: 'Inbox own project name: accept it with `--pull` and `--dismiss`'
status: todo
labels:
  - bug
priority: low
created: 2026-12-21
moved_from: TASK-JTD86W
---

## Description

In a plan worktree of this repository, `chitty inbox chitty --pull` fails with "project 'chitty' is registered to /Users/singletoned/src/singletoned/chitty". `chitty inbox --pull` works there. `--dismiss` has the same fault.

Cause: `pull` and `dismiss` in `src/chitty/inbox.py` treat every named project as an ownerless inbox to adopt, and refuse any project that has an owner. The CLI and the MCP `inbox` tool both call these functions.

Change: in those two functions, when `project` equals the current repository's configured `project` name, behave exactly as if it had been left out. So `pull` accepts `REQ-` requests and registers an ownerless inbox to this repository, `dismiss` does neither, and both still refuse when another live repository owns the name.

Update the `inbox PROJECT` sentence in `docs/plan/cli.md`.

Out of scope: other project names, paths as `PROJECT`, listing, and the refusal to pull on `main` in the main checkout.

## Acceptance Criteria

- [ ] New parametrised test `tests/test_inbox.py::test_own_project_name_matches_no_name`: for `pull` of everything, `pull` of one suggestion ID and one `REQ-` ID, and `dismiss` of one suggestion ID, each with the inbox ownerless, owned by this repository, or owned by another live repository, passing the own name gives the same outcome (success or refusal), created tickets, remaining inbox items and `repo` file as passing no name. No property test: the states are a small fixed set.
- [ ] New test `tests/test_cli.py::test_inbox_accepts_own_project_name`: in a linked worktree of the registered checkout, `chitty inbox <own name> --pull` imports a waiting suggestion.
- [ ] Three existing tests expect the old refusal of the own name. Remove that case from `tests/test_inbox.py::test_project_pull_and_dismiss_refusals`, and expect success for it in `tests/test_cli.py::test_inbox_dismiss` and `tests/test_mcp.py::test_inbox_dismiss`. Keep their other refusals.
- [ ] Regression tests: `tests/test_property_inbox.py::test_adopt_ownerless_inbox` and `tests/test_cli.py::test_inbox_pull_refuses_main_checkout` pass.

## History

- 2026-12-21T22:01:54Z quick-zinc-ibis → backlog
- 2026-12-21T22:01:55Z quick-zinc-ibis: changed notes
- 2026-12-21T22:02:14Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T22:02:14Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T22:02:23Z quick-zinc-ibis: renumbered from TASK-JTD86W
- 2026-12-21T22:07:41Z plan-loop to-plan → planning
- 2026-12-21T22:08:36Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T22:09:08Z plan-loop planning → cold-read
- 2026-12-21T22:09:46Z plan-loop: cold read
- 2026-12-21T22:09:53Z plan-loop cold-read → planning
- 2026-12-21T22:10:08Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:10:16Z plan-loop planning → cold-read
- 2026-12-21T22:11:00Z plan-loop: cold read
- 2026-12-21T22:11:07Z plan-loop cold-read → planning
- 2026-12-21T22:11:24Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:11:33Z plan-loop planning → cold-read
- 2026-12-21T22:12:09Z plan-loop: cold read
- 2026-12-21T22:12:15Z plan-loop cold-read → planning
- 2026-12-21T22:12:36Z plan-loop: changed title, acceptance criteria
- 2026-12-21T22:12:36Z plan-loop planning → to-approve
- 2026-12-21T23:29:06Z human to-approve → todo
