# Changelog

Written by `make release` from the tickets each release landed
(`src/chitty_dev/release_notes.py`). Do not edit by hand.

## v0.17.0 (2026-12-22)

### Fixed

- Plan loop: claim tickets by status, not owner (TASK-10492)
- `chitty forget` removes a registration (TASK-10551)
- Planning page: show to-approve tickets with no plan record (TASK-10562)
- Reviewer blocks a ticket: land it on `main` when its branch has no code (TASK-10582)
- `chitty init` on a feature branch records it as `main_branch` (TASK-10583)
- Land follow-up tickets: `chitty land` refuses them on a ticket branch without code (TASK-10584)
- Plan loop: replace its own merged branch instead of blocking (TASK-10587)
- Repair with no code change: keep the ticket in `review` (TASK-10593)
- Runner stopped by a signal: stop its agent's process tree (TASK-10594)
- Plan loop: lock the session before claiming its ticket (TASK-10601)
- Loop stopped by a signal: let the attempt stop its agent (TASK-10602)
- Runner killed: its agent keeps the ticket locked (TASK-10603)
- Inbox own project name: accept it with `--pull` and `--dismiss` (TASK-10607)
- Removed directory: say so instead of a traceback (TASK-10608)

### Changed

- `chitty init` asks for project slug, title and prefix (TASK-10466)
- Prefix chooser: suggest a short ticket prefix from a project name (TASK-10468)
- Recall: apply a pending mark (TASK-10501)
- Cross-project sends: state the need, receiver plans (TASK-10506)
- Plan guide: weigh automation before adding guide text (TASK-10521)
- Suggest to a near-miss name: point to the real project (TASK-10529)
- Guide: do not change other projects; send work (TASK-10534)
- Human ticket: close from `todo` or `doing` in one step (TASK-10539)
- Recall: runner applies on exit (TASK-10558)
- Recall: planning loop applies on exit (TASK-10559)
- Recall: apply marks at run start (TASK-10560)
- `chitty target BRANCH`: work on a feature branch in place of `main_branch` (TASK-10563)
- `chitty mr` pushes a copy without chitty files when `push_tickets = false` (TASK-10564)
- `chitty mr`: a small agent checks the description before it is used (TASK-10565)
- `chitty mr`: push the target and open or update its merge request (TASK-10567)
- `push_tickets` setting: `chitty init --no-push-tickets` records it (TASK-10568)
- `chitty mr`: GitLab remotes through `glab` (TASK-10569)
- Self-insist: file same-project blockers from a ticket branch (TASK-10570)
- Ticket-branch add: allow follow-ups that depend on the branch ticket (TASK-10571)
- `chitty init` moves tickets from old folders into `chitty/tasks/` (TASK-10572)
- Remove "context" from help, messages and docs (TASK-10573)
- Replace the `Context` class with one ticket folder (TASK-10574)
- Suggest: unpaired title backticks, ask for a description (TASK-10578)
- `chitty land`: print renumbered IDs (TASK-10579)
- `chitty add`: default to `to-plan` with the runner (TASK-10581)
- Read tickets only from `chitty/tasks/` (TASK-10597)
- `chitty init` says when the checkout is not on `main_branch` (TASK-10599)
- One lock per ticket: planning sessions take the run lock (TASK-10606)
- Drop `contexts` from `RepoConfig` (TASK-10613)
- Review refusal: name `format_command` when the check rewrites files (TASK-M3KGBM)

## v0.16.0 (2026-12-18)

### Fixed

- `chitty add` refuses on a ticket branch (TASK-10488)
- `chitty list`: drop the inbox notice (TASK-10508)
- Landing: run `setup` in the main checkout after fast-forward (TASK-10510)
- Legacy `owner` plus `parent` keys break every read (TASK-10517)
- `chitty insist` refuses registered Chitty projects (TASK-10519)
- Refuse labels containing spaces or option-like text (TASK-10520)
- Broken main: runner files a fix ticket and keeps going (TASK-10531)
- Hold selection for open main-check-failed tickets (TASK-10532)
- Plan worktree tmp/: ensure it is ignored (TASK-10535)
- Unreadable branch copy breaks `show` and `list` (TASK-10538)
- Trailer rewrite: honour `commit.gpgsign` (TASK-10542)
- Inbox pull: one bad suggestion aborts all (TASK-10547)
- Title-only suggestion: keep its text on retitle (TASK-10550)
- Sections list error: name the bad line (TASK-10554)

### Changed

- Missing old ID: name the ticket it became (TASK-10507)
- Cold-read setup: document `cold_read_command` (TASK-10511)
- `chitty next --owner human` gives the person their next ticket (TASK-10512)
- `chitty serve` glyph tooltips (TASK-10514)
- Missing-dependency hint for editable installs (TASK-10516)
- `inbox --pull PROJECT` adopts an ownerless inbox (TASK-10518)
- `--owner human` lists waiting tickets (TASK-10528)
- Plan loop: refuse when `cold_read_command` is unset (TASK-10536)
- Plan commands setup: document `[plan_commands]` (TASK-10543)

## v0.15.0 (2026-12-17)

### Fixed

- `make thorough`: fix two failing property tests (TASK-10481)
- `guide cold-read <ID>`: refusal names no way out (TASK-10486)

### Changed

- Name owned tickets when `chitty run` finds no ticket (TASK-586)
- Search archived tickets with `chitty list` (TASK-10308)
- `untestable` label: stop holding tickets (TASK-10390)
- `chitty insist`: send a request to another project (TASK-10462)
- `chitty show --section`: print one section (TASK-10464)
- Model defaults: only for the default agent_command (TASK-10465)
- `depends_on` may name a request (`REQ-<n>`) (TASK-10467)
- Map ticket prefixes to registered projects (TASK-10469)
- Request pulls are claimed: one ticket per request (TASK-10470)
- Track requested tickets' status; `chitty requests` shows it (TASK-10471)
- `chitty init` deletes ignored `[contexts.*]` settings (TASK-10472)
- Shared state: project records replace reading other checkouts (TASK-10473)
- `chitty show` with several IDs (TASK-10474)
- `chitty check`: line of broken backticks (TASK-10475)
- Plan guide: specify outcomes, not implementation (TASK-10476)
- `worktree detached` reuse: print the path (TASK-10477)
- Agents close `backlog` tickets as `done` with `--summary` (TASK-10478)
- Review a branchless ticket instead of erroring (TASK-10479)
- Cold read: open with a blockers or clean verdict (TASK-10480)
- `chitty land` message: cap IDs, keep commit subjects (TASK-10482)
- Held owner: own glyph, say why `chitty run` skips it (TASK-10483)
- `chitty run`: keep the machine awake during work (TASK-10484)
- `run --loop`: stop when idle; add `--forever` (TASK-10489)
- Landing: ignore untracked files in the main checkout (TASK-10495)
- Review guide: fail only for defects users will hit (TASK-10496)
- `format_command`: format and commit before review (TASK-10497)
- Provisional IDs: no vowels, so no words (TASK-10500)
- Recall a ticket with `chitty edit --recall` (TASK-10502)
- Label short form `+name` (TASK-10524)
- Positional filter tokens `@owner` `+label` (TASK-10525)
- `--owner` accepts `@name` everywhere (TASK-10526)
- `next` and `run` filter by label (TASK-10527)

