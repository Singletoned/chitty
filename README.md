# chitty

[![Check](https://github.com/singletoned/chitty/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/singletoned/chitty/actions/workflows/check.yml)
[![PyPI](https://img.shields.io/pypi/v/chitty)](https://pypi.org/project/chitty/)
[![Python versions](https://img.shields.io/pypi/pyversions/chitty)](https://pypi.org/project/chitty/)
[![Licence: MIT](https://img.shields.io/pypi/l/chitty)](LICENSE)

Markdown-native task tracker for repos worked on by humans and coding agents.
Put in a chitty; an agent (or you) picks it up; the file is the record.

![chitty terminal demo](https://raw.githubusercontent.com/singletoned/chitty/main/docs/demo.gif)

Each task is one markdown file with YAML frontmatter under `chitty/tasks/`.
There is no database or index: the files are the only state. chitty only
rewrites the lines it means to, so `prettier` and `mdformat` leave its output
alone and diffs stay small.

## Install

```sh
uv tool install chitty            # CLI
uv tool install 'chitty[mcp]'     # CLI plus `chitty mcp`
uvx chitty --help                 # run without installing
```

<details>
<summary>Demo text transcript</summary>

```console
$ chitty init --autocommit
updated chitty.toml
updated chitty/tasks
updated ~/.local/share/chitty/inbox/app
updated .gitignore
updated AGENTS.md
updated CLAUDE.md

$ chitty add "Add search" -d "Search titles and bodies." --ac "Matches words in the title" --ac "Ignores case"
added TASK-1 chitty/tasks/TASK-1--add-search.md

$ chitty add "Fix crash on empty files" -d "Opening an empty file raises IndexError." -l bug
added TASK-2 chitty/tasks/TASK-2--fix-crash-on-empty-files.md

$ chitty list
## todo (2)
TASK-2 Fix crash on empty files | labels: +bug
TASK-1 Add search

$ chitty edit 1 -s doing --check 1
updated TASK-1 chitty/tasks/TASK-1--add-search.md actor ed

$ cat chitty/tasks/TASK-1--add-search.md
---
title: Add search
status: doing
created: 2026-12-17
---

## Description

Search titles and bodies.

## Acceptance Criteria

- [x] Matches words in the title
- [ ] Ignores case

## History

- 2026-12-17T20:32:24Z ed → todo
- 2026-12-17T20:32:25Z ed: ticked acceptance criteria
- 2026-12-17T20:32:25Z ed todo → doing

$ git log --oneline
0e27eb8 chitty: edit TASK-1 Add search
f0067d7 chitty: add TASK-2 Fix crash on empty files
d137174 chitty: add TASK-1 Add search
3cca8c1 chitty: initialize and enable autocommit
d29adeb Start app
```

</details>

## Quick start

```sh
chitty init --autocommit          # set up chitty.toml, AGENTS.md, and auto-commits
chitty add "Add search" -d "Search titles and bodies." \
    --ac "Matches title" --ac "Ignores case" -l cli
chitty list                       # active tickets across the repo
chitty show 1                     # bare numbers use the configured prefix
chitty edit 1 -s doing --check 1  # update status and tick criteria
chitty next                       # print the next ticket to work on or review
chitty serve                      # open the local planning page
chitty check                      # validate task files
chitty archive                    # move completed tickets to archive/
```

Every command accepts `--json`. Run `chitty --help` or
`chitty <command> --help` for options.

## Working with coding agents

`chitty init` adds a short managed block to `AGENTS.md` (and `CLAUDE.md`)
pointing agents to `chitty guide work`, `chitty guide review`, and
`chitty guide plan`.

To hand tickets to agents automatically, configure `setup`, `check`, and an
`agent_command` in `chitty.toml` (or run `chitty guide setup` to have an agent
configure it for you):

```toml
autocommit = true
setup = "make install"
check = "make check"
agent_command = "pi -p {prompt}"
```

Then run:

```sh
chitty run                        # pick the next ticket, work or review it
chitty run --loop                 # keep going until the queue is idle
```

`chitty run` creates a Git worktree for each ticket, runs `setup` and `check`,
starts your agent, and only fast-forwards `main` after a separate review passes.
You can also expose chitty over MCP with `chitty mcp` (needs `chitty[mcp]`).

## Documentation

- [CLI, runner, and configuration reference](https://github.com/singletoned/chitty/blob/main/docs/reference.md)
  (including shell completion, cross-project inbox, and Backlog.md migration)
- [Design notes](https://github.com/singletoned/chitty/tree/main/docs/plan)

## Develop

chitty tracks its own work with chitty: tickets live in `chitty/tasks/`, and
`AGENTS.md` holds the instructions its coding agents follow. `package.json`
only pins the `prettier` version used by the formatter round-trip tests; chitty
itself has no JavaScript.

```sh
make install    # uv sync --all-extras; npm ci (pinned prettier)
make check      # ruff, pyright
make test       # pytest
make format     # ruff format and fix
```

Use `chitty worktree` to create worktrees (it runs `make install` into a
disposable `.venv`), and `uv run chitty` to run a worktree's own code. In the
main clone, adding `PATH_add .venv/bin` to `.envrc` runs `main`'s chitty
without exporting `VIRTUAL_ENV` or `UV_PROJECT_ENVIRONMENT` to worktrees.
