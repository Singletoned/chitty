# Config

- In `chitty.toml` at the repo root (written by `chitty init`) or `[tool.chitty]`
  in `pyproject.toml`. Both is an error.
- Root discovery checks each directory for configuration before stopping at a
  Git boundary (`.git` file or directory). `CHITTY_ROOT` overrides discovery.
- Unknown keys warn and are ignored.
- New settings are optional, and their defaults generally keep existing
  behaviour, so configs never need migrating. A missing `workflow` defaults to
  the runner for unversioned, unparsable, or versions at most `0.5.0` (with
  trailing zero parts ignored); later versions default to tickets-only. Release
  `0.5.0` upgraded existing runner repositories before init could record an
  explicit workflow, so it belongs on the runner side of the boundary. This
  makes tickets-only chitty the default for new setups without changing
  existing runner setups.
- Settings with no safe default (`setup`, `check`, `agent_command`) fail where
  `chitty run` needs them.

```toml
format = 1
prefix = "TASK"
# old_prefixes = ["OLD"] # preserve resolution after changing prefix
autocommit = false # required; true commits each write
# push_tickets = true # init --no-push-tickets sets false; false requires chitty.toml
# project = "name" # registered name; `chitty run` needs it, `init` derives it
# title = "Name" # nonblank human-readable project title
# main_branch = "main" # init selects origin/HEAD, current main/master, local or origin
#                      # main/master, then current branch; writes only if not main
chitty_version = "0.1.2" # written by init; warns when setup is stale
# workflow = "tickets" # or "runner"; init --workflow sets it; absent resolves from chitty_version
review = true # done only through review → done; default follows workflow
# autoformat = "taidy format" # run on each written task file
# setup = "make install" # run in each ticket worktree before the agent
# check = "make check" # validates the worktree before the agent; also on landing unless landing_check is set
# format_command = "make format" # format and commit tracked changes before the review check
# landing_check = "sh scripts/check_linux.sh" # replaces check on landing only
# agent_command = "pi -p {prompt}" # pass the role guide as one argument
# cold_read_command = "pi -p {prompt}" # run by chitty cold-read
# mr_check_command = "pi -p {prompt}" # required by chitty mr; prints the checked description
# error_reporter = "sump capture chitty --message {message} --context-json {context}"
# idle_command = "terminal-notifier -title chitty -message {message}" # once per idle streak in run --loop
# error_source = "sump new chitty" # triage source
# agent_timeout = 7200 # seconds; 0 is no limit
# agent_idle_timeout = 1800 # seconds without activity; 0 disables
# command_timeout = 3600 # seconds per setup or check invocation; 0 is no limit
# work_model = "provider/model" # only for agent_command when no model is given
# review_model = "provider/model"
# rebase_model = "provider/model"
# triage_model = "provider/model"
# job_order = ["review", "doing", "todo"] # statuses `next`/`run` pick, in order
# priorities = ["⏫high", "➖medium", "", "⏬low"] # highest first; "" places tickets with no priority
archive = "move" # or "delete"
# list_width = 100 # terminal titles fit the smaller of this and terminal width; piped titles are whole
# protected_paths = ["src/chitty/__init__.py"] # files only main may change

[agent_commands]
# name = "command" # chosen for one run with `chitty run --agent NAME`

[label_owners.untestable]
work = "human" # entering todo or doing; or a configured agent name
review = "human" # entering review

[join_commands]
# writer = "agy -c" # interactive continuation for the named agent

[plan_commands]
start = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --session-id {session} -p {prompt}"
resume = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --resume {session} -p {prompt}"
join = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --resume {session}"
```

A `todo` or `doing` ticket owned by a merged `[agent_commands]` name runs
with that agent; `chitty run --agent` overrides it. Other owners hold tickets.

The optional repository-only `[label_owners.LABEL]` tables assign owners on status
changes. Steps are `work` (todo or doing) and `review`; owners must be `human`
or a name in the merged `[agent_commands]`. Conflicting labels fail the edit;
an explicit owner, including an empty owner, overrides the rule.

The optional `[join_commands]` table maps names from the merged `[agent_commands]`
to non-blank interactive continuation commands. `chitty join` uses the command
for the latest recorded work agent in the ticket worktree when there is no planning record.
`agy --help` describes `agy -c` as continuing the most recent conversation; it
does not say whether selection is restricted to the working directory, so verify
which conversation opens before sharing information.

The optional `[plan_commands]` table configures planning sessions. Each key is
optional; `start` and `resume` require `{session}` and `{prompt}`, while `join`
requires `{session}`. Values must be non-blank strings and unknown keys are errors.