## v0.14.0 (2026-12-11)

### Changed

- Flaky tests are bugs: say so in the work and review guides (TASK-595)
- Duplicate hints in `chitty inbox` for each suggestion (TASK-636)
- Legacy `@` owners crash 0.13.0 reads (TASK-10455)
- Legacy owner key plus owner label crashes fix (TASK-10456)
- Review verdict error: plain words, example line (TASK-10457)
- Managed block: setup is the main-checkout exception (TASK-10458)
- Warn about ignored `[contexts.*]` keys in check (TASK-10459)
- Archived Markdown problems: warn, not fail check (TASK-10460)
- Bulk `chitty edit`: several IDs (TASK-10461)
- Ticket edits: check only the edited files (TASK-10463)

## v0.13.0 (2026-12-10)

### Fixed

- Serve shows recovery for a stranded plan session (TASK-10398)

### Changed

- New repos get tickets-only config from `chitty init` (TASK-10365)
- Remove the hand-started cold-read route (TASK-10366)
- `human` context: stop holding tickets (TASK-10386)
- Owner naming an agent: run with that agent (TASK-10387)
- Owner: store as an `owner:` label (TASK-10388)
- Runs: record the agent in History (TASK-10389)
- Plan worktrees: say they take ticket files only (TASK-10391)
- Agent commands: run with stdin closed (TASK-10395)
- `chitty land`: remove the landed plan worktree (TASK-10397)
- Plan loop: say which to-plan tickets it skipped and why (TASK-10402)
- Eventual queue: what the loop will run (TASK-10405)
- Hotfix land: allow `chitty.toml` changes (TASK-10407)
- `--set-ac` keeps the criterion ticked (TASK-10408)
- Edit help: name the status changes that need `--note` (TASK-10411)
- Landing renames planning records of renumbered tickets (TASK-10412)
- Setup warnings: name the versions and the stale files (TASK-10414)
- Dismiss inbox observations with a reason (TASK-10415)
- `chitty run`: refuse unknown options (TASK-10416)
- `run --loop`: give the loop its own actor (TASK-10417)
- Plan loop: recover tickets whose planning session was interrupted (TASK-10419)
- `inbox --pull`: refuse to commit on main (TASK-10421)
- `--sections-file` criteria replace the list on `edit` (TASK-10429)
- Plan loop: skip resuming records of tickets not waiting (TASK-10432)
- Plan loop: `deferred` outcome for tickets that need others first (TASK-10433)
- Plan guide: cold-read `untestable` tickets (TASK-10434)
- Direct done: drop the `untestable` exception (TASK-10436)
- Label owners: set owner by label and status (TASK-10437)
- `Missing plan_commands`: show where and how to set it (TASK-10438)
- Sections file: strip a leading `[ ]` from criteria (TASK-10439)
- Inbox `repo` file: keep trailing spaces (TASK-10440)
- `display_path`: show paths with `..` in full (TASK-10442)
- `chitty list --queue`: show the eventual queue (TASK-10443)
- Dependencies: hold `doing` and `review` too (TASK-10444)
- Label input: `#keyword` and `@owner` (TASK-10445)
- Label display: `#keyword` and `@owner` (TASK-10446)
- Run all modes: review, work, then plan (TASK-10447)
- `chitty init` comments: own lines, not inline (TASK-10448)
- Land: accept any prefix's ticket branch, e.g. `circuit-1` (TASK-10449)
- Worktree add races prune: share one lock (TASK-10450)
- Call log: no warning after `land` removes worktree (TASK-10451)
- Owner migration: no blank line, hint `chitty fix` (TASK-10452)
- Worktree writes: lock per worktree (TASK-10453)
- Plan loop: skip `to-plan` tickets with unfinished dependencies (TASK-10454)

## v0.12.0 (2026-12-07)

### Fixed

- Cold-read count: record each read on the ticket (TASK-10214)
- Warn before an edit when a runner is working the ticket (TASK-10255)
- Keep the plan loop running when a legacy session worktree is gone (TASK-10385)

### Changed

- Add `chitty init --workflow` to choose the workflow (TASK-331)
- Add a read-only mode that refuses every Chitty write (TASK-558)
- Stop cold readers writing to the checkout they read (TASK-561)
- Stop an idle agent session after 30 minutes with no activity (TASK-585)
- Unfinished review guide wording: not a fail or block (TASK-10115)
- Log each CLI command to a local call log (TASK-10171)
- Remove `chitty move` (TASK-10183)
- One `tasks` context: ignore `[contexts]` (TASK-10185)
- Run output names ticket titles (TASK-10221)
- Mark agent sessions Chitty starts, with role and ticket (TASK-10245)
- Retry failed landings in `chitty run --errors` without an agent (TASK-10265)
- Add the call log writer, `record_call` (TASK-10277)
- Log each MCP tool call to the local call log (TASK-10278)
- Review guide and README: use `chitty worktree` (TASK-10294)
- Dead `random_ids` and context `review` code: remove (TASK-10296)
- `chitty cold-read`: move status to cold-read and back (TASK-10303)
- Review guide: start by hand with `chitty worktree` (TASK-10321)
- Remove `chitty run --check-setup` (TASK-10324)
- `chitty worktree`: warn about uncommitted files (TASK-10325)
- Add `chitty edit --set-ac-file N FILE` (TASK-10329)
- `chitty cold-read`: run the reader in the cold-read checkout (TASK-10330)
- Work guide: size means decisions, not lines (TASK-10333)
- Stop root search at the Git top level (TASK-10334)
- Let the author withdraw a ticket from `review` (TASK-10338)
- `chitty next --count N`: show the runner queue (TASK-10341)
- Ruff: wrap long lines in `src/chitty/` (TASK-10344)
- Warn about broken code spans in tickets (TASK-10347)
- Quote front matter as mdformat does (TASK-10348)
- Refuse broken code spans in ticket writes (TASK-10349)
- Planning page: send a plan back with a note (TASK-10351)
- Plan loop code: move into `chitty.planning` (TASK-10352)
- `chitty run --mode plan`: replace the script loop (TASK-10353)
- Planning page: buttons act in place (TASK-10354)
- Plan commands: `[plan_commands]` setting (TASK-10355)
- `chitty serve`: the planning page (TASK-10356)
- Planning page: edits in-process, not subprocesses (TASK-10357)
- Planning records: problem, solution and why (TASK-10358)
- `chitty join ID`: join a planning session (TASK-10359)
- Guides: name `--sections-file -` for several texts (TASK-10361)
- `--sections-file` on `add` and `edit` (TASK-10362)
- Sections file: parse several text fields (TASK-10363)
- Planning records: sessions keep summaries current (TASK-10364)
- Rebase: resolve conflicts only in the ticket's own file (TASK-10368)
- Plan loop: block a ticket whose worktree cannot be prepared (TASK-10369)
- Return to planning ends the ticket's branch (TASK-10374)
- Plan loop: plan every ticket from `main` (TASK-10375)
- Run untestable tickets with `untestable_agent` (TASK-10376)
- Empty queue: say what the person can unblock (TASK-10377)
- Notify when `chitty run --loop` runs out of work (TASK-10378)
- Approval page: sort by priority, then tickets freed (TASK-10380)
- `chitty join`: resume the untestable worker (TASK-10381)
- Review page in `chitty serve` for untestable tickets (TASK-10382)
- Cold-read checkout: find branch-only tickets (TASK-10383)
- Show: put `changed on` lines first, with worktree (TASK-10384)

