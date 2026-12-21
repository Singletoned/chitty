---
title: '`chitty init` asks for project slug, title and prefix'
status: done
labels:
  - epic:cross-project
  - needs-minor
priority: high
depends_on:
  - TASK-10468
  - TASK-10469
  - TASK-10473
created: 2026-12-11
moved_from: TASK-A3AMHQ
---

## Description

`chitty init` should ask once, in a terminal, and suggest a prefix.

When `chitty init` runs interactively and the configuration has no `title` (or there is no configuration yet), it asks three questions before writing anything, then hands the answers to init's existing setup, which writes, commits and rolls back as it does today. So a refused answer, a failure or Ctrl-C while asking changes nothing. Each prompt shows a default that Enter accepts; an invalid answer is refused naming the rule, and asked again.

1. `Project slug` (the `project` setting). Default: the value in the configuration file, or the one init would derive. Answers follow the usual `project` validation and must not be registered to another checkout. If the configuration file already sets `project`, any other answer is refused: `renaming a project is not supported`.
2. `Project title` (new top-level string setting `title`, not blank). Default: the slug with `-` and `_` as spaces, each word capitalised (`circuitry-lol` → `Circuitry Lol`).
3. `Ticket prefix`. `taken` holds the prefixes other projects use (`project_prefixes()`, `TASK-10473`), this repository's `old_prefixes`, `TASK`, and `REQ` (reserved for requests). Default: the current prefix if it is not in `taken`; otherwise `suggest_prefix(title, taken, group)` (`TASK-10468`); if that raises `ChittyError`, no default is shown. `group` holds the names of the directories beside the checkout, excluding the checkout itself, whether or not they use Chitty (for `~/src/efficio/cde-apps-tofu`, the other folders in `~/src/efficio`). The suggestion is only a default. An answer must match `[A-Z]+` and either be the current prefix or not be in `taken`.

If the prefix changes, the old prefix is appended to `old_prefixes` (old IDs keep resolving and numbering restarts, as `docs/plan/config.md` describes).

Interactive means stdin and stdout are both terminals, decided by a new `_interactive()` in `src/chitty/cli.py` so tests can replace it. Otherwise nothing is asked and nothing else changes, except that when `title` is missing `chitty init` prints `run chitty init in a terminal to set the project title and ticket prefix`. Automatic upgrades never prompt.

Document `title` and the prompts in `docs/plan/config.md`.

## Acceptance Criteria

- [x] `tests/test_init_project_identity.py::test_init_prompts_for_identity`: with `_interactive()` returning true, autocommit on, other projects recorded in shared state with prefixes `PLTH` and `TASK`, a repository with prefix `TASK`, `old_prefixes = ["OLD"]`, project `circuitry-lol` and ticket `TASK-1`, and beside it directories `circuitry` and `notes` and a file `README.md`: `chitty init` with three empty answers commits `title = "Circuitry Lol"`, a prefix equal to `suggest_prefix("Circuitry Lol", frozenset({"PLTH", "TASK", "OLD", "REQ"}), frozenset({"circuitry", "notes"}))`, and `old_prefixes` `["OLD", "TASK"]`; the chooser was called with exactly that `group`; `chitty show TASK-1` still works; a second `chitty init` asks nothing.
- [x] `tests/test_init_project_identity.py::test_init_refuses_bad_answers`: in the same setup, slug `other` is refused as a rename, title `   ` is refused, and prefix answers `PLTH`, `OLD`, `bad1` are each refused naming their rule; then `CIRC` is written.
- [x] `tests/test_init_project_identity.py::test_init_fresh_repository`: in a new repository with `_interactive()` returning true and project `taken-app` registered to another checkout, slug `taken-app` is refused, then answers `my-app`, `My App`, `MYAP` write `project = "my-app"`, `title = "My App"`, `prefix = "MYAP"`.
- [x] `tests/test_init_project_identity.py::test_init_interrupted_changes_nothing`: when input ends after the first answer, `chitty init` exits non-zero, and the repository's files, commits and the project registry are unchanged.
- [x] `tests/test_init_project_identity.py::test_init_without_terminal_does_not_prompt`: with `_interactive()` returning false, `chitty init` in a fresh repository and in an existing one leaves `prefix`, `title` and `old_prefixes` as init writes them today and prints the hint above.

## Plan

Strengthen the reviewed identity tests to inspect the committed configuration, snapshot repository and registry contents across interrupted input, and cover non-terminal existing repositories; run focused and project checks.

## Notes

### 2026-12-21T21:15:43Z rosy-yellow-jay

Initial full test run found four existing init output assertions that need the new non-terminal hint; updated those assertions. The identity group test initially included the fixture data directory, so it now places shared data inside the checkout.

### 2026-12-21T21:40:29Z plucky-lilac-vole

