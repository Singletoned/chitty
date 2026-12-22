# chitty reference

Detailed command, configuration, and runner reference. For the live command
list and options, run `chitty --help` and `chitty <command> --help`. Every
command accepts `--json`.

## Commands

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
chitty archive                    # process every completed task before a merge request
chitty guide                      # managed `AGENTS.md` instructions for coding agents
chitty guide setup                # help an agent configure `chitty run`
chitty guide work TASK-12         # instructions for one implementation ticket
chitty guide review TASK-12       # instructions for one review ticket
chitty guide plan                 # instructions for writing and refining tickets
chitty guide rebase TASK-12       # instructions for finishing a stopped rebase
```

### Task files, IDs, and history

- Plain `chitty add` uses the default context (`tasks` in `chitty/tasks/`). It defaults
  to `to-plan` with the runner workflow and `todo` with the tickets workflow.
- In Git, tickets get sequential numbers on the configured main branch and
  provisional IDs (such as `TASK-K7Q2M4`, with `provisional: true`) off it.
  Use a provisional ID like any other ID. Outside Git, tickets use numbers.
- When a merge leaves two files sharing an ID (`chitty check` reports this),
  `chitty renumber PATH` gives that one file a new ID, keeping its slug and
  recording `moved_from`. It does not rewrite references, because a
  `depends_on` or `parent` naming the shared ID cannot say which file it meant;
  it lists each ticket naming the old ID for you to check.
- Each task has a tool-managed trailing `## History` recording creation and
  status transitions. Finished tasks can include a `## Summary` handoff via
  `chitty edit ID --summary TEXT`.
- Set `archive = "delete"` to delete completed task files at archive time
  instead of moving them to `archive/`; it also removes exact `depends_on`
  entries and requires complete Git history to avoid reusing IDs. The default,
  `archive = "move"`, keeps task files. To inspect or restore an archived task,
  work with its file directly.
- After upgrading from older versions with a `human` context, run `chitty fix`
  to assign owner `human` to unowned tickets there. Only the owner, not the
  directory, holds a ticket for a person.

## Listing and statuses

Plain `chitty list` shows non-archived `to-plan`, `planning`, `cold-read`,
`to-approve`, `todo`, `doing`, `blocked`, and `review` tasks across every
context. Repeat `-s` to filter, including `backlog` and `done`. Use `--all` for
every status (never archive folders) and `--parent TASK-1` for a parent's
direct children. Empty lists explain their active filters on stderr while JSON
stdout remains `[]`.

Each row shows status as a glyph and at most five letters:
`💤 bklog`, `📥 plan`, `📝 plnng`, `🔎 cold`, `🛂 apprv`, `📋 todo`,
`🔨 doing`, `⛔ blckd`, `👀 revw`, or `✅ done`, followed by priority
(`⏫` high, `➖` medium, `⏬` low). Titles are truncated with `…` to fit
`list_width` columns (default 100).

Rows skipped by `chitty next` carry a marker before the title:

- `👤` owned or `human`
- `🔗` waiting on a dependency
- `🏃` running
- `💔` broken dependency (details on stderr)

A separate `🚧` column marks active tickets with waiting dependents and no
unfinished or broken dependencies of their own. `--json` includes the full skip
reason as `skipped`.

### Review and returning tickets

- Review is required before `done` by default; set `review = false` to disable
  it.
- The third failed review (`review → doing`) since a task was last blocked sets
  it `blocked` with owner `human` so agents stop bouncing it.
- Workers and reviewers can return a ticket to planning with
  `chitty edit ID -s to-plan --note TEXT` when requirements are missing or
  contradictory, a design decision is unresolved, a claim about the repo is
  wrong, a criterion cannot be verified as written, or the ticket is too large
  for one session. The note must explain what was found, why the ticket cannot
  guide work, and the decision needed. Reviewers still supply a verdict per
  criterion, with at least one fail when criteria exist. Returning clears
  ownership, preserves the branch, worktree, and code, and stops the run.
