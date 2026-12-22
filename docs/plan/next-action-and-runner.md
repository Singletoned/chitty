# Next action and runner

## `chitty next`

- Picks one active ticket across all contexts, ordered by:
  - status, from `job_order` (default `review`, `doing`, `todo`); statuses left
    out are never picked;
  - bug-labelled tickets first;
  - effective priority: the highest priority among the ticket and all active,
    unfinished tickets waiting on it, directly or transitively, using `priorities`
    (default `high`, `medium`, unset, `low`); unlisted names come last;
  - number of distinct tickets held up, larger first;
  - ID.
- While any non-archived ticket outside `done` and `dropped` has the label
  `main-check-failed`, select only such tickets, in normal order. The hold
  applies even when none is eligible in the selected mode.
- Skips:
  - human-context tickets and tickets owned by `human` on ordinary agent selection;
  - on plain runs, owned tickets, except `todo` and `doing` tickets owned by
    an agent in `[agent_commands]`;
  - `error` tickets, which require explicit repair selection;
  - `review`, `doing` and `todo` tickets with an unfinished or broken dependency.
- `chitty list` marks skips: `👤` human, `🔒` held by another owner,
  `🔗` waiting on a dependency, `💔` a broken dependency. It marks `🚧` on
  active chain endpoints that have waiting dependents and no unfinished or
  broken dependency of their own, independently of skip and dependency markers.
- `--owner human` selects tickets waiting on the person, in the same order and
  contexts as `list --owner human`. Mode and label filters still apply.
- Prints `work ID` or `review ID`. `--json` and the read-only MCP `next` tool
  give `{mode, id}`. `--count N` lists up to N currently eligible tickets in
  runner order as `mode ID title`, or a JSON list of `{mode, id, title}`. It
  does not predict tickets that may become eligible later.
- Repeat `-l` / `--label` to select tickets carrying every given label, without
  changing their relative order. On an empty result, report how many eligible
  tickets the labels excluded. The MCP `next` tool accepts a `label` list.
- `--mode review` allows `review`; `--mode work` allows `doing` and `todo`.
  Repeat to allow several; none allows all. Mode filtering comes before the
  dependency check, so a bad reference in the other mode cannot block this one.
- Nothing to pick: `no next ticket` (or `no next ticket for --mode review or
  work`) on stderr, exit 3, so idle differs from broken (exit 1). Every ticket
  waiting on a dependency counts as idle. The summary lists waiting blockers,
  then human-owned tickets, then other owned tickets with their owners, each on
  its own line when present. Each list is capped, with a count of remaining
  entries. Other skip counts appear on a final comma-separated line. With
  `--owner`, other owners count as `not owned by X` instead. `chitty run` exits
  3 the same way.

## `chitty run`

- `--mode plan` resumes one answered planning session whose ticket is `planning`
  or `to-approve` first, then recovers an
  unlocked interrupted session using its saved session and worktree. If there is
  no saved session, it leaves the ticket alone as a hand-planned ticket. Otherwise it stops
  at the waiting limit or claims the first unowned `to-plan` ticket and runs one
  planning session. Records and session metadata live in the Git common
  directory under `chitty/plan/`; planning takes the ticket's run lock in `plan`
  mode. Stop planning sessions started before upgrading, as their old locks are
  not observed. It requires `[plan_commands]` start and resume, and does not
  perform work-run preflight, triage, landing, branch cleanup or log pruning.
  Combined with review or work, those modes run first, including their preflight,
  triage and pending landing; planning runs only when selection is idle. Idle
  exits 3; `--loop` stops and `--forever` waits and tries again. Plan cannot be
  combined with `--owner`, `--label`, `--errors`, `--ticket`, `--agent` or extra arguments.

- Before starting, preflight reports every missing required setting in one error;
  it does not run setup, select a ticket, or launch an agent until the error is
  fixed. The configuration looks like this (use the repository's actual
  commands):

  ```toml
  autocommit = true
  setup = "make install"
  check = "make check"
  agent_command = "pi -p {prompt}"
  ```

  `autocommit`, `setup`, and `check` are always required. The default
  `agent_command` is required unless `--agent NAME` selects a command from
  `[agent_commands]`. The error names the config file it checked and includes
  an example for each missing setting.