Commands are split like a shell (no shell runs them) and placeholders are
substituted per word. `work_model`, `review_model`, `rebase_model`, and
`triage_model` supply mode defaults only for `agent_command`, when neither the
command nor forwarded arguments give a model. Named agents use their own model.
`format_command` runs without arguments before the review check, whenever that
check runs. Tracked changes are committed even when `autocommit` is false; a
failed formatter leaves its changes uncommitted. `autoformat` remains separate.
`command_timeout` applies separately to format, setup, pre-agent check and landing
validation commands. Timeouts follow the existing setup, check and landing
failure routing; a check failure may still allow an unfinished work session.
Before landing or selecting a ticket, `error_source` runs without a shell and
prints new errors on stdout; nonblank output starts one triage session using
`triage_model` if set and the default command is selected. Named tickets skip triage, as do runners that cannot
acquire the triage lock. With a source configured, the selected agent command
must include `{prompt}`. Both settings must be non-blank. The optional non-blank
`idle_command` runs once on the first empty attempt of each `chitty run --loop`
idle streak, with `{message}` replaced by the full no-ticket explanation. A
successful attempt ends the streak. Command failures warn without stopping the loop.

## Project identity

When stdin and stdout are terminals, explicit `chitty init` asks for the project
slug, title and ticket prefix if `title` is missing. Enter accepts the displayed
default; invalid or already registered choices are refused. Existing slugs cannot
be renamed. The suggested prefix avoids other registered projects, reserved and
old prefixes, and takes sibling directory names into account. Changing the prefix
preserves the old one in `old_prefixes`. Answers are collected before setup writes
anything. Non-interactive init prints a hint instead; automatic upgrades never ask.

## Machine-wide runner defaults

`$XDG_CONFIG_HOME/chitty/config.toml` (default `~/.config/chitty/config.toml`)
optionally supplies `agent_command`, `work_model`, `review_model`, `rebase_model`,
`[agent_commands]`, and `[join_commands]`. Repository values override each scalar and each command
name independently. All values and command names must be non-blank; unknown keys
and invalid TOML are errors. Other settings remain per repository, and `chitty init`
validates and writes repository configuration without copying machine defaults.

## Contexts

- Every repository has one configured context, `tasks`, in `chitty/tasks/`.
  When top-level `prefix` is set, its `prefix` and `old_prefixes` are used;
  otherwise those from the `default_context` table are used. Every other
  `[contexts.*]` setting (including `random_ids` and per-context `review`) is
  ignored. Whole-repository `chitty check` warns about ignored keys per table;
  loading configuration and checking individual tickets remain silent.
- To restart numbering under a new prefix, on `main` set the top-level `prefix`
  to the new prefix and add the old prefix to top-level `old_prefixes` (a list
  of strings). Old IDs remain resolvable, and all prefixes must be unique.
- `chitty init` moves tickets from other directories into `chitty/tasks/`,
  preserving filenames, IDs and archive state. It adds moved prefixes to
  `old_prefixes`; open, unowned active tickets from `human/` become human-owned.
  It refuses colliding paths and, with autocommit, dirty old folders. Empty old
  folders are removed. Tickets outside `tasks/` are not read; a whole-repository
  `chitty check` reports old folders containing tickets and asks for `chitty init`.
- For existing configurations init copies the default context's prefix and old
  prefixes to the top level when `prefix` is missing, then removes ignored
  context keys and empty context tables. It reports each removed key.
- Whole-repository `chitty check` warns when another recorded project uses the
  same prefix. Main-checkout `chitty init` and whole-repository checks record the
  current prefix in machine-local shared state; checks in worktrees and read-only
  checks only read records. Old prefixes do not count.
- Tickets are local to a repository. Send work elsewhere with
  `chitty suggest PROJECT TITLE`; the receiver runs `chitty inbox --pull`.
  `PROJECT` is a registered name; it is a path only if it contains `/`, is `.`,
  or starts with `~` or `.`.

## Review loop limit

- The third `review → doing` since the ticket was last `blocked` becomes
  `review → blocked`, owner `human`, with a note giving the count.
- Unblocking resets the count. The limit is `REVIEW_FAILURE_LIMIT` in
  `store.py`, not a setting.

## Writes

- Each write runs `fix`, then `autoformat`, then `autocommit`. Unresolved fixes
  stop the last two.
- `archive = "delete"` deletes done files and removes their IDs from other
  tickets' `depends_on`. ID allocation then reads Git deletions, including
  uncommitted ones, and fails on shallow or missing history.

A leading emoji in a priority entry is its glyph.