- Implementation defects against clear requirements return to `doing`; external
  obstacles use `blocked`.

## Selection, dependencies, and locking

`chitty next` chooses tickets from `chitty/tasks/` in the configured
`job_order` (default `["review", "doing", "todo"]`), putting `bug`-labelled
tickets first, then sorting by priority and task ID. Omitted statuses are never
selected.

- Plain selection skips owned tickets and unmet `todo` dependencies; `doing`
  and `review` tickets ignore dependencies. Dependency completion is judged
  from the main branch.
- `--owner NAME` selects only that owner's tickets in any active status
  (`human` and empty filters are refused).
- `--mode review` chooses only `review` tickets; `--mode work` chooses only
  `doing` and `todo`.
- `--json` outputs `{"mode": "work"|"review", "id": "TASK-N"}`.
- With nothing to choose, `chitty next` and `chitty run` print `no next ticket`
  (with the mode, if given) and exit `3`.

Any number of workers and reviewers can run at once. Each `chitty run` holds an
exclusive `flock` on `.git/chitty/run/<ID>.lock` until it exits, recording JSON
with PID, actor, mode, and UTC start time. `chitty show` reports held tickets
as `running: <mode> by <actor>, process <pid>, since <HH:MM>` (or `you (...)`
when `CHITTY_ACTOR` matches). `chitty next` and other runs skip locked tickets
and `--ticket` refuses them. Locks are machine-local; concurrent sessions
updating the main checkout during setup or review merges fail loudly on Git
lock or dirty-file collisions so you can rerun.

## Runner (`chitty run`)

`chitty run` requires `autocommit = true`, `setup`, `check`, and an
`agent_command` (unless `--agent NAME` picks one from `[agent_commands]`).
`landing_check` optionally replaces `check` when landing. Commands are parsed
without a shell and must include `{mode}` and `{id}`, or `{prompt}`. Each word
expands a leading `~`.

When `{prompt}` is used, chitty passes `chitty guide <mode> <ID>` as one
argument, starting with a marker line followed by a blank line:

```text
chitty-session: role=work ticket=TASK-12 project=chitty version=1.2.3
```

`role` is `work`, `review`, `repair`, `rebase`, `cold-read`, or `triage`;
`ticket` and `project` are omitted when absent. Continued sessions keep their
role.

### Lifecycle

