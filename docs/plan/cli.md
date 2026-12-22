# CLI

`chitty --help` and `chitty <command> --help` are the command reference. This
file holds the decisions behind them.

## General

- `--json` on reads, and on writes (printing the resulting ticket).
- Every error exits non-zero with a message on stderr.
- No prompts or wizards; flags specify everything.
- Shell completion (Click's, bash and zsh) completes ticket IDs
  inside a repository, and nothing outside one.
- IDs: `TASK-13` in any case, or bare `13` for the default context. Output and
  writes use upper case. `check` reports lower-case `depends_on` entries; `fix`
  rewrites them.
- `chitty suggest` sends optional feedback; `chitty insist` sends a request
  that the receiving project must pull into a ticket. Both appear in `inbox`,
  requests first. Requests cannot be dismissed. Pulling claims requests before
  creating tickets; interrupted claims remain visible in the inbox. `inbox PROJECT`
  with the current project's name behaves like `inbox` without a name. With another
  name it can pull suggestions or dismiss selected items from a registered ownerless
  inbox; it never claims that project's requests and removes an empty registration.
  Senders write a short summary (the need, why and evidence) and leave planning,
  criteria and design to the receiving project; descriptions have no length
  limit so valid evidence is not refused.
- `forget PROJECT` removes its local shared project record and inbox, refusing
  while suggestions or observations are waiting. A later main-checkout `init`
  or whole-repository `check` records the project again.
- `contexts.toml` is ignored with a warning.
- `suggest` uses the trimmed title as the description when none is given (also
  for observations), escaping literal asterisks as in other descriptions. If
  the title cannot be stored as a description, it asks for one instead.
- `suggest` hints at live registered projects whose name parts contain an unknown
  name. A suggestion sent to an ownerless inbox warns about such near misses
  and gives its withdraw command; observations and path sends do not warn.
- `suggest --observation` records evidence without creating a ticket; `inbox --observations` lists it and `inbox --observations --id ID --dismiss REASON` clears it.

## `add` and `edit`

- `add` defaults to `to-plan` with the runner workflow and `todo` with tickets.

- `edit` accepts several IDs for status, priority, label, owner, due, difficulty,
  summary and note changes. It applies them in order, stopping at the first error;
  earlier edits remain. File and stdin input is read once.
- `-d` is required, except with `-s backlog`, which writes
  `This ticket needs refining.`
- Notes: append with `--note`/`--note-file`, or replace with
  `--set-notes`/`--set-notes-file` (empty removes the section). Replacing
  cannot be combined with appending and is refused in review.
- Description: `--description-file` is available on `add`, `edit`, `suggest` and `insist`.
- `--plan-file` and `--summary-file` are available on `edit`; `--summary`
  writes the optional final handoff section, after Notes.
- File options read UTF-8 and accept `-` for stdin; their text-option twins
  and `note`'s positional TEXT also accept a bare `-` for stdin. Only one option
  may use stdin.
- Group related tickets with an `epic:<name>` label.

## `serve`

`chitty serve` shows waiting planning records and their actions on a local page.
It listens on `127.0.0.1`, prints the URL, and uses `CHITTY_SERVE_PORT`
(default 0, an automatically selected free port).

## `join`

`chitty join ID` joins a recorded planning session with the terminal attached,
using `plan_commands.join`. It holds the ticket's run lock in `plan` mode,
refuses any held run lock, and restores a missing worktree before starting the
configured command. Joining a work session does not take the lock.

## `target`

`chitty target BRANCH` switches the main checkout to a working base, creating
it from the configured `main_branch` if needed. The choice is stored in local
Git config and shared by linked worktrees. `chitty target` prints the choice or
`none`; `chitty target --clear` switches back to `main_branch` and clears it.
Setting or clearing requires a main checkout without tracked changes. If the
recorded branch is deleted, clear the target before continuing.

## `mr`

`chitty mr` pushes the recorded target and creates or replaces its GitHub pull
request or GitLab merge request into the configured `main_branch`, using `gh`
or `glab` respectively. It supports HTTPS and SSH remotes, including nested
GitLab groups. It compares local branch tips for
completed tickets and uses the target branch's remote, defaulting to `origin`.
With `push_tickets = false`, it fetches remote main and pushes a deterministic
copy without Chitty setup or ticket files, refusing missing remote main and
merge commits to rewrite. The local target is unchanged. Run it only when the
person or a ticket explicitly says to.
Before pushing, it runs the required `mr_check_command` with a draft-checking
prompt; its output replaces the description. Run it only when the person or a
ticket explicitly says to.

## `worktree`

Task, plan and hotfix worktrees warn on stderr about uncommitted files in the
main checkout, which will not be included in the worktree.

- `worktree task ID` creates or reuses the runner's ticket branch and worktree
  from any checkout, runs the main checkout's configured setup under the ticket
  run lock, and prints only the absolute worktree path. Before setup, work
  tickets rebase onto the configured main branch; `todo` and `doing` tickets
  are then claimed for the current actor, replacing any existing owner. An actor
  is required before creating a ticket worktree. Conflicts stop a clean
  worktree for resolution; with uncommitted work they abort the rebase and
  setup proceeds on the old base. Setup failures retain the worktree and report
  its path on stderr. Finished or archived tickets and
  review tickets without a branch are refused. Before setup, review worktrees
  must be clean, are rebased onto the configured main branch, and are checked
  for forbidden config, managed guide and protected-path changes. Refusals
  leave the ticket and worktree for the reviewer; conflicts abort the rebase.
  After setup, review worktrees also run the configured check and must be clean.
- `worktree plan NAME` and `worktree hotfix NAME` create a new branch from the
  configured main branch and run the same setup. Existing branches are refused;
  worktree directories are `.worktrees/plan-NAME` and `.worktrees/hotfix-NAME`.
  Plan worktrees add `/tmp/` to Git's shared exclude file, ignoring untracked
  scratch files there across all worktrees unless repository rules unignore them.
  Names start with an ASCII letter or digit and otherwise contain only ASCII
  letters, digits, `.`, `_` or `-`; Git also validates the resulting branch.
- `worktree detached NAME [--at COMMIT]` creates `.worktrees/detached-NAME`
  with detached HEAD, using the same name rule and setup. The commit defaults to
  the configured main branch; explicit commits resolve in the caller's checkout.
  An existing registered worktree is reused and setup rerun only when its HEAD
  is detached at the resolved commit; files are not reset or cleaned. Other
  existing directories are refused. Remove a mismatched worktree with
  `git worktree remove --force PATH`. Setup failures retain and report its path.

## `show`

- Accepts one or more IDs, resolves them all before output, and prints them in
  order separated by a blank line. JSON returns an array for multiple IDs.
- Text puts branch changes before the ticket, naming the worktree when a local
  branch is checked out. JSON keeps its existing `changed_on` data. A branch
  copy that cannot be parsed has status `unreadable`; a deleted copy has null
  status in JSON.
- Piped text summarises History; `--history` or terminal output shows it in full.
  JSON and all other sections remain unchanged.
- `--section NAME` prints only the named section body, case-insensitively;
  History is always full. Empty sections error, and it cannot be used with `--json`.

## Filter tokens

`list`, `next` and `run` accept positional `@owner`, `+label`, `#label` and
`key:value` filters alongside options. Labels must all match; different owners
conflict. For `run`, only arguments after `--` are passed to the agent.

## `list`

- Default statuses: `to-plan`, `planning`, `cold-read`, `to-approve`,
  `todo`, `doing`, `blocked`, `error`, `review`, from every context. `-s`
  narrows and repeats; it can add `backlog` and `done`. `--all` is every
  status. A search includes archived tickets; otherwise they are excluded.
  `--blockers` and `--queue` always exclude archives.
- `--queue` shows the eventual `run --loop` queue in order, without headings or
  markers, on terminals and pipes alike. JSON uses the normal list entries.
  It cannot be combined with `--status`, `--all`, `--owner human`, `--blockers`
  or `--by-epic`; an empty queue reports `nothing queued` on stderr.
- `--owner human` (or `@human`) selects errors, blocked tickets and approvals in
  any context, plus default-status tickets owned by `human` or `untestable`. It
  orders statuses as error, blocked, to-approve, to-plan, planning, cold-read,
  todo, doing, review; it cannot be combined with `-s`, `--all` or `--queue`.
  Label and search filters still apply.
- `--blockers` lists only chain ends, ordered by effective priority (including
  all transitive dependents), then descending dependent count and ID. Filters
  select chain ends, but dependents come from all active tickets. Text always
  shows full status, title, count and sorted IDs; JSON returns `id`, `status`,
  `title`, `priority` and `holds_up`.
- `--by-epic` groups filtered tickets by their first `epic:` label, showing
  active parent tickets from selected contexts even when filtered out. Heads
  are not members, so groups are one level deep; unknown parents use the label
  as a heading, and unlabelled tickets come last. Groups and members follow list
  order. Piped headings show the parent and member count; terminal members are
  indented. It cannot be combined with `--json` or `--blockers`.
- Order: selected statuses, then tickets labelled `bug`, then `high`, `medium`
  or unset, `low`. `--json` uses the same order.
  - 2026-11-25: tickets labelled `bug` sort first within each status.
- Piped output groups tickets under `## <status> (<count>)`, with full titles and
  optional priority, marker words, `blocking`, open-question count and sorted labels separated by ` | `. It is
  intended for reading, not parsing; use `--json` for structured data.
- Terminal rows: `TASK-12  🔨 doing  ⏫  Add search to the task list  [cli,search]`.
  - Status glyphs: `💤 bklog`, `📥 plan`, `📝 plnng`, `🔎 cold`, `🛂 apprv`, `📋 todo`, `🔨 doing`,
    `⛔ blckd`, `💥 error`, `👀 revw`, `✅ done`.
  - Priority column only when a listed ticket has one: the configured priority
    glyph, or blank for unset, unconfigured, or glyphless priorities.
  - Skip column, only when needed: `👤` human, `🔒` held by another owner,
    `🔗` waiting, `🏃` running, or `💔` broken (message on stderr).
    Every unfinished ticket that is not running, human or owned shows `🔗` or
    `💔` for its dependencies, whatever its status.
  - A separate blocker column, only when needed, shows `🚧` for an active ticket
    with waiting dependents and no unfinished or broken dependency of its own,
    even when it has another marker. It considers dependents across all active
    tickets, even when the list is filtered.
  - Labels in `LABEL_GLYPHS` and `epic:` labels show as glyphs. Open questions also show `❓`, once even with the `question` label.
  - Titles are cut with `…` to fit the smaller of `list_width` and the terminal width when stdout is a terminal, counting emoji as two
    columns; labels stay whole. No branch.
- JSON and MCP keep status words and add `skipped`: `👤 human`,
  `🔒 held by <owner>: not in agent_commands` for an unconfigured owner,
  `🔒 held by <owner>` for a configured agent's review ticket,
  `🔗 waits on ID[, ID...]` (with ` (dropped)` after each dropped dependency),
  or `💔 <message>`.
- An empty result reports its filters on stderr; stdout (JSON too) stays empty.

## `check` and `fix`

- `check` is read-only. It accepts mixed IDs and paths, or checks all files when omitted. IDs select every matching checkout file, including archived files. Errors exit non-zero; warnings do not.
- `fix` applies safe repairs, reports what remains, and exits non-zero only
  for remaining errors. It never rewrites warning-only Markdown: use backticks
  for literal delimiters in code.
- Autocommit runs `fix` on written files first; only errors block it.

## `archive`, `renumber`

- `archive` with no ID processes every non-archived `done` ticket in one
  batch; run it before a merge request.
  - `archive = "move"` (default): move into `archive/`, History
    `… → archived`.
  - `archive = "delete"`: delete the file and its History, remove exact
    `depends_on` entries elsewhere; numbers stay used, read from Git.
- `renumber` without a path first resolves shared IDs, keeping the file with the
  earliest History transition (path breaks ties), then renumbers provisional
  tickets, on a branch containing main's tip (or outside Git). On a branch it
  renumbers only provisional tickets whose IDs have no file on main. Only
  tickets before `doing` are eligible; explicit provisional paths in later
  statuses are refused. References in those tickets are still updated. It lists
  ambiguous references once for review and prints `renumbered <old ID> -> <new ID> <path>`
  on stdout for each ticket. If there is nothing to renumber, it prints
  `nothing to renumber` on stderr; on a stale branch, it prints
  `rebase onto main first; nothing changed` on stderr. Both cases exit 0.
  Tickets linked by an untouched disk or branch ticket stay provisional; each
  is reported on stderr as `not renumbered <old ID>: <ID> links to it in <field>`.
  Landing reports the same warnings and renumbers under the landing lock;
  `chitty land` and the runner print `renumbered <old ID> -> <new ID>` on
  stdout for each ticket when the renumbering is retained.
  With `--json`, stdout is a list of renumbered
  tickets, empty when nothing changes.
- `renumber PATH` repairs two files sharing an ID, as a merge of two branches
  can leave. Such files collapse into one ticket for `show`, `edit` and
  `list`, so it takes a path. It refuses a path that is not a ticket in
  `chitty/tasks/`. A unique ID is renumbered on main, with its references
  rewritten.
  - The file keeps its slug, gets the next ID, and records `moved_from`.
  - References are never rewritten: a `depends_on` naming a shared
    ID cannot say which file it meant. It lists every ticket naming the old ID
    for a person to check.
- Both commands allocate IDs like `add`: sequential numbers on the configured
  main branch or outside Git, and provisional IDs marked `provisional: true`
  otherwise.