- At the start of every run, under the landing lock and after pruning stale
  worktree registrations, remove local ticket branches whose tips are contained
  by `main_branch`; this precedes pending landings. A merged branch is kept if
  its ticket exists and is not `done`, its run lock is held, its worktree is dirty
  or has a merge/rebase in progress, it is the main checkout, or worktree/branch
  removal fails. Also remove merged `plan/` branches whose newest reflog entry
  is over 24 hours old, subject to the same worktree checks; keep branches with
  no reflog. Ignored files do not make the worktree dirty. Emit
  `removed merged branch <b>` or `kept merged branch <b>: <reason>` to stderr.
  Before starting a new planning session, the plan loop also removes that
  ticket's merged `plan/loop-<id>` branch, regardless of age, under the landing
  lock with the same worktree checks. Unsafe or failed removal blocks the ticket
  with the reason.
- A plain run first lands any non-archived `done` ticket that still has a
  branch named for its ID, in ID order. It lands one, then exits 0; the next
  run refreshes setup first. `--ticket` skips this.
- Selection: as `chitty next`, including `--mode`. Plain runs skip owned tickets
  at every status; entering `review` clears the owner unless explicitly set.
  `--owner NAME` takes only that agent's tickets, at any active status. `--errors` selects only
  `error` tickets and supplies a repair prompt; it cannot be combined with
  `--ticket`, `--mode`, or `--owner`.
- Repeat `-l` / `--label` to filter selection as in `next`; loop children receive
  the same labels. Labels cannot be combined with `--ticket` or `--errors`.
- Refused: `--mode` or `--owner` with `--ticket`, `--owner human`, empty
  `--owner`, and the `--errors` combinations described above.
- After selecting a ticket and until its attempt ends, inhibit idle sleep using
  `caffeinate` or, if unavailable, `systemd-inhibit`; without either, proceed
  silently. The inhibitor follows the runner PID and its errors do not stop work.
- Works from any worktree: finds the main checkout, makes or reuses a ticket's
  worktree, claims a `todo` ticket on its branch, then runs `setup` there before
  starting the agent.
- The agent uses the `chitty` beside the runner's Python, not the branch's.
  A temporary directory containing only a symlink to that executable precedes
  the inherited `PATH`; other commands use the inherited `PATH` unchanged.
  `pi` and `claude` come from `PATH`. The branch's `chitty.toml` is untouched.

### Agent command

- Non-interactive agents receive stdin from the null device; planning join retains
  the terminal stdin.
- `{mode}` is `work`, `review`, or `repair` for an error ticket.
- Split like a shell, then placeholders replaced per word.
- `{prompt}` is the `chitty guide <mode> <ID>` output, as one argument.
  Each prompt begins with `chitty-session: role=work ticket=TASK-12 project=chitty version=1.2.3`,
  then a blank line. Fields are ordered space-separated `key=value` pairs;
  role is `work`, `review`, `repair`, `rebase`, `cold-read` or `triage`, ticket
  and project are omitted when absent, and version is the chitty version.
  Continuations retain the session role. Commands without `{prompt}` and guides
  copied by hand have no marker. Without `{prompt}` the command must have
  `{mode}` and `{id}`.
- Arguments after `--` go to the agent.
- `work_model`/`review_model`/`rebase_model`/`triage_model` add `--model MODEL`
  for that mode only when using `agent_command`, unless the command or forwarded
  arguments already give `--model`. Named agents use their own model. Triage
  forwards no arguments. chitty has no `--model` option of its own.
- Success means the ticket's committed status changed. An error repair must
  finish in committed `review` or `blocked`. Otherwise the runner blocks it on
  its branch, records the error, worktree, branch HEAD and run log, and continues
  the loop.
- Exit 0 with the status unchanged, and the command has `{prompt}`: run again
  with the continuation prompt and `-c` appended, up to `MAX_CONTINUATIONS`
  (1) time. Before failing, ask in one final continued session why it stopped
  and what concrete step comes next; include its answer and output in the error,
  or honor a status change. Then fail with `still <status> after N continuations
  with no new work committed`. The failure is recorded as `error` unless a work agent
  committed nothing, in which case the selected status is restored and the run
  stops. `{mode} {id}` commands are not continued.