## v0.11.0 (2026-12-04)

### Fixed

- Runner worktree writes use `main`'s ticket copy instead of the branch's (TASK-436)
- Init crash: `[tool.chitty]` header with a comment (TASK-10173)
- Conflicted `list` fallback reads the working tree, not `main` (TASK-10186)
- `chitty cold-read` unconfigured error names both routes (TASK-10205)
- Planning claim refusal: show the claim time and a takeover command (TASK-10208)
- `chitty path` on a conflict: fail and name each side's file (TASK-10211)
- Renumber rewrites `epic:<ID>` labels naming the old ID (TASK-10212)
- Check timeout on untouched `todo` ticket stops the run (TASK-10216)
- Keep `--ac`/`--ac-file` in command-line order (TASK-10222)
- Clear the human owner when a blocked ticket returns to review (TASK-10226)
- Re-claiming a planned ticket: refuse another planner (TASK-10230)
- Old `parent:` on a ticket branch must not break `chitty list` (TASK-10231)
- Refused `chitty land` restores the branch it rewrote (TASK-10237)
- Lock main checkout for whole `inbox --pull` and backlog import (TASK-10244)
- Allow `--set-ac` with `--check` on one criterion; warn on checkbox text (TASK-10247)
- Bare `-` as `chitty note` TEXT reads stdin (TASK-10249)
- Let `chitty guide setup` run before `workflow = "runner"` is set (TASK-10256)
- `chitty land` fails first time when `main` moved (TASK-10259)

### Changed

- Hide dead empty inbox registrations from project lists (TASK-50)
- `chitty list --blockers`: what each chain end holds up (TASK-66)
- Remove one note by its reference with `--rm-note` (TASK-69)
- Show `🔗 waits on` in `chitty show` for unfinished dependencies (TASK-70)
- Prefix each note with its time and actor (TASK-73)
- Separate-reviewer refusal: say a subagent review is a self-check (TASK-209)
- Tell agents to leave tickets unchanged while another run holds the lock (TASK-234)
- Triage new errors in `chitty run` before choosing a ticket (TASK-256)
- Add `chitty list --needs-human`: what waits on the person, most important first (TASK-257)
- Label emoji in `chitty list`, and 🙋 only as a label (TASK-261)
- Config: top-level `prefix` and `old_prefixes` (TASK-267)
- Edit and archive tickets in unconfigured directories under `chitty/` (TASK-280)
- Add `make mutate` report of surviving mutants (TASK-295)
- Make suggest --create work with a path (TASK-304)
- Let chitty inbox list any project's inbox (TASK-305)
- Review `defect: fail` line for a defect no criterion covers (TASK-307)
- Check warns: blocked ticket with all dependencies done (TASK-317)
- Landing cleanup failure must not mark a landed ticket error (TASK-328)
- Make `chitty init --autocommit` report a missing `git` without a traceback (TASK-409)
- Rewrite the config into its standard layout in `chitty init` (TASK-414)
- Stop `chitty run`, not `error`, when a stalled agent committed nothing (TASK-445)
- Repair agent fails: block the ticket, keep `run --loop` going (TASK-454)
- Prune `chitty run` agent logs older than 30 days (TASK-465)
- Name the agent log in `chitty run` error notes (TASK-466)
- Show a conflicted ticket: `chitty show` prints the conflict and each side's change (TASK-473)
- Say why the queue is empty when `chitty next` finds no ticket (TASK-490)
- Let `chitty inbox --pull` import one suggestion (TASK-493)
- Stale write after a branch retitle leaves two files for one ID (TASK-494)
- Warn on large ticket files in `chitty check` (TASK-499)
- Report a `chitty run --loop` stop to `error_reporter` (TASK-502)
- Rank `chitty next` by the priority of the tickets a ticket holds up (TASK-565)
- Worker guide: allow workers their own extra worktrees (TASK-567)
- Squash bookkeeping commits when `chitty run` lands a ticket (TASK-573)
- Name a `dropped` dependency in the waits-on marker (TASK-600)
- Show other branches' changes to a ticket in `chitty show` on `main` (TASK-603)
- Show `due` in `chitty list` and filter with `--due-before` (TASK-627)
- Set and clear `due` with `chitty add --due` and `chitty edit --due` (TASK-628)
- Add `chitty edit --question TEXT` and `--answer N TEXT` (TASK-630)
- Mark open questions in `chitty list` (TASK-631)
- Record the agent model in run logs and agent error notes (TASK-657)
- Keep a passed ticket `done` when a dirty main checkout stops landing (TASK-679)
- Let `--human` close `untestable` tickets from `todo` or `doing` with `--summary` (TASK-10022)
- Report runner `error` moves to `error_reporter` (TASK-10061)
- Cold-read guide names the worktree holding the ticket (TASK-10069)
- `chitty land` lands a passed ticket branch with code (TASK-10075)
- Start the agent on a `todo` ticket whose failing check may be its uncommitted work (TASK-10076)
- Plan guide: start cold reads with `chitty cold-read <ID>` when configured (TASK-10080)
- Tell agents to send observations with `chitty suggest --observation` (TASK-10083)
- Tell planners to land `plan/` branches with `chitty land` (TASK-10088)
- Explain each runner setting in the config `chitty init` writes (TASK-10140)
- Remove the unused ticket-write refusal formatter (TASK-10141)
- Require patched OpenTelemetry for the MCP extra (TASK-10142)
- Remove unused Git and guide declarations (TASK-10145)
- Add a `to-approve` status for planned tickets waiting for a person (TASK-10159)
- List by epic: `chitty list --by-epic` (TASK-10163)
- Note duplicates in `chitty check`: report a merge's repeated references (TASK-10164)
- Mark tickets changed on other branches with 🌿 in `chitty list` (TASK-10165)
- Report runner crashes to `error_reporter` (TASK-10166)
- Ask Git about a checkout once per `Repo`, so tests run faster (TASK-10168)
- Pure `upgrade_config` for `chitty init`, with an upgrade property (TASK-10172)
- Plain `chitty list` output when piped, for agents (TASK-10174)
- Summarise History in piped `chitty show` (TASK-10176)
- Add `error_source` and `triage_model` settings (TASK-10178)
- Add the `triage` role guide (TASK-10179)
- Show 🚧 beside other list markers (TASK-10180)
- Landing: ticket edits in any `chitty/` directory (TASK-10181)
- Remove `chitty add -c` (TASK-10182)
- `chitty init`: write top-level `prefix`, no contexts (TASK-10184)
- Plain `assert` in the six files `unittest2pytest` cannot parse (TASK-10188)
- Remove `RepoTestCase` and `CliTestCase`; ban `unittest.TestCase` (TASK-10196)
- Guides: drop a ticket that will not be built, not close it `done` (TASK-10201)
- Check runner setup: `chitty run --check-setup` (TASK-10217)
- `chitty check` accepts ticket IDs as well as paths (TASK-10219)
- Add `chitty worktree` for ticket worktrees (TASK-10236)
- Dismiss an inbox suggestion with a reason, without pulling it (TASK-10250)
- Hint `chitty edit --status` for an unknown `status` command (TASK-10258)
- Add `--question-file`, `--answer-file` and MCP question fields (TASK-10261)
- Ask a stalled agent why it stopped and note the reason (TASK-10262)
- Stop a stalled agent after two idle sessions, not six (TASK-10263)
- Remove `list -c` and other context filters (TASK-10279)
- Add `plan` and `hotfix` kinds to `chitty worktree` (TASK-10282)
- Guides: use `chitty worktree` to start by hand (TASK-10283)
- Mutation script: move to `src/chitty_dev/`, not shipped (TASK-10287)
- Detached worktrees: add to `chitty worktree` (TASK-10290)
- Unconfigured directories: every whole-repo reader (TASK-10295)
- Prepare a hand review as `chitty run` does (TASK-10301)
- Claim tickets in `chitty worktree task` (TASK-10305)
- Landed plan branches: remove worktree and branch (TASK-10306)
- Land `hotfix/` branches with `chitty land` (TASK-10307)
- Review worktree by hand: run the check (TASK-10322)
- Clear the owner on entering `review` (TASK-10326)
- `chitty worktree task`: rebase reused branches (TASK-10327)
- Ruff: lint and format `src/chitty/` (TASK-10335)