Review failed (tests): Required tests omit material assertions and cases.
1: fail - `test_init_prompts_for_identity` checks the working file but never verifies the identity was committed; assert the commit contains those values. The test passes on the branch, and on the merge base fails at setup because `_interactive` does not exist, not yet demonstrating the commit assertion.
2: pass - `pytest tests/test_init_project_identity.py` passes; the test checks each refusal and the resulting prefix. On the merge base it fails because `_interactive` is absent.
3: pass - The same pytest run checks the registered slug refusal and all three persisted settings; on the merge base it fails because `_interactive` is absent.
4: fail - `test_init_interrupted_changes_nothing` only compares top-level path names. It does not compare file contents, commits, or registry state, so it cannot establish the required no-change guarantee. Snapshot and compare those, including existing files and registry.
5: fail - `test_init_without_terminal_does_not_prompt` exercises only a fresh repository and does not check `old_prefixes` or the complete hint; add the existing-repository case and assert unchanged prefix, title and old prefixes plus the exact hint.

### 2026-12-21T21:44:25Z zesty-lilac-badger

The first interrupted-input snapshot included CLI call telemetry, which legitimately records failed commands; restricted the registry comparison to the inbox owner records.

### 2026-12-21T22:02:52Z brisk-silver-zander

Reviewed: `make check` passed; `make test` passed (2291 tests, 789 subtests). In a detached merge-base worktree, copying the identity tests and running `uv run pytest -q tests/test_init_project_identity.py` for criteria 1–5 produced six failures because `_interactive` does not exist on the base; the detached worktree was removed.
1: pass - `pytest -q tests/test_init_project_identity.py` passes; the test checks chooser arguments, committed identity, old-ID lookup and second init. The previous review's missing commit assertion is resolved.
2: pass - The focused test checks each refusal and the final prefix.
3: pass - The focused test checks the registered slug refusal and all three settings.
4: pass - The focused test snapshots file contents, commit history and registry records across interruption, resolving the previous review finding.
5: pass - The focused test checks the complete hint and unchanged identity settings for fresh and existing repositories, resolving the previous review finding.

## Summary

Interactive init collects and validates project identity before setup, preserves old prefixes, and records the title. Strengthened review tests verify committed identity, interruption leaves files, commits and registry unchanged, and non-terminal behavior for fresh and existing repositories. Verified make check and make test (2291 passed).

## History

- 2026-12-11T23:12:52Z youthful-russet-wren → planning
- 2026-12-11T23:14:16Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:14:46Z youthful-russet-wren: cold read
- 2026-12-11T23:14:47Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:16:28Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:17:18Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:17:45Z youthful-russet-wren: cold read
- 2026-12-11T23:17:45Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:19:51Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:20:33Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:21:03Z youthful-russet-wren: cold read
- 2026-12-11T23:21:04Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:56Z youthful-russet-wren planning → todo
- 2026-12-11T23:23:02Z youthful-russet-wren: renumbered from TASK-A3AMHQ
- 2026-12-11T23:47:13Z youthful-russet-wren: changed description
- 2026-12-11T23:47:19Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:52:45Z youthful-russet-wren: changed dependencies, description
- 2026-12-21T20:05:04Z friendly-violet-yellowhammer: changed description, acceptance criteria
- 2026-12-21T20:05:16Z friendly-violet-yellowhammer: changed notes
- 2026-12-21T20:05:16Z friendly-violet-yellowhammer todo → to-plan
- 2026-12-21T20:05:17Z friendly-violet-yellowhammer to-plan → planning
- 2026-12-21T20:05:18Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:05:53Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:05:53Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:06:17Z friendly-violet-yellowhammer: changed description, acceptance criteria
- 2026-12-21T20:06:18Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:06:56Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:06:57Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:07:07Z friendly-violet-yellowhammer: changed acceptance criteria
- 2026-12-21T20:07:08Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:07:37Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:07:37Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:09:11Z friendly-violet-yellowhammer: replaced notes
- 2026-12-21T20:09:11Z friendly-violet-yellowhammer planning → todo
- 2026-12-21T21:04:04Z rosy-yellow-jay todo → doing
- 2026-12-21T21:07:19Z rosy-yellow-jay: ran work with agent_command
- 2026-12-21T21:07:42Z rosy-yellow-jay: wrote the plan
- 2026-12-21T21:15:43Z rosy-yellow-jay: changed notes
- 2026-12-21T21:23:33Z rosy-yellow-jay: changed summary
- 2026-12-21T21:28:40Z rosy-yellow-jay: changed owner
- 2026-12-21T21:28:40Z rosy-yellow-jay doing → review
- 2026-12-21T21:39:18Z plucky-lilac-vole: ran review with agent_command
- 2026-12-21T21:40:29Z plucky-lilac-vole: changed acceptance criteria, notes
- 2026-12-21T21:40:29Z plucky-lilac-vole review → doing
- 2026-12-21T21:43:37Z zesty-lilac-badger: ran work with agent_command
- 2026-12-21T21:43:48Z zesty-lilac-badger: wrote the plan
- 2026-12-21T21:44:25Z zesty-lilac-badger: changed notes
- 2026-12-21T21:47:44Z zesty-lilac-badger: changed summary
- 2026-12-21T21:50:51Z zesty-lilac-badger: changed owner
- 2026-12-21T21:50:51Z zesty-lilac-badger doing → review
- 2026-12-21T21:56:48Z brisk-silver-zander: ran review with agent_command
- 2026-12-21T22:02:52Z brisk-silver-zander: changed notes; ticked acceptance criteria
- 2026-12-21T22:02:52Z brisk-silver-zander review → done
