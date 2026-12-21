---
title: '`chitty init` asks for project slug, title and prefix'
status: todo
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

- [ ] `tests/test_init_project_identity.py::test_init_prompts_for_identity`: with `_interactive()` returning true, autocommit on, other projects recorded in shared state with prefixes `PLTH` and `TASK`, a repository with prefix `TASK`, `old_prefixes = ["OLD"]`, project `circuitry-lol` and ticket `TASK-1`, and beside it directories `circuitry` and `notes` and a file `README.md`: `chitty init` with three empty answers commits `title = "Circuitry Lol"`, a prefix equal to `suggest_prefix("Circuitry Lol", frozenset({"PLTH", "TASK", "OLD", "REQ"}), frozenset({"circuitry", "notes"}))`, and `old_prefixes` `["OLD", "TASK"]`; the chooser was called with exactly that `group`; `chitty show TASK-1` still works; a second `chitty init` asks nothing.
- [ ] `tests/test_init_project_identity.py::test_init_refuses_bad_answers`: in the same setup, slug `other` is refused as a rename, title `   ` is refused, and prefix answers `PLTH`, `OLD`, `bad1` are each refused naming their rule; then `CIRC` is written.
- [ ] `tests/test_init_project_identity.py::test_init_fresh_repository`: in a new repository with `_interactive()` returning true and project `taken-app` registered to another checkout, slug `taken-app` is refused, then answers `my-app`, `My App`, `MYAP` write `project = "my-app"`, `title = "My App"`, `prefix = "MYAP"`.
- [ ] `tests/test_init_project_identity.py::test_init_interrupted_changes_nothing`: when input ends after the first answer, `chitty init` exits non-zero, and the repository's files, commits and the project registry are unchanged.
- [ ] `tests/test_init_project_identity.py::test_init_without_terminal_does_not_prompt`: with `_interactive()` returning false, `chitty init` in a fresh repository and in an existing one leaves `prefix`, `title` and `old_prefixes` as init writes them today and prints the hint above.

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