1. `chitty run` refreshes setup in the main checkout (committing setup changes
   separately; from a linked worktree it refuses if main's setup is stale).
2. It creates or reuses the ticket worktree, runs `setup` there, claims a
   `todo` ticket, and starts the agent from that worktree. The agent sees the
   `chitty` installed beside the runner's Python interpreter rather than a
   branch-local copy; agent binaries (`pi`, `claude`) still come from `PATH`.
3. Moving a ticket to `review` requires a clean worktree (`chitty check` flags
   uncommitted files on a branch in review).
4. Before review, `chitty run` merges `main` into the ticket branch and runs
   `setup` and `check`. Uncommitted files block the ticket for a human
   immediately; merge conflicts return it to `doing` with a
   `Review failed (integration)` note.
5. A passing review lands by fast-forwarding `main` after checks pass, adding a
   `Task: <ID>` trailer to each commit on the ticket branch so
   `git log --grep <ID>` finds the ticket's code. Reviewers do not merge or
   remove branches or worktrees.
6. If an agent exits `0` without changing ticket status and the command uses
   `{prompt}`, chitty continues the session with `-c` appended up to five times
   before failing with `was unchanged`.
7. In work mode, a failing pre-agent check on an already-`doing` ticket is
   recorded and the agent starts so it can fix it; on a `todo` ticket it exits
   `1` without starting an agent.

### Options and loops

- `--ticket ID` runs a specific ticket (cannot be combined with `--mode`,
  `--owner`, `--loop`, or `--forever`).
- `--mode work|review` filters by mode; forward extra agent flags after `--`,
  e.g. `chitty run --mode review -- --model MODEL`.
- `--owner NAME` selects only that owner's tickets.
- `--loop` keeps running until the queue is idle (waiting 60 seconds between
  runs, starting a fresh process each time) and exits `0`. `--forever` also
  waits and retries when idle. Both stop on real errors or Ctrl-C (exit `130`).

### Logs and timeouts

- Merged stdout and stderr for each attempt go under `.git/chitty/run/`; the
  runner prints `log: <absolute path>` to stderr when done.
- Session metadata appends one JSON line to
  `$XDG_DATA_HOME/chitty/usage/<project>.jsonl`.
- Call logs live at `$XDG_DATA_HOME/chitty/calls/<YYYY-MM>.jsonl` (grouped by
  UTC month). Spend by model is not in the session log; use
  `scripts/pi/tokens.py` on Pi session directories instead.
- `agent_timeout` (seconds, default `7200`, `0` disables) stops the agent and
  its child processes on timeout.
- `command_timeout` (seconds, default `3600`, `0` disables) applies separately
  to each `setup`, pre-agent `check`, and landing validation command.

### Error reporting and triage

- `error_reporter` is a command (parsed without a shell) run when `chitty run`
  exits with an error, crashes, moves a ticket to `error`, or stops a `--loop`.
  `{message}` is the error text and `{context}` is JSON with `actor`, `phase`,
  and (where known) `project`, `ticket`, `mode`, `worktree`, `log`, `log_tail`
  (up to 40 lines), `traceback`, `arguments`, and `exit_code`. Empty queues are
  not reported. A failing reporter warns without hiding the original error.
- `error_source` runs in the main checkout before landing or selecting a ticket
  (unless `--ticket` is set or another runner holds the triage lock). Non-blank
  stdout starts one triage agent session with the triage guide; `triage_model`
  selects its model. Requires `{prompt}` in the selected agent command.

## Worktrees

- `chitty worktree task 12` creates or reuses the ticket worktree, rebases it
  onto `main`, claims a `todo`/`doing` ticket for the current actor (replacing
  any existing owner), runs `setup`, and prints the absolute path. For `review`
  tickets it refuses uncommitted files, rebases, checks for forbidden changes,
  and runs `check` after `setup`.
- `chitty worktree plan NAME` and `chitty worktree hotfix NAME` create
  `plan/NAME` or `hotfix/NAME` from `main` and run `setup` (existing branches
  are refused). Names must start with an ASCII letter or digit and use only
  ASCII letters, digits, `.`, `_`, or `-`.
- `chitty worktree detached NAME [--at COMMIT]` creates a branchless worktree
  in `.worktrees/detached-NAME` (defaulting to `main`). Remove it with
  `git worktree remove --force PATH`.

## Configuration

Repository settings live in `chitty.toml` or `[tool.chitty]` in
`pyproject.toml` (not both). Tickets are read only from `chitty/tasks/` and
`chitty/tasks/archive/`, including on Git branches. Whole-repository `chitty check`
reports other folders containing tickets and asks you to run `chitty init`.
`chitty init` moves tickets from older directories into
`chitty/tasks/`, preserving IDs and archive state and adding their prefixes to
`old_prefixes`. Open unowned active tickets from `human/` become human-owned.
Init refuses conflicting destination paths; with autocommit it also refuses
uncommitted changes in the old directories. Unknown keys warn and are ignored.

- `autocommit = true`: commit task edits automatically. `chitty init
  --autocommit` enables this and commits the setup files (`chitty.toml` or
  `pyproject.toml`, `.gitignore`, `AGENTS.md`, `CLAUDE.md`) on a clean tree.
- `autoformat = "mdformat"`: format each written task file before committing.
- `chitty_version`: records the version that last ran `chitty init`. When a
  newer PyPI release exists, chitty prints an upgrade hint to stderr (skipped
  for editable installs and completions). Writes with stale setup require
  `chitty init` first (or auto-commit the upgrade when `autocommit = true`).
- `work_model` and `review_model`: optional model defaults appended as
  `--model MODEL` when neither the command nor forwarded `--` args already
  specify `--model`.
- `[agent_commands]`: named commands selectable via `chitty run --agent NAME`.
  For example, running Claude Code unattended on Haiku:

```toml
[agent_commands]
claude = "claude -p {prompt} --model haiku --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)'"
```

`bypassPermissions` lets it run tests and `chitty` commands in the worktree
without prompting, while `git push` stays denied.

### Machine-wide defaults

Put machine-wide runner defaults in `$XDG_CONFIG_HOME/chitty/config.toml`
(default `~/.config/chitty/config.toml`): `agent_command`, `work_model`,
`review_model`, `rebase_model`, and `[agent_commands]`. Repository settings
override them; `setup` and `check` stay per repository. Unknown keys and blank
values in the machine file are errors.

## Agent guides and roles

`chitty guide` prints the managed `AGENTS.md` block, which `chitty init` wraps
in `chitty:begin` and `chitty:end` markers so only chitty's text is replaced.
`chitty guide --help` lists all guides:

- `chitty guide setup`: checklist for configuring `chitty run`.
- `chitty guide work|review|cold-read|rebase [ID]`: focused role guides.
- `chitty guide plan`: instructions for writing and refining tickets.

Under `workflow = "tickets"`, only `plan`, `cold-read`, `setup`, and plain
`chitty guide` are available.

## Cross-project inbox

- `chitty suggest PROJECT TITLE -d DESCRIPTION` sends optional feedback.
  `PROJECT` is a registered name unless it contains `/`, is `.`, or starts with
  `~` or `.` (path-shaped values resolve a local repo).
- `chitty insist PROJECT TITLE -d DESCRIPTION` requests work from a registered
  project.
- The receiving repo imports both with `chitty inbox --pull`. Requests become
  `to-plan` tickets and cannot be dismissed.

## Environment variables and shell completion

- `CHITTY_ACTOR`: overrides the actor name used by `chitty whoami` and
  `chitty run`. When unset, `whoami` derives a readable name from
  `CLAUDE_CODE_SESSION_ID`, `PI_SESSION_ID`, `CODEX_THREAD_ID`,
  `CODEX_SESSION_ID`, or `ANTIGRAVITY_CONVERSATION_ID`.
- `CHITTY_READ_ONLY=1`: refuses CLI commands and MCP tools that write,
  including inbox pull and dismiss (other values are rejected; direct Python
  API callers are unaffected).
- `CHITTY_SERVE_PORT`: port (`0`–`65535`) for `chitty serve`; unset or `0`
  picks a free port.

Tab completion:

```sh
# bash
source <(_CHITTY_COMPLETE=bash_source chitty)
# zsh
eval "$(_CHITTY_COMPLETE=zsh_source chitty)"
```

## Migrating from Backlog.md

In a clean clone of the legacy repository, run `chitty init`, then
`chitty import backlog-md`. It refuses non-empty contexts and dirty working
trees, and removes converted files (including `backlog/config.yml`) in its
import commit; pass `--keep-source` to keep them.

Review the import report: statuses from `backlog/config.yml` become backlog
tickets with a status summary, unknown statuses become notes, unsupported
headings are demoted into the description, and non-task files are listed rather
than imported. Run `chitty check`, review, and commit.

## Pi

chitty no longer bundles or manages a Pi extension. Remove
`~/.pi/agent/extensions/chitty.ts` and `~/.pi/agent/chitty-extension.sha256` if
present, then restart Pi. Configure `agent_command = "pi -p {prompt}"` to pass
chitty's role instructions to Pi when using `chitty run`.