- `agent_timeout` (default 7200 seconds, `0` no limit) applies per session. On
  expiry: `SIGTERM` the agent and its descendants, `SIGKILL` after
  `AGENT_KILL_GRACE_SECONDS`, print `agent timed out after N seconds`, exit 1.
- `agent_idle_timeout` (default 1800 seconds, `0` disables) applies per session.
  Log growth, a new worktree HEAD or a change in Git status or the modification
  time of a listed path resets the idle clock. On expiry, stop the process tree
  and record an error with the agent output. The total timeout takes precedence.
- `command_timeout` (default 3600 seconds, `0` no limit) applies separately to
  each setup, pre-agent check and landing validation command. On expiry, stop
  the command and its descendants with SIGTERM, then SIGKILL after the grace
  period. Setup and landing timeouts use their existing error paths; check timeouts use the usual check
  failure routing, including continuing an unfinished work session. A timeout on
  a `todo` ticket with no work stops the run, as a non-zero exit does.
- If an agent session fails before any commit, restore the selected ticket status,
  leave uncommitted files untouched, and stop the loop with an error.
- The agent stays in the runner's process group and session, so the terminal
  and Ctrl-C work. Never `start_new_session`. During agent, setup and check
  commands, SIGINT, SIGTERM and SIGHUP stop the command and its descendants,
  then report an interruption and exit 130. An already ignored SIGHUP remains
  ignored. Exceptions during a command also stop its process tree. Earlier
  signal handlers are restored after the command; calls outside the main thread
  do not install handlers.

### `--loop`

- Repeats, waiting `RUN_LOOP_PAUSE_SECONDS` (60) after each success, until an
  idle queue exits the loop with 0. `--forever` implies `--loop` and also waits
  after an idle queue. Each attempt is a fresh `chitty run` process, so code
  changed by a landing is reloaded.
- Takes `--mode`, `--owner`, `--agent` and forwarded arguments; not
  `--ticket`.
- Each attempt checks config and refreshes setup first. Config, setup or agent
  failure stops the loop with exit 1. SIGINT, SIGTERM and SIGHUP stop the loop
  with exit 130; an active attempt receives SIGTERM and is allowed to finish
  stopping its agent before the loop exits. Further signals are forwarded too.
  An already ignored SIGHUP remains ignored.
- Prints rules to stderr: `chitty run · HH:MM:SS` before each attempt, then
  `finished · next run at …`, `no ticket · next run at …`,
  `no ticket · stopped`, or `stopped · exit N`.

## Before a review

`main` is the base every ticket branch builds on. The runner rebases the branch
onto `main` whenever it touches it. Ticket files change only on their branch and
rebase like any other file; conflicts go to an agent, not a ticket merge.

`chitty run` prepares the worktree so the reviewer sees what would land:

1. If the ticket branch and worktree are missing, create them from `main`.
2. An unfinished merge or rebase is an error for the human; no status change.
3. Uncommitted files (untracked and not ignored included): block for `human`
   with `Review blocked (work): ...`. No reviewer starts.
4. Rebase the branch onto local `main`, with `rerere.enabled=false`. On conflict,
   run one agent session with mode `rebase` and the `chitty guide rebase` prompt
   before starting a separate reviewer. The session must finish the rebase and
   leave the worktree clean. Otherwise abort any remaining rebase and move to
   `doing` with a one-line `Review failed (integration):` note naming the
   conflicts in `main` and the paths, followed by `the rebase session failed:`
   and the session error's first line. No reviewer starts after session failure.
5. A branch that changes the chitty config (`chitty.toml` or `[tool.chitty]`)
   or the managed block in `AGENTS.md`: move to `doing` with
   `Review failed (work): ...`.
6. Run `setup`, then `check`. Files left uncommitted: block for `human`. Check
   failure: move to `doing` with the last 20 lines, fenced, in
   `Review failed (work)`; no agent, no usage line, exit 0.

- These moves use the run's own actor, so they count towards
  `REVIEW_FAILURE_LIMIT`. Ctrl-C during the rebase aborts it, exit 130.