## v0.10.0 (2026-11-29)

### Fixed

- Runner starts no agent when its ticket changed status while it prepared the worktree (TASK-665)
- Make `chitty path` use the branch's own copy on a `plan/` branch, as `show` does (TASK-10012)
- Apply `fix` repairs to the ticket a `plan/` branch edit just wrote (TASK-10051)
- Prefer session identity over inherited `CHITTY_ACTOR=human` (TASK-10062)
- Escape control and line-breaking characters in `render_scalar` (TASK-10072)
- Renumber only provisional tickets that have not started work (TASK-10089)
- On a planning branch, read every ticket from the current checkout (TASK-10095)
- Say when the check command left changes in the worktree (TASK-10102)
- Let `chitty land` land a `task-<n>` branch that changed only its own ticket (TASK-10116)
- `chitty init` commits its setup changes when `autocommit` is on (TASK-10124)
- Allow first-time `chitty init` and `import` in a worktree when `main` has no Chitty config (TASK-10127)
- Let the work or review step resolve a ticket that changed on both its branch and `main` (TASK-10130)
- Land a ticket-only `task-<n>` branch after a work session (TASK-10137)

### Changed

- Send observations to a project inbox with `chitty suggest --observation` (TASK-117)
- Add `chitty land` to land a `plan/` branch as one commit (TASK-340)
- Match `--replace-in-description` across rewrapped whitespace (TASK-584)
- Accept the `dropped` status through MCP (TASK-601)
- Warn instead of refusing when another branch changed a ticket edited on a `plan/` or `hotfix/` branch (TASK-602)
- Choose ticket sources with four Git calls per unmerged ticket branch (TASK-604)
- Split a leading emoji off each `priorities` entry as its glyph (TASK-633)
- Add only the target workflow's settings when `chitty init` upgrades a config (TASK-651)
- Require a Summary to drop a ticket, and refuse dropping a `done` one (TASK-652)
- Refuse `chitty add -s dropped`, and keep random-ID tickets in `backlog` (TASK-653)
- Refuse archiving a `dropped` ticket (TASK-654)
- Let agents withdraw a suggestion they posted (TASK-684)
- Return branch warnings from the MCP `note` and `archive` tools (TASK-10034)
- Let a worker edit its own ticket on its branch after `main` changed it, with a warning to merge (TASK-10040)
- Off `main`, renumber only the provisional tickets the branch adds (TASK-10068)
- Say in every runner error note how to retry the ticket (TASK-10077)
- Leave a linked provisional ticket provisional instead of failing bare renumbering (TASK-10078)
- Add `chitty cold-read <ID>` to run a configured cold-read command (TASK-10079)
- Show each priority glyph from `priorities` in `chitty list` (TASK-10081)
- Remove the `parent` field from ticket files (TASK-10084)
- Turn each `parent:` into an `epic:<ID>` label on setup upgrade (TASK-10085)
- Remove `--parent` from `add`, `edit` and `list`, and children from `show` (TASK-10086)
- Support repeatable `--ac-file` and `--ac -` in `add` and `edit` (TASK-10103)
- Allow `chitty guide plan` and `cold-read` under `workflow = "tickets"` (TASK-10104)
- Clear `human` owner when leaving `blocked` for planning or work (TASK-10111)
- Say which number `renumber` passed over and why (TASK-10123)
- Allow blocking a ticket with a dirty worktree (TASK-10125)
- Accept a ticket ID in `chitty renumber` (TASK-10131)
- Keep the failing check output when `chitty run` says main fails the check (TASK-10132)
- Backlog importer rejects valid comments and nonnumeric task IDs (TASK-10133)
- Allow `--human` to close `backlog`, `to-plan`, or `planning` tickets as `done` with `--summary` (TASK-10135)
- Read machine-wide defaults for runner agent settings (TASK-10138)
- Warn in `chitty check` when the managed guide block does not match the workflow (TASK-10139)
- Check dependencies against the ticket index of `main` read once per command (TASK-EA7X7N)
- Read only the own ticket's file from each ticket branch (TASK-SNYWDV)

## v0.9.0 (2026-11-27)

### Fixed

- Mark conflicted tickets in `chitty list` instead of failing (TASK-472)
- Renumber any ticket to the next number and rewrite references to it (TASK-660)
- Ticket guard refuses when branch and main copies are identical (TASK-667)
- Say that nothing was saved when the check refuses a move to `review` (TASK-674)
- A stale inbox repo path makes every command fail with Not a directory (TASK-10003)
- Read stdin for a bare `-` in text options that have a `-file` twin (TASK-10011)
- Put only the runner's `chitty` on a worker's `PATH`, not its whole `.venv/bin` (TASK-10019)
- `git.worktree_for_branch` hides `git worktree list` failures (TASK-10023)
- Write one-ticket commands to the current branch's copy on every branch except `main` and `task-<n>` (TASK-10027)

### Changed

