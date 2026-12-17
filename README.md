# chitty

[![Check](https://github.com/singletoned/chitty/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/singletoned/chitty/actions/workflows/check.yml)
[![PyPI](https://img.shields.io/pypi/v/chitty)](https://pypi.org/project/chitty/)
[![Python versions](https://img.shields.io/pypi/pyversions/chitty)](https://pypi.org/project/chitty/)
[![Licence: MIT](https://img.shields.io/pypi/l/chitty)](LICENSE)

Markdown-native task tracker for repos worked on by humans and coding agents.
Put in a chitty; an agent (or you) picks it up; the file is the record.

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

Agents run the same commands, and `chitty run` hands tickets to them one at a time.

Each task is one markdown file with YAML frontmatter under
`chitty/tasks/`, e.g. `chitty/tasks/TASK-12--add-search.md`. The files are
the only state: no database, no index. The tool only ever changes the lines
it means to, so prettier and mdformat leave its output alone and diffs stay
small. See `docs/plan/` for the full design.

## Install

```sh
uv tool install chitty            # CLI
uv tool install 'chitty[mcp]'     # CLI plus `chitty mcp`
uvx chitty --help                 # run without installing
```

To develop Chitty itself, use `make install` in its clone. Each checkout,
including a Git worktree, keeps its disposable virtual environment in `.venv`;
create worktrees with `chitty worktree`, which runs `make install` there. Use
`uv run chitty` to run a worktree's own code. Do not export
`VIRTUAL_ENV` or `UV_PROJECT_ENVIRONMENT` from `.envrc`: direnv passes them down
to worktrees, where `uv` would repoint a shared install at the worktree.

Keep the global `chitty` on the latest PyPI release, as above, so other
repositories run released code. In the Chitty clone itself, `main` is usually
ahead of PyPI, and the global `chitty` would refuse to write. Add this to the
clone's ignored `.envrc`, so a bare `chitty` there, worktrees included, runs the
main checkout's `.venv`:

```sh
PATH_add .venv/bin
```

Adding to `PATH` repoints no `uv` environment, unlike the variables above.

## Use

```sh
chitty init                       # create/upgrade config and register its machine-local project inbox
chitty init --autocommit          # enable autocommit and commit the clean setup change
chitty init --workflow runner     # choose runner (or tickets) workflow
chitty import backlog-md          # convert a reviewed legacy backlog/ directory
chitty suggest other "Improve docs" -d "Explain setup."  # optional feedback
chitty insist other "Fix API" -d "Please support X."    # request a ticket
chitty inbox                      # list waiting requests and suggestions
chitty inbox --pull               # import requests and suggestions; --id ID selects
chitty inbox --id ID --dismiss REASON  # record why a suggestion was refused
chitty inbox --observations --id ID --dismiss REASON  # clear an observation
chitty whoami                     # print your stable actor name
# `add` uses the default context; use `suggest` or `insist` across projects.
chitty add "Add search" -d "Search titles and bodies." \
    --ac "Matches title" --ac "Case-insensitive" -l cli \
    --note "Useful context, repeatable."
chitty list
chitty next                       # print the next `work ID` or `review ID` action
chitty run --loop --mode work     # keep working until the queue is idle
chitty serve                      # serve the local planning page
chitty show 1                     # bare numbers mean the default context
chitty edit 1 -s doing --plan "Use casefold()." --check 1
chitty edit 1 -s review
chitty edit 1 -s done --note $'Reviewed: ready to merge.\n1: pass - tests/test_store.py'
chitty edit 1 -s done --note "Reviewed: ok." --human  # a person, from the main checkout
chitty edit 1 --note "Safari needs a polyfill."
chitty edit 1 --recall --note "Reconsider the approach."  # from main
chitty edit 1 -s blocked --note "Awaiting a product decision."
chitty add "Refine sync idea" -s backlog  # stores a default refinement note
chitty add "Rotate prod password" --owner human -d "Needs a person."
chitty renumber chitty/tasks/TASK-24--old-title.md  # one of two files sharing an ID
chitty archive HUMAN-1
chitty check [ID|PATH]...         # validate all or selected tickets; non-zero on errors
chitty fix                        # repair safe problems; fail if any remain
chitty archive                     # process every completed task before a merge request
chitty guide                      # managed `AGENTS.md` instructions for coding agents
chitty guide setup                # help an agent configure `chitty run`
chitty guide work TASK-12         # instructions for one implementation ticket
chitty guide review TASK-12       # instructions for one review ticket
chitty guide plan                 # instructions for writing and refining tickets
chitty guide rebase TASK-12       # instructions for finishing a stopped rebase
```

After upgrading, run `chitty fix` to assign owner `human` to unowned tickets in
the old `human` context. Only the owner, not the directory, holds a ticket for
a person.

`chitty serve` prints its local URL. Set `CHITTY_SERVE_PORT` to ASCII digits
from 0 to 65535 to choose its port; unset or 0 selects a free port.

Every command takes `--json`. `chitty --help` and `chitty <command> --help`
are the reference. `chitty guide` prints the managed `AGENTS.md` block; `chitty init` wraps that
block in strict `chitty:begin` and `chitty:end` markers so only Chitty's text is
replaced. Existing unmarked blocks are migrated on the next init.
`chitty guide setup` prints a repository-independent checklist for configuring
`chitty run` from the main checkout; `chitty guide --help` lists every guide
and shows example commands. `chitty guide work`, `review`, and `plan` print the
focused instructions for those roles from the packaged role files. Role guides
under `workflow = "tickets"` are limited to `plan`, `cold-read`, and `setup`;
plain `chitty guide` also works, but the other role guides refuse. Under the runner
workflow the short block in `AGENTS.md` points agents started by hand to their
matching role guide.
Work, review, cold-read and rebase take an optional ticket ID; setup and planning do not.
Plain `chitty list` shows non-archived `to-plan`, `planning`, `cold-read`, `to-approve`, `todo`, `doing`,
`blocked`, and `review` tasks across every context; repeat `-s` to filter, including backlog and
done tickets. Each row shows the status as a glyph and at most five letters: `💤 bklog`,
`📥 plan`, `📝 plnng`, `🔎 cold`, `🛂 apprv`, `📋 todo`, `🔨 doing`, `⛔ blckd`, `👀 revw`, or `✅ done`, then
the priority
as `⏫` high, `➖` medium or `⏬` low. Titles are cut with `…` so rows fit in
`list_width` columns (100 unless `chitty.toml` sets it). Rows skipped by
`chitty next` carry a glyph in a column before the title: `👤` owned or human,
`🔗` waiting on a dependency, `🏃` running, or `💔` a broken dependency, whose
message goes to stderr. A separate `🚧` column marks active tickets with waiting
dependents and no unfinished or broken dependencies of their own, including
those with another marker. `--json` gives the full reason as `skipped`. Review is required before `done` by default.
Set `review = false` to disable that requirement. Plain `chitty add` uses the
default context. In Git, tickets get sequential numbers on the configured main
branch and provisional IDs (such as `TASK-K7Q2M4`) off it. The file has
`provisional: true`; use the ID in commands and ticket references like any
other ID. Outside Git, tickets use numbers.

The third failed review (`review → doing`) since a task was last blocked sets
it `blocked` with owner `human` instead, so agents stop bouncing it.
Workers and reviewers can return a ticket for missing or contradictory
requirements, an unresolved design decision, a wrong claim about the code, files
or other tickets, a criterion that cannot be verified as written or would pass
with nothing built, or a ticket too large to finish in one session with
`chitty edit ID -s to-plan --note TEXT`. The note must explain what was
discovered, why the ticket cannot guide the work, and the decision needed. Reviewers still supply an independent
review note with one verdict per criterion, including at least one fail when
criteria exist. The return clears ownership, preserves the branch, worktree and
implementation, and ends the run without landing or starting another worker.
Find returned tickets with `chitty list -s to-plan`; `next` and `run` do not
select them. Resume planning in the existing ticket worktree, then follow normal
planning and cold-read readiness before `todo`. Implementation defects against
clear requirements return to `doing`; external obstacles requiring help use
`blocked`. Workers keep cheap reversible implementation choices.
Use `--parent TASK-1` to show a parent's direct children.
`--all` includes every status but never archive folders.
When a merge leaves two files sharing an ID, which `chitty check` reports,
`chitty renumber PATH` gives that one file a new ID, keeping its slug and recording `moved_from`. It does not rewrite references, because a
`depends_on` or `parent` naming the shared ID cannot say which file it meant;
it lists each ticket naming the old ID for you to check.
`chitty next` chooses tickets in the configured `job_order` (default
`["review", "doing", "todo"]`), then puts tickets labelled `bug` first, then
uses priority and task ID, from `chitty/tasks/`. Omitted statuses are never selected. Plain selection
skips every owned ticket; `chitty list` uses the same skip rules and reports
ownership, human context, unmet `todo` dependencies, and broken dependency
references. `doing` and `review` tickets ignore dependencies; dependency
completion is judged from the main branch. Use `--owner NAME` to select only that
owner's tickets in any active status.
`human` and empty owner filters are refused. Its `--json`
output is `{"mode": "work"|"review", "id": "TASK-N"}`. `--mode review` chooses
only among `review` tickets and `--mode work` only among `doing` and `todo`, in
the same order. With nothing to choose, `chitty next` and `chitty run` print
`no next ticket` (with the mode, if given) and exit 3, which no other failure
uses. `chitty run --mode MODE` does the same, so
`chitty run --mode review -- --model MODEL` gives reviews their own model. Any
number of workers and reviewers may run at the same time. Each `chitty run`
holds a lock on its ticket until it exits, an exclusive `flock` on
`.git/chitty/run/<ID>.lock` that the kernel releases however the run ends. The
lock file records JSON with the process ID, actor, `work` or `review` mode, and
UTC start time. `chitty show` reports a held ticket as `running: <mode> by
<actor>, process <pid>, since <HH:MM>` (local time), or `running: you (<actor>,
<mode>, process <pid>, since <HH:MM>)` when the actor is this session's
`CHITTY_ACTOR`; `--json` and MCP show give the same answer as `"you"`. `chitty
list` marks it `🏃`; `chitty next` and other runs skip it and `--ticket` refuses it
with the holder's process ID. Locks are machine-local. The sessions all update
main checkout during setup and review merges, so a Git lock or
dirty file collision fails loudly; rerun the affected session. `--mode` cannot be
combined with `--ticket`. `chitty run` requires
`autocommit = true`, `setup` (for example, `setup = "make install"`), `check`
(for example, `check = "make check"`), and an `agent_command`, unless `--agent
NAME` selects an entry from `[agent_commands]`. `landing_check` optionally
replaces `check` when landing. Both commands are parsed without a shell; it
must include `{mode}` and `{id}`, or `{prompt}`.
Chitty replaces placeholders after splitting it;
`{prompt}` contains `chitty guide <mode> <ID>` output as one argument.
Each prompt Chitty sends starts with a marker line, followed by a blank line:

```text
chitty-session: role=work ticket=TASK-12 project=chitty version=1.2.3
```

Fields are space-separated `key=value` pairs in that order. `role` is `work`,
`review`, `repair`, `rebase`, `cold-read` or `triage`; `ticket` and `project`
are omitted when absent. `version` is the Chitty version. Continued sessions
retain their role. Commands without `{prompt}` and guides copied by hand have no
marker.

If the agent exits 0 but leaves the ticket's status unchanged, Chitty continues
the same session when the command has `{prompt}`: it runs the command again with
a continuation prompt in place of `{prompt}` and `-c` appended, up to five times
per run, then fails with `was unchanged`. A command with only `{mode}` and `{id}`
is not continued.
`chitty run` creates or reuses the ticket worktree, runs setup there, claims a
`todo` ticket, and invokes
the configured agent from that worktree. The agent uses the `chitty`
executable installed beside the runner's Python interpreter, rather than a
branch-local `chitty`; `pi` and `claude` still come from the global `PATH`.
This behavior is implemented without changing `chitty.toml` on the branch.
Moving a ticket to `review` requires a clean worktree. `chitty check` flags
uncommitted files on the current ticket branch while it is in review; work
branches can remain dirty during development. Before a review `chitty run`
merges the main branch into the ticket branch, then runs setup and check, so
the reviewer sees exactly what would land. Uncommitted files instead block the
ticket for a human immediately, without starting a reviewer. Merge conflicts
still move it back to `doing` with a `Review failed (integration)` note and
count towards the failed-review limit. A passing review lands by fast-forwarding `main` only
after these checks pass; the reviewer should not merge or remove branches or
worktrees. Without `chitty run`, merge `main` into the ticket branch in its
worktree, run the configured checks, and only then fast-forward `main`. In work
mode, a failing check on an already-`doing`
ticket is recorded as `Check failed before this session: ...` and the agent
starts so it can fix the branch. A failing check on a `todo` ticket exits 1
with `check failed before <ID> started: ...`, leaving the ticket unchanged and
starting no agent. Choose a ticket with `chitty run
--ticket ID`; pass agent options with `chitty run -- --model MODEL`. Use
`chitty run --owner NAME` to select that owner's tickets; it cannot be combined
with `--ticket`. It
succeeds only when the agent commits a status change, so
`chitty run --loop --mode work -- --model MODEL` keeps running until the queue
is idle, waiting 60 seconds between successful attempts, then exits 0. Use
`--forever` instead of `--loop` to also wait and retry when idle. Each attempt
starts a fresh process, so it picks up code landed by the last run. Both modes
stop on any real failure or interruption (Ctrl-C exits 130), and cannot be used
with `--ticket`. Without either flag, `chitty run` still exits 3 on an idle
queue. Each loop pass checks configuration and refreshes setup before selecting, so a broken configuration exits 1 and stops the loop. Each agent
session appends one JSON line to the machine-local
`$XDG_DATA_HOME/chitty/usage/<project>.jsonl` usage log (or the platform data
directory when `XDG_DATA_HOME` is unset), including the ticket, actor, timing,
and statuses. The separate machine-local call log at
`$XDG_DATA_HOME/chitty/calls/<YYYY-MM>.jsonl` (or the platform data directory)
records call timing, front end, command, option names, exit code, error, project
and actor. Files are grouped by UTC month and can be deleted individually.
The shared writer is available for CLI and MCP integration; it does not yet
record calls automatically. Spend by model is not in the session log; run
`scripts/pi_tokens.py` on the Pi session directories instead. Empty lists explain
their active filters on stderr while JSON stdout remains `[]`.
`chitty import backlog-md` refuses non-empty contexts, reports mappings. It refuses to run unless the Git working tree is clean, untracked
files included, and removes the converted files in its import commit; use
`--keep-source` to retain them. Each task has a tool-managed trailing
`## History` that records its creation and status transitions. Finished tasks can include a `## Summary` handoff via
`chitty edit ID --summary TEXT`. To inspect or restore an archived task, work
with its file directly.

Enable tab completion by adding one of these lines to your shell startup file:

```sh
# bash
source <(_CHITTY_COMPLETE=bash_source chitty)
# zsh
eval "$(_CHITTY_COMPLETE=zsh_source chitty)"
```

`chitty whoami` derives a stable readable name from `CHITTY_ACTOR` (when set),
or a coding harness session identity: `CLAUDE_CODE_SESSION_ID`, `PI_SESSION_ID`,
`CODEX_THREAD_ID`, `CODEX_SESSION_ID`, or `ANTIGRAVITY_CONVERSATION_ID`. `CHITTY_ACTOR` is for people and other tools. `chitty run` sets it for its
agent and descendants so they share one actor name. For standalone Pi sessions,
use Pi's native `PI_SESSION_ID` or set `CHITTY_ACTOR` in the environment.

Set `CHITTY_READ_ONLY=1` to refuse CLI commands and MCP tools that write,
including inbox pull and dismiss. Unset it for normal operation; other values
are rejected. This does not restrict direct Python API callers.

Set `autoformat = "mdformat"` in repository config to run a formatter on each
written task file before any autocommit. Set `setup` to the command that prepares
each ticket worktree before the agent starts; it is parsed without a shell.
For manual work, `chitty worktree task 12` creates or reuses the ticket worktree,
rebases it onto the configured main branch, claims a `todo` or `doing` ticket
for the current actor, and runs the same setup, printing its absolute path for
`cd` or scripts. Claiming replaces any existing owner. A clean worktree stops on rebase conflicts;
finish or abort the rebase and run the command again. With uncommitted work,
conflicts abort the rebase and setup runs on the old base. For review tickets it
first refuses uncommitted files, rebases onto the configured
main branch and refuses forbidden changes, then runs the configured check after
setup. Failures or uncommitted files after the check leave the worktree intact.
`chitty worktree plan NAME` and `chitty worktree hotfix NAME` create new
`plan/NAME` or `hotfix/NAME` branches from the configured main branch and run
setup; existing branches are refused. Names must start with an ASCII letter or
digit and contain only ASCII letters, digits, `.`, `_` or `-`, and must also be
valid Git branch names. Setup failures leave the worktree in place and report
its path on stderr. `chitty worktree detached NAME [--at COMMIT]` creates a
branchless worktree in `.worktrees/detached-NAME`, runs setup and prints its
absolute path. It uses the configured main branch by default; `--at` resolves
relative to the caller's checkout. Remove it with
`git worktree remove --force PATH`. Set
`agent_command` to the default agent invocation, for example
`"pi -p {prompt}"`.
The optional `agent_timeout` is a non-negative integer number of seconds and
defaults to 7200; set it to `0` for no limit. On timeout, `chitty run` stops the
agent and its child processes and exits with an error.
Each selected ticket attempt saves merged agent stdout and stderr to one log
under `chitty/run/` in Git's common directory (usually `.git`). The runner
prints `log: <absolute path>` to stderr when the attempt ends.
The optional `command_timeout` is a non-negative integer in seconds, defaulting
to 3600; `0` disables it. It applies separately to each setup, pre-agent check,
and landing validation invocation. Setup and landing timeouts follow their
existing error handling; check timeouts follow check failure routing, including
continuing work on an unfinished ticket when appropriate.
Optional `error_reporter` is a command, parsed without a shell like `agent_command`,
that runs when `chitty run` exits with a Chitty error, crashes, or moves a ticket
to `error`. `{message}` is the error text and `{context}` is JSON containing
`actor`, `phase` and, where known, `project`, `ticket`, `mode`, `worktree`,
`log`, `log_tail` and `traceback`. The tail contains up to 40 lines from the
setup or check log for those phases, otherwise from the run log. Empty queues are not reported.
It also runs when `chitty run --loop` stops, with phase `loop` and context keys
`arguments` and `exit_code`. A failing reporter prints a warning and does not
hide the original error.

Optional `error_source` runs in the main checkout before landing or selecting a
ticket, unless `--ticket` is named or another runner holds the triage lock. It is
split like a shell and run without one; nonblank stdout starts one triage agent
session with the errors and triage guide. `triage_model` selects its model.
Source or triage failures stop the run and are reported with phase `triage`.
Both settings must be non-blank, and when a source is set the selected agent
command must include `{prompt}`.

Machine-wide runner defaults can go in `$XDG_CONFIG_HOME/chitty/config.toml`
(default `~/.config/chitty/config.toml`): `agent_command`, `work_model`,
`review_model`, `rebase_model`, and an `[agent_commands]` table. Repository
settings override individual defaults and command names. Other settings, including
`setup` and `check`, remain per repository. Unknown keys and blank values in the
machine file are errors; `chitty init` does not copy these defaults into a repo.

Additional commands go in `[agent_commands]`; `chitty run --agent NAME` uses one
for that run only. An unknown name lists available entries, and the selected
entry is validated like `agent_command`. Optional root-level `work_model` and
`review_model` (or keys directly in `[tool.chitty]` in `pyproject.toml`) set
independent model defaults for unattended runs. Chitty appends `--model MODEL`
only if neither the selected command nor forwarded arguments after `--` already
specify `--model`; an agent receiving a default must accept that option.
Existing model arguments take precedence, without Chitty rewriting them.
Each word expands a leading `~`; `{mode}` and `{id}` become `work`, `review`,
or `repair` for an error ticket, and the selected ticket ID. `{prompt}` can replace both placeholders when the
agent accepts Chitty's role instructions as one argument. For example, this entry
runs Claude Code unattended on Haiku with `chitty run --agent claude`:

```toml
[agent_commands]
claude = "claude -p {prompt} --model haiku --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)'"
```

`bypassPermissions` lets it run tests and `chitty` commands in the ticket
worktree without prompting; `git push` stays denied because publishing is a
person's decision, and a passing review lands on `main` through `chitty run`.
`chitty init --autocommit`
enables
`autocommit = true` and commits only the repository setup files it changed
(`chitty.toml` or `pyproject.toml`, `.gitignore`, `AGENTS.md`, and `CLAUDE.md`); it refuses a
dirty Git working tree. When `chitty run` lands a ticket, it adds a
`Task: <ID>` trailer to each commit on the ticket branch so
`git log --grep <ID>` finds the ticket's code. Set `archive = "delete"` to delete
completed task files at merge-request time instead of moving them to `archive/`;
it also removes exact `depends_on` entries and requires complete Git history to
avoid reusing IDs. The default, `archive = "move"`, retains task files.

`chitty_version` records the Chitty release that last ran `init`. When a newer
release is available, Chitty prints `chitty <version> is out: run uv tool
upgrade chitty` to stderr. The check is skipped for editable installs and
completion requests. Reads work with stale setup, but writes without
`autocommit` require `chitty init` first;
with `autocommit = true`, Chitty commits the setup upgrade separately before
writing. `chitty run` also refreshes setup before starting the agent: in a main Git
checkout it commits changed setup files separately. From a linked worktree it
leaves setup alone, but refuses to run when the main checkout's setup is older
or unrecorded; run `chitty run` from the main checkout instead. Repository
settings live in `chitty.toml` or `[tool.chitty]` in `pyproject.toml` (not
both), with one configured context, `tasks`, in `chitty/tasks/`; other
`[contexts.*]` settings (such as `random_ids` and per-context `review`) are
ignored. Tickets in other `chitty/` directories, such as `HUMAN-` and
`BACKLOG-` tickets, keep their IDs and can be shown, listed, edited and
archived, but `chitty next` and `chitty run` never select them. Unknown
configuration keys are ignored with a warning. Use `chitty suggest PROJECT` for
optional feedback, or `chitty insist PROJECT TITLE -d DESCRIPTION` to request
work from a recorded project. The receiving repository imports both with
`chitty inbox --pull`; requests become `to-plan` tickets and cannot be dismissed.
For suggestions, `PROJECT` is a registered name unless it contains `/`, is `.`,
or starts with `~` or `.`; those path-shaped values resolve a local repository.

## Migrating from Backlog.md

From a clone of the legacy repository, run `chitty init`, then
`chitty import backlog-md`. Review its report: statuses declared in
`backlog/config.yml` become backlog with one summary per status, unknown statuses
become backlog notes, unsupported headings are demoted into the description, and
non-task files or folders are listed rather than imported. Run `chitty check`,
review and commit the generated tasks. Clean converted source files, including
`backlog/config.yml`, are removed by the import; delete any remaining reported
non-task files or folders when accepted.

## Develop

chitty tracks its own work with chitty: the tickets are in `chitty/tasks/`, and
`AGENTS.md` holds the instructions its coding agents follow. `package.json`
only pins the prettier version that the formatter round-trip tests run against;
chitty itself has no JavaScript.

```sh
make install    # uv sync --all-extras; npm ci (pinned prettier)
make check      # ruff, pyright
make test       # pytest (functions with fixtures)
make mutate     # overnight mutation report for main in tmp/mutate/
make format
```

Tests that use the inbox take the `repo` or `cli` fixture.

## Pi

Chitty no longer bundles or manages a Pi extension. Existing copies may still
autoload; inspect and remove `~/.pi/agent/extensions/chitty.ts` and
`~/.pi/agent/chitty-extension.sha256` if present, then restart Pi. Configure
`agent_command = "pi -p {prompt}"` to pass Chitty's role instructions to Pi
when using `chitty run`.