- Work mode makes or reuses the worktree, rebases every work-mode ticket's branch
  onto `main` before `setup` (saving uncommitted work under
  `refs/chitty/stash/<ID>`), and claims a `todo` ticket on its branch, then
  runs `setup` and `check`. On a rebase conflict in a clean worktree, including
  ticket files, the work agent starts with the rebase prompt before setup; with
  uncommitted work, the runner aborts the rebase and restores that work. A non-zero `check` exit
  on a `doing` or `error` ticket appends a `Check failed before this session`
  note pointing to the full output in `.chitty/check.log`, leaves the status
  unchanged, and starts the agent; an `error` ticket's agent is the repair agent.
  A `todo` ticket whose branch, or whose uncommitted changes, touch files outside
  `chitty/`, or labelled `main-check-failed`, is treated the same way. Otherwise,
  if a `todo` ticket has no work outside `chitty/` and no uncommitted changes,
  a non-zero check restores it to `todo` with a note pointing to the
  worktree check log and persistent run log, reports that `main` fails with the
  last 30 lines, and creates or updates an open `main-check-failed` bug ticket
  on main. The step succeeds so the loop can start the fix ticket. A missing
  check command moves the ticket to `error` with a note naming it; no agent starts.
- Entering `review`, or `review → done`, needs a clean worktree; `blocked` does
  not. `chitty check` reports dirty files on a branch in review.
- Reviewers record a verdict only; they never merge or remove branches or
  worktrees. A manual reviewer checks `git status --short` first and blocks a
  dirty ticket for `human`.

## Landing

A ticket blocked or dropped in a work or review session lands at once when its
branch changes only that ticket's file.

On a pass, under the landing lock:

- A short main-checkout lock serializes writes and landing's clean-tree check plus
  fast-forward. Landing takes locks in order: landing lock, then main-checkout
  lock; it does not hold the latter during setup, checks or rebase.
- The main checkout must be on `main_branch` and clean.
- Refused: uncommitted files in the worktree, a changed chitty config, or a
  changed managed block in `AGENTS.md`, before or after merging.
- Rebase the branch onto `main_branch`, add task trailers and squash two or more
  bookkeeping commits into one, then run `setup` and `check`, fast-forward
  `main_branch`, and remove the worktree and branch. If fast-forward loses a
  race and the new commits touch only valid context ticket directories (whether
  configured or not),
  chitty rebases and retries without rerunning the check, assuming checks do not
  depend on ticket files. Repositories whose check validates tickets (for
  example `chitty check`) or scans `chitty/` for conflict markers (this
  repository's `make check`) do not satisfy that assumption. Once main advances,
  cleanup errors leave the ticket landed and report the remaining worktree and/or
  branch on stderr; a later run retries merged-branch cleanup. After cleanup,
  run `setup` in the main checkout under the landing lock. If it fails, the
  landing remains done; report the main checkout and setup output path, exit
  non-zero, and notify `error_reporter` under `chitty run`.
- A ticket-scoped setup, check, agent, or landing failure moves the ticket to
  `error`, records the phase, output, worktree, and agent log path in Notes, and preserves its
  branch and worktree. The exception is the work-mode non-zero `check` exit on
  a `doing` or `error` ticket described under "Before a review": the agent
  starts instead. Failures before a safe ticket handoff leave task state
  unchanged. Both these failures and moves to `error` use `error_reporter` when
  configured; its context includes the run `log` and a `log_tail` when available.
- Without `chitty run`: rebase the branch onto `main` in its worktree, run the
  checks, then only fast-forward `main`.

## Agent output log

One file per selected ticket attempt lives in `chitty/run/` under Git's common
directory. Its name includes the ticket ID and UTC timestamp with microseconds.
It contains merged agent stdout and stderr from every session in that attempt,
including rebase and continuation sessions. Setup and check logs are separate,
except that a failed check on a fresh ticket is copied into the run log.
Once the file is created, the runner closes it and prints `log: <path>`
to stderr when the attempt ends, even on failure. The path is relative to the
main checkout when possible; runner error notes use the absolute path.

## Usage log

- One JSON line per run in `$XDG_DATA_HOME/chitty/usage/<project>.jsonl` (or
  the platform data directory): ticket, mode, actor, start, elapsed seconds,
  statuses.
- No token or cost data. Spend by model comes from the agent's session files,
  for Pi via `scripts/pi/tokens.py`.