- Add a `difficulty` field to tickets: `low`, `medium` or `high` (TASK-311)
- Warn in `chitty check` on `main` about active tickets whose work is on `main` but are not done (TASK-571)
- Rewrite a ticket branch so its bookkeeping commits become one (TASK-574)
- Stop `chitty run` without erroring the ticket when `main` fails its check (TASK-583)
- Add a `dropped` status for tickets that will not be done (TASK-599)
- Parse a `## Questions` task-list section in tickets (TASK-629)
- Add a validated `priorities` list setting to `chitty.toml` (TASK-632)
- Include `## Questions` in `as_dict` and check parsing with a property test (TASK-649)
- Show `## Questions` as numbered lines in `chitty show` (TASK-650)
- Warn in `chitty init` about agent commands without `{prompt}` (TASK-675)
- Name uncommitted worktree changes, not `main`, when the pre-check fails (TASK-676)
- Let `chitty note` read its text from a file or stdin (TASK-688)
- Refuse `doing -> review` after a failed review when the branch has no new code commit (TASK-10016)
- Stop `chitty guide cold-read <ID>` when the ticket is not in `cold-read` (TASK-10020)
- Add the `to-plan` status and make returns go there (TASK-10029)
- Move `planning` tickets to `to-plan` when repository setup upgrades (TASK-10031)
- Refuse writes to a ticket another actor is planning (TASK-10032)
- Tell planners to claim a ticket with `planning` before planning it on a branch (TASK-10033)
- Parse answers in the `## Questions` section (TASK-10035)
- Order tickets by the configured `priorities` list (TASK-10037)
- Refuse unconfigured priority names on write and report them in `chitty check` (TASK-10038)
- Accept any configured priority name in ticket frontmatter (TASK-10039)
- Accept `difficulty` in the MCP add and edit tools, and draw it in ticket strategies (TASK-10041)
- Read tickets with a context's old prefixes on branches, in references and in branch cleanup (TASK-10045)
- Number new tickets from the current prefix only (TASK-10046)
- Add an `old_prefixes` setting to contexts (TASK-10048)

## v0.8.0 (2026-11-25)

### Fixed

- Read each ref at the commit captured at the start of a command, so a deleted branch cannot crash ticket discovery (TASK-233)
- Split ticket bodies only at `\n`, so criteria can hold other Unicode line separators (TASK-451)
- Move the setup upgrade commit into `init_repo` so a failed commit is restored (TASK-464)
- Refuse moving a ticket out of doing while its worktree has uncommitted changes (TASK-491)
- Read a provisional ticket from its own branch when that branch is ahead of main (TASK-664)
- Remove merged branches of archived tickets whatever their status (TASK-672)

### Changed

- Have the reviewer check that new tests fail without the change (TASK-338)
- Parse `Task:` trailer commits from `git log` output (TASK-358)
- Add `chitty summary` to show what changed in recent hours (TASK-557)
- Find active tickets whose `Task:` commits landed work while they are not done (TASK-572)
- Use only natively wide glyphs in chitty list columns (TASK-576)
- `chitty edit -s review` runs the check silently and looks hung (TASK-582)
- Scan ticket directories once per command, not once per ticket, so `chitty list` is quick (TASK-598)
- Return a ticket to `doing` when its landing check fails after a clean rebase (TASK-609)
- Show the last session's exit, duration and output when the runner stops an agent that made no progress (TASK-610)
- Show the ticket ID and a repo-relative path in `chitty run` progress lines (TASK-611)
- Treat `/dev/stdin` and `/dev/fd/0` as stdin when refusing two stdin file options (TASK-612)
- Planning guide: check property-test generators against wrong versions instead of committing them (TASK-615)
- Count only continuations without a new commit toward the continuation cap (TASK-617)
- Let `--human` move an `error` ticket straight to `done`, with a note (TASK-620)
- Tell workers that budget, time or context is never a reason to block (TASK-624)
- Count a landing check failure as a failed review for escalation (TASK-625)
- Accept an optional `due` date in ticket frontmatter (TASK-626)
- Cache `discovered_contexts` per `Repo`, which dominates `chitty list` time (TASK-639)
- Shorten the `AGENTS.md` runner block to what the role guides do not say (TASK-642)
- Let a criterion mark regression tests, which must pass but need not fail without the change (TASK-655)
- Derive the actor from `ANTIGRAVITY_CONVERSATION_ID` (TASK-658)
- Choose and list tickets labelled bug first within each status (TASK-692)
- Escalate repeated planning returns to human with a readable summary (TASK-10000)
- Warn in `chitty check` on long tickets, bulky `todo` notes, and repeated cold reads (TASK-10001)

## v0.7.1 (2026-11-23)

No user-facing changes recorded; see the commit log.

## v0.7.0 (2026-11-22)

### Fixed

- Test archiving a referenced ticket and reading an archive from an older worktree (TASK-367)
- Add a helper that rebases a work worktree onto `main`, keeping uncommitted work (TASK-370)
- Make `init_repo` restore setup files and directories on any failure (TASK-434)
- Stop `chitty run` instead of marking a ticket `error` when the agent fails before committing (TASK-486)
- Reject criterion text containing any line break, with the single-line error (TASK-513)
- Escape lone literal asterisks in `chitty suggest` descriptions (TASK-530)
- Re-check a ticket is `done` after taking the landing lock (TASK-555)
- Ignore dot-files in context directories instead of failing every read (TASK-559)

### Changed

