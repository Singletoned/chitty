---
title: '`chitty mr`: a small agent checks the description before it is used'
status: todo
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
created: 2026-12-19
moved_from: TASK-G7BZSK
---

## Description

Design: `docs/plan/merge-requests.md`. `chitty mr` (`src/chitty/mr.py`) sends the description it builds from the ticket list to GitHub as it is. The person wants an agent, ideally a small cheap model, to check that description before any push.

Add a `mr_check_command` setting to `chitty.toml`, working like `cold_read_command`:

- A command line that must contain `{prompt}`. The prompt holds the draft title, the draft description and the selected ticket IDs, and asks the agent to check the description against those tickets (it may read them with `chitty show`), fix mistakes and unclear wording, keep one entry per ticket, add no facts, and print only the final Markdown description. A pure function builds the prompt; its wording is for the worker and the reviewer reads it (no test checks phrases).
- The command runs in the repository root with stdin closed and `CHITTY_READ_ONLY=1`, after the draft is built and before the push. Its stdout, stripped, replaces the description for both creating and updating the pull request; the title stays the draft title. Stderr goes to the terminal.
- Required: `chitty mr` fails, pushing nothing and calling no `gh`, naming the setting and an example line to add, when it is unset or has no `{prompt}`, and when the command exits non-zero or prints only whitespace.
- Document the setting in `docs/plan/config.md`, and the check in `chitty mr` in `docs/plan/cli.md` and in "GitHub pull requests" in `docs/plan/merge-requests.md` (drop "not yet implemented").

Decided while planning: the setting is required, not skipped when unset, so a missing check fails loudly. `chitty mr` is not released yet, so this needs no minor release.

Out of scope: a timeout, retries, the `chitty init` template, an MCP tool, checking the title.

Regression tests: the existing `tests/test_mr.py`, with `mr_check_command` set (for example to a stub that prints the description back) where they reach the draft, keeping their draft-body assertions meaningful.

## Acceptance Criteria

- [ ] A test in `tests/test_mr.py` (bare remote and stub `gh`, as the existing tests) with `mr_check_command` set to a stub on `PATH` that prints a fixed description and logs its arguments, working directory, `CHITTY_READ_ONLY` and what it reads from stdin shows: the prompt contains the draft description and each selected ticket ID; the stub ran in the repository root with `CHITTY_READ_ONLY=1` and empty stdin; `gh pr create` gets the fixed description, stripped, as `--body` and the draft title as `--title`; with one open pull request listed, a rerun's `gh pr edit` gets the same body and title.
- [ ] Tests in `tests/test_mr.py` show `chitty mr` exits non-zero with the remote unchanged and the `gh` stub uncalled when `mr_check_command` is unset (output names `mr_check_command`), lacks `{prompt}`, exits non-zero, or prints only whitespace.
- [ ] A Hypothesis property test in `tests/test_mr.py` calls the pure prompt function: for any selected tickets (Markdown-like titles, optional summaries) and their draft, the prompt contains the draft title, the draft description verbatim and every ticket ID.

## History

- 2026-12-19T20:52:49Z witty-umber-adder → to-plan
- 2026-12-19T20:53:00Z witty-umber-adder: changed dependencies
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-G7BZSK
- 2026-12-21T12:18:53Z plan-loop to-plan → planning
- 2026-12-21T12:20:14Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:20:23Z plan-loop planning → cold-read
- 2026-12-21T12:21:04Z plan-loop: cold read
- 2026-12-21T12:21:05Z plan-loop cold-read → planning
- 2026-12-21T12:21:20Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:21:21Z plan-loop planning → cold-read
- 2026-12-21T12:21:45Z plan-loop: cold read
- 2026-12-21T12:21:46Z plan-loop cold-read → planning
- 2026-12-21T12:21:52Z plan-loop planning → to-approve
- 2026-12-21T13:17:35Z human to-approve → todo