- Send agent output straight to a log file in `_run_agent` (TASK-276)
- Hide role guides under the tickets workflow (TASK-334)
- Plan which commits on a ticket branch are bookkeeping to squash (TASK-339)
- Give every long text option of add, edit and suggest a file form (TASK-347)
- Escape lone literal asterisks in Markdown text with a pure function (TASK-348)
- Show referenced tickets when promoting a ticket to todo (TASK-350)
- Write the runner check output to a log in the worktree, not the ticket (TASK-353)
- Read single tickets from their authoritative source, not every ref's history (TASK-378)
- Claim a `todo` ticket on its new branch instead of on `main` (TASK-384)
- Delete `git.historical_files` and `_latest_changes` (TASK-386)
- Describe provisional IDs in the guides, README and docs (TASK-390)
- Plan provisional renumbering without writing (TASK-391)
- Wire `chitty renumber` with no path to `Repo.renumber_provisional` (TASK-392)
- Keep `chitty fix` to ticket files read from this checkout (TASK-394)
- Land a pending ticket branch only when the ticket is read from it (TASK-399)
- Remove local ticket branches that `main` already contains (TASK-400)
- Refuse writes with `autocommit` on when `git` or the repository is missing (TASK-408)
- Return a ticket to planning when it leaves a test for the worker to design (TASK-420)
- Tell planners to cold-read again when a read found serious problems (TASK-421)
- Write `setup` and landing-check output to the worktree log, not the ticket (TASK-426)
- Record a runner error once in its note, not twice (TASK-427)
- Serialise writes and landings in the main checkout with one short lock (TASK-428)
- Add an optional `landing_check` setting that replaces `check` when landing (TASK-430)
- Time out the runner `setup` and `check` commands (TASK-450)
- Add the `Task: <ID>` trailer when landing, instead of refusing review without it (TASK-453)
- Tell planners to cold-read again when a ticket it builds on lands (TASK-463)
- Keep one agent log per `chitty run` ticket run and print its path (TASK-467)
- Land without a new check when `main` moved only by ticket-file commits (TASK-468)
- Show the 🔗 dependency glyph in `chitty list` for every unfinished ticket (TASK-469)
- Let a person edit a branch ticket from the main checkout with `chitty edit --human` (TASK-470)
- Mark the end of a dependency chain with 🚧 in `chitty list` (TASK-471)
- List which ticket IDs exist across the working tree, `main` and ticket branches (TASK-474)
- Pass each ticket's `provisional` flag to `ticket_source` in `Repo.source_copy` (TASK-475)
- Add `Repo.source_copy`, choosing and reading each ticket's authoritative copy (TASK-476)
- Find ticket contexts from ref file paths, not every ref's history (TASK-479)
- Read ticket listings from each ticket's authoritative source, not every ref's history (TASK-480)
- Do not error a `todo` ticket whose branch already has work when the pre-session check fails (TASK-481)
- Allow ticket writes in the ticket's own fresh worktree when `main` holds its copy (TASK-482)
- Check ticket references by ID, so a conflicted ticket does not block edits of others (TASK-483)
- Choose a ticket's source without parsing it: `provisional` from the ID (TASK-504)
- Rewrite provisional ID mentions in a parsed ticket (`rewrite_task`) (TASK-507)
- Docstrings for the store's single-ticket read functions (TASK-509)
- Docstrings for `parse` and the `Task.with_*` edits, stating their normalisations (TASK-510)
- Type section names as a `Literal`, so pyright rejects a wrong one (TASK-511)
- Edit one criterion's text without losing its checked state or the other items' formatting (TASK-512)
- Let workers resolve small edge cases without returning to planning (TASK-514)
- Reuse Git source metadata across ticket lookups (TASK-515)
- Require Python function annotations in production source (TASK-516)
- Apply provisional renumbering as one store transaction (TASK-517)
- Keep readable tickets visible when child discovery fails (TASK-518)
- Refuse renumbering when an untouched disk ticket links to an old ID (TASK-519)
- Guard provisional renumbering preflight and report bad paths (TASK-520)
- Edit existing tickets in planning worktrees (TASK-521)
- Save uncommitted worktree work under a `refs/chitty/stash` ref (TASK-524)
- Report saved work that cannot be restored after the work-mode rebase (TASK-525)
- Find a structured link to a renumbered ID in ticket frontmatter (TASK-526)
- Escape lone literal asterisks in text given to `chitty add` and `chitty edit` (TASK-529)
- Stop telling agents to escape literal asterisks (TASK-531)
- Move the logged-command helpers from `run.py` into `commands.py` (TASK-532)
- Stop `chitty check` warning about escaped asterisks and underscores (TASK-533)
- Restore saved worktree work from a `refs/chitty/stash` ref (TASK-534)
- Refuse renumbering when a ticket read from a ref links to an old ID (TASK-536)
- Run the configured check when `chitty edit` moves a ticket to review (TASK-538)
- Tell workers that `chitty edit -s review` runs the check (TASK-539)
- Let the work rebase helper leave a conflicted rebase stopped (TASK-540)
- Record a work-mode rebase failure that is not a conflict as a ticket error (TASK-541)
- Prepare the files of a provisional renumbering in memory (TASK-544)
- Rebase `todo` and `error` tickets before setup in work runs (TASK-545)
- Rebase a `doing` ticket's worktree onto `main` before setup in work runs (TASK-546)
- Choose the message for a refused ticket write in a pure function (TASK-547)
- Print `chitty renumber` results as JSON when no path is given (TASK-548)
- Describe `chitty renumber` without a path in its help and the CLI docs (TASK-549)
- Start the agent on a work-mode rebase that stops on a conflict (TASK-552)
- Say in the managed guide that a ticket lands only after a passing review (TASK-569)
- Skip the review check when HEAD has nothing beyond main (TASK-575)
- Fit chitty list titles to the terminal width (TASK-577)
- Runner error notes need a blank line before their code fences (TASK-578)
- Say when a run fails because the checks already fail on `main` (TASK-580)
- Report branch coverage, including subprocesses, from `make test` (TASK-589)
- Run the test suite with `pytest` and `pytest-xdist` (TASK-597)

## v0.6.1 (2026-11-19)

No user-facing changes recorded; see the commit log.

## v0.6.0 (2026-11-19)

### Fixed

- Rebase the ticket branch onto `main` before review and landing (TASK-374)
- Commit or restore a ticket file when a Chitty write fails after writing it (TASK-388)
- Stop `git._read_blobs` hanging on a few thousand objects (TASK-395)

### Changed

- Tell work and repair agents to finish a stopped rebase (TASK-373)
- Resolve review rebase conflicts in a separate agent session (TASK-375)
- Decide where each ticket is read from in a pure `ticket_source` function (TASK-377)
- Record runner errors in the ticket worktree, not on `main` (TASK-382)
- Add the optional `rebase_model` setting for rebase sessions (TASK-401)
- Add `git.repository_answer` to classify `git rev-parse --is-inside-work-tree` results (TASK-406)
- Make `git.is_repository` raise on `git` failures other than "not a git repository" (TASK-407)
- Make Chitty work outside Git when `git` is not installed (TASK-410)
- Resolve a config recorded at `0.5.0` or earlier with no `workflow` to the runner (TASK-415)
- Write `workflow = "runner"` when an upgrade would otherwise change a runner repository to tickets (TASK-416)
- Merge `main` again and retry when `main` moves during landing (TASK-418)
- Parse only the dependency's file when checking a dependency on `main` (TASK-425)

## v0.5.0 (2026-11-19)

### Fixed

- Start the agent when the pre-session check fails on a doing or error ticket (TASK-329)
- Stop autocommit repairing every ticket when it writes no ticket file (TASK-398)

### Changed

- Retire the Chitty Pi extension (TASK-279)
- Re-sample planned tickets for property tests after TASK-302 (TASK-303)
- Stop chitty init managing the Pi extension (TASK-321)
- Require cold reads to challenge acceptance criteria (TASK-322)
- Pass repair mode to mode-based agent commands (TASK-325)
- Route missing review branches to error repair (TASK-326)
- Add a workflow setting, tickets by default (TASK-330)
- Write a tickets-only managed block under the tickets workflow (TASK-332)
- Hide run and next under the tickets workflow (TASK-333)
- Stop ignoring `cold-read/` branches when reading ticket history (TASK-337)
- Remove guide text for rules the code already enforces (TASK-341)
- Stop telling workers to check git status before review (TASK-342)
- Let a repository declare files ticket branches must not change (TASK-345)
- Check that ticket branch commits name their ticket (TASK-346)
- Warn in chitty check when a ticket has more than five criteria (TASK-349)
- Do not leave a failed chitty edit written but uncommitted (TASK-355)
- Resolve dependencies the same way show does, across branches (TASK-356)
- Restore planning advice that TASK-336 removed (TASK-361)
- Make wording and content changes without tickets (TASK-362)
- Mark tickets owned by `untestable` with their own emoji in `chitty list` (TASK-363)
- Refuse a repair that returns a ticket to review with no change beyond its ticket files (TASK-364)
- Stop clearing `VIRTUAL_ENV` and `UV_PROJECT_ENVIRONMENT` in `chitty run` (TASK-365)
- Take sequential ticket numbers only from main's files (TASK-379)
- Add the `provisional` ticket field and a provisional ID suffix (TASK-380)
- Plan provisional renumbering and rewrite ID mentions in pure functions (TASK-381)
- Record the repair outcome in the ticket worktree, not on `main` (TASK-383)
- Give new tickets a provisional ID off `main` through `Repo.new_id` (TASK-389)
- Add Git helpers for reading ticket files at branch tips (TASK-396)
- Fail loudly when `git.is_repository` cannot run `git` inside a repository (TASK-405)

## v0.4.2 (2026-11-14)

No user-facing changes recorded; see the commit log.

## v0.4.1 (2026-11-14)

No user-facing changes recorded; see the commit log.

## v0.4.0 (2026-11-14)

### Changed

- Require reviewers to report all findings together (TASK-319)
- Accept native Pi identity without an extension warning (TASK-320)
- Let workers and reviewers return tickets to planning (TASK-323)
- Preserve agent output on timeout (TASK-324)

## v0.3.3 (2026-11-13)

No user-facing changes recorded; see the commit log.

## v0.3.2 (2026-11-13)

### Fixed

- Handle review tickets whose branch no longer exists (TASK-314)

### Changed

- Specify property tests by default when planning, and look for missed ones in cold reads (TASK-302)

## v0.3.1 (2026-11-13)

### Changed

- Report `chitty run` errors to a configured command (TASK-289)

## v0.3.0 (2026-11-12)

### Fixed

- Do not count review edits as work for review independence (TASK-286)
- Continue an agent session that ends with its ticket unfinished (TASK-288)
- Apply every `--replace-in-description`, not just the last (TASK-300)
- Let `chitty init --autocommit` stage an ignored `CLAUDE.md` symlink (TASK-301)

### Changed

- Add planning and cold-read statuses (TASK-255)
- Accept ticket IDs with an alphanumeric suffix (TASK-263)
- Read tickets with any prefix from every directory under `chitty/` (TASK-266)
- Skip `cold-read/*` branches when reading tickets from Git (TASK-268)
- Let `chitty run --mode` be given more than once (TASK-269)
- Make the order of `chitty run` jobs configurable (TASK-270)
- Stop `chitty run` reading a usage file (TASK-277)
- Mark the start and end of each `chitty run --loop` attempt (TASK-287)
- Tell cold readers to implement, and planners not to promote on a probe (TASK-298)
- Tell cold readers how to apply the planner's mutants (TASK-299)

## v0.2.1 (2026-11-11)

No user-facing changes recorded; see the commit log.

## v0.2.0 (2026-11-11)

### Changed

- Write suggestion frontmatter as YAML so any title reads back (TASK-236)
- Compare the managed `AGENTS.md` block with the merge-base, not main (TASK-237)
- Clear `VIRTUAL_ENV` and `UV_PROJECT_ENVIRONMENT` for setup and check commands (TASK-238)
- Cold-read guide: report reds in the reply, keep scratch in the worktree, filter findings (TASK-239)
- Plan guide: stub-first reds, fixed mutant lists, splitting crowded criteria (TASK-240)
- Setup guide: validate setup and check in a throwaway worktree; bootstrap targets (TASK-241)
- Replace a ticket's notes with `chitty edit --set-notes` (TASK-242)
- Replace text in a description with `chitty edit --replace-in-description` (TASK-243)
- Time out the agent started by chitty run (TASK-246)
- Tell a worker when the run lock in `chitty show` is its own (TASK-247)
- Keep section text inside its section, with a property test (TASK-249)
- Keep cold-read findings off the ticket (TASK-251)
- Decide what `chitty run` does after the agent in a pure function, with property tests (TASK-253)
- Tell workers and reviewers to stay inside their worktree (TASK-254)

## v0.1.47 (2026-11-10)

No user-facing changes recorded; see the commit log.

## v0.1.46 (2026-11-09)

### Changed

- Land waiting tickets at the start of `chitty run` (TASK-152)
- Guide agents through setting up chitty run (TASK-232)

## v0.1.45 (2026-11-09)

No user-facing changes recorded; see the commit log.

## v0.1.44 (2026-11-09)

### Fixed

- Stop `chitty run --mode work` looping on a ticket whose check fails (TASK-227)
- Stop `chitty list` re-reading git and tasks for every listed task (TASK-229)

### Changed

- Stop prefixing every Git error with `autocommit failed` (TASK-63)
- Add `--note-file` and stdin input for task text (TASK-67)
- Warn about backticks in double-quoted arguments in the generated guidance (TASK-68)
- Show status glyphs, and why `chitty next` skips a ticket, in `chitty list` (TASK-72)
- Land reviewed tickets from `chitty run` (TASK-131)
- Shrink Chitty's block in `AGENTS.md` (TASK-143)
- Run `check` before reviews in `chitty run` (TASK-150)
- Stop reviewers landing tickets, and document landing (TASK-151)
- Ask agents to make fewer calls (TASK-173)
- Stop telling workers to run `chitty inbox --pull` (TASK-179)
- Put the literal `*` instruction back in the agent prompts (TASK-181)
- Keep tickets in random-ID contexts in `backlog` (TASK-191)
- File tickets raised on a branch under `BACKLOG` (TASK-192)
- Require evidence in a review that fails a ticket (TASK-193)
- Repeat cold reads after fixes, and compare decisions with criteria (TASK-195)
- Warn in `chitty check` about indented lines inside a paragraph (TASK-198)
- Warn about unknown configuration keys instead of refusing them (TASK-201)
- Show which tickets `chitty run` is working on (TASK-207)
- Explain the `setup` and `autocommit` errors from `chitty run` (TASK-208)
- Note a successful cold read on the ticket as help for the worker (TASK-211)
- Refuse ticket branches that change `chitty.toml` (TASK-212)
- Agents use the same `chitty` as `chitty run` (TASK-213)
- Add a `main_branch` setting (TASK-214)
- Use `main_branch` instead of `main` in the code (TASK-216)
- Say "the main branch" in docs and guides (TASK-217)
- Refuse ticket branches that change `AGENTS.md`'s managed block (TASK-218)
- Refuse `chitty init` on a ticket branch, and say so in the guides (TASK-219)
- Run the unit tests in parallel (TASK-220)
- Check ticket edits in a pure function, with property tests (TASK-221)
- Leave every owned ticket out of a plain `chitty run` (TASK-222)
- Merge `main` into a ticket branch instead of rebasing it (TASK-223)
- Print the cold reader's instructions with `chitty guide cold-read` (TASK-225)
- Replace an acceptance criterion in place with `chitty edit --set-ac` (TASK-226)
- Refuse `--ac` and `--rm-ac` while a task is in review (TASK-228)
- Configure default models for work and review sessions (TASK-230)

## v0.1.35 (2026-11-06)

### Changed

- Mark Chitty's block in `AGENTS.md` with strict begin and end comments (TASK-144)
- Check PyPI every 100 `chitty` commands (TASK-161)
- Add this week's lessons to `chitty guide plan` (TASK-188)
- Let `chitty run` leave owned tickets to their owner (TASK-197)
- Don't upgrade repository setup on a ticket branch (TASK-204)
- Let `chitty run` fail a review before it starts, despite verdict lines (TASK-206)
- Stop `chitty run` pulling the inbox (TASK-210)

## v0.1.33 (2026-11-06)

### Fixed

- Stop `historical_files` swallowing Git errors (TASK-164)
- Stop `chitty init` replacing a newer Pi extension (TASK-168)
- Ignore recorded conflict resolutions when `chitty run` rebases a review (TASK-202)

### Changed

- Rebase tickets before reviews in `chitty run` (TASK-120)
- Log usage for `claude` sessions (TASK-157)
- Treat a dependency as done only once it has reached `main` (TASK-163)
- Require a line per criterion in a review verdict (TASK-166)
- Count other branches' tickets when allocating an ID (TASK-177)
- Cover `pyproject.toml` in newer-key tests, and stop version parsing failing reads (TASK-182)
- Add `--mode` to `chitty next` and `chitty run` (TASK-186)
- Point the `AGENTS.md` block at `chitty guide plan` (TASK-187)
- Add `chitty renumber` to repair tickets sharing an ID (TASK-189)
- Add a `BACKLOG` context with random IDs (TASK-190)
- Have cold reads implement tickets in a detached worktree (TASK-194)
- Tell workers to see a regression test fail, and to stop on a wrong ticket (TASK-196)
- Exit 3 when `chitty next` or `chitty run` has no ticket (TASK-199)
- Stop concurrent `chitty run` sessions taking the same ticket (TASK-200)

## v0.1.30 (2026-11-05)

### Changed

- Let `chitty run` run a chosen ticket with `--ticket` (TASK-138)
- Log usage for failed and interrupted runs (TASK-148)
- Give each `chitty run` session one actor, whatever the agent (TASK-154)
- Let `chitty run` switch agent with `--agent` (TASK-156)
- Alert when a newer Chitty is out (TASK-159)

## v0.1.29 (2026-11-05)

### Changed

- Log the model and rough cost of each ticket session (TASK-127)
- Pick the right copy of a ticket when commits share a second (TASK-184)

## v0.1.28 (2026-11-05)

### Fixed

- Do not fail `chitty run` when a passed review removes its worktree (TASK-153)

### Changed

- Have agents get their prompt from `chitty guide` (TASK-142)

## v0.1.27 (2026-11-05)

### Fixed

- Commit the old path when `edit --title` renames a task under autocommit (TASK-116)
- Allow writes from a checkout that already holds the latest ticket version (TASK-128)
- Do not install the Pi extension from a linked worktree (TASK-129)
- Count only continuations without progress towards the Pi cap (TASK-130)
- Stop subagents starting the ticket from an inherited Chitty flag (TASK-147)

### Changed

- Refuse ticket writes when the latest version is on another branch (TASK-105)
- `chitty --version` reports stale package metadata instead of the running code (TASK-119)
- Scope the Pi extension to one ticket and run it until finished (TASK-123)
- Add `chitty next` and `chitty run` to do the next ticket (TASK-124)
- `chitty run` prepares the worktree and claim before starting Pi (TASK-126)
- Write session usage from the Pi extension (TASK-132)
- Refresh repository setup at the start of `chitty run` (TASK-134)
- Run agents through a configured `agent_command` (TASK-136)
- Let `chitty run` read a branch that adds a `chitty.toml` key (TASK-137)
- Treat a ticket with no priority as medium when ordering (TASK-139)
- Ship role instructions and print them with `chitty guide <role>` (TASK-141)

## v0.1.19 (2026-11-03)

### Changed

- Stop sessions reviewing their own work (TASK-57)
- Record History entries for non-status edits and ticket creation (TASK-99)
- Ship the Pi `--chitty-work` and `--chitty-review` startup flags (TASK-101)
- Run Pi workers and reviewers in their own worktrees (TASK-102)
- Give each worktree its own ephemeral venv (TASK-103)
- Make workers verify criteria and reviewers report every failure at once (TASK-104)
- Allow Chitty writes from a ticket worktree (TASK-107)

## v0.1.15 (2026-11-02)

No user-facing changes recorded; see the commit log.

## v0.1.14 (2026-11-02)

### Changed

- Record the time and actor on History entries (TASK-55)
- Let a context turn off review, and turn it off for `human` (TASK-98)
- Tell agents to choose cheap defaults instead of blocking (TASK-100)

## v0.1.13 (2026-11-01)

### Changed

- Accept Xcode license to run Chitty checks (HUMAN-3)
- Name the task in commit messages with a Task: line (TASK-32)
- Recover failed inbox pulls (TASK-34)
- Make backlog imports honor repository write policies (TASK-35)
- Fix chitty init in repos with a pyproject.toml (TASK-36)
- Derive a valid default project name in chitty init (TASK-37)
- Fix AGENTS.md handling in chitty import backlog-md (TASK-38)
- Document Backlog.md migration and remove stale contexts.toml references (TASK-39)
- Backlog.md import removes imported source files tracked by Git (TASK-40)
- Keep task filenames in step with titles (TASK-41)
- Accept notes when adding a task (TASK-42)
- Write the commit-trailer guidance without assuming a prefix (TASK-43)
- Quiet expected Backlog.md statuses and remove backlog/config.yml on import (TASK-44)
- Write chitty.toml inline comments with a single space (TASK-45)
- suggest resolves registered project names before local paths (TASK-46)
- Guide tells agents to put paths, globs and code in backticks (TASK-47)
- Warn in chitty check when task text has Markdown characters a formatter will escape (TASK-49)
- Replace pull with chitty inbox and inbox --pull (TASK-51)
- Record the chitty version in chitty.toml and warn when init needs re-running (TASK-52)
- chitty check reports task filenames whose slug no longer matches the title (TASK-53)
- Remove --prefix from chitty init; prefixes name queues, not projects (TASK-56)
- Refuse `chitty import backlog-md` when the Git working tree is dirty (TASK-62)
- Escalate a task to human review after repeated review failures (TASK-64)
- Give each agent session a name it can look up after compaction (TASK-75)
- Add `chitty init --autocommit` (TASK-77)
- Show priority in `chitty list` and order by it (TASK-79)
- Upgrade repositories automatically, or block writes until they are upgraded (TASK-82)
- Read Chitty's version from the code, not package metadata (TASK-83)
- See tasks on every branch, from Git history (TASK-84)
- Guide agents to work in branches in `.worktrees/` (TASK-85)
- Guide: the reviewer who passes branch work merges it into `main` (TASK-86)
- Bring the Pi `/chitty` extension into this repo (TASK-87)
- Give Pi agents a Chitty identity on every command path (TASK-92)
- Make the shipped Pi extension the only copy of `chitty.ts` (TASK-93)
- Pi work loop skips `human` tickets (TASK-94)
- `chitty init` updates an unedited Pi extension instead of refusing (TASK-95)

## v0.1.1 (2026-10-26)

No user-facing changes recorded; see the commit log.

## v0.1.0 (2026-10-25)

No user-facing changes recorded; see the commit log.
