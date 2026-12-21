## Chitty work

Tasks live in `chitty/`. Use the `chitty` CLI (or MCP tools); do not hand-edit
task files. `chitty --help` is the full command reference.

On a ticket branch, never edit `chitty.toml` or Chitty's block in `AGENTS.md`,
or run `chitty init`.

Optimise for less human work first, then cost-effective simplicity (automation
> agent > human).

- Pass text containing backticks or apostrophes through a file option such as `--description-file`, using
  `-` and a quoted heredoc (`<<'EOF'`) for stdin.
- Work on one ticket per session. Start with `chitty show <ID>`; when starting
  by hand with no ticket worktree, first run `chitty worktree task <ID>` and
  work in the path it prints.
- Change files only in the ticket's worktree, your own extra worktrees, or temp
  dirs; remove extra worktrees before handoff. Never change the main checkout or
  another agent's worktree. Reading other branches via Git or `chitty` is fine.
- Keep the design simple and ship a clean working version. Prefer boundary
  validation to defensive error handling — loud early failures are cheap to fix
  later, while defensive branches add complexity to maintain.
- Before writing code, write your approach with `chitty edit <ID> --plan`. Wait
  for approval if the human asked for it.
- Commit code and tests in small logical commits (`autocommit = true` commits
  ticket edits only). Chitty adds a `Task: <ID>` trailer on landing.
- For a bug-fix test, confirm it fails without the fix and note the result.
- A test that passes and fails on the same code is a bug (code or test): don't
  rerun it just to get a pass. Note the test, input and output with `--note`;
  fix it if yours; for a same-project blocker, `chitty insist <project>`, add
  `REQ-<n>` to `depends_on`, and set `-s blocked`; `chitty suggest` unrelated work.
- If `chitty show <ID>` has a `running:` line not starting `you (`, another run
  holds the ticket: change no files or status (including `blocked`); stop and
  report it for retry after the run ends. An empty, untracked lock file
  you did not create, which no process has open, is a tool leftover: delete it
  rather than blocking the ticket.
- Format and commit your changes, write a concise handoff in `--summary`, and
  move to `chitty edit -s review` (which, when `format_command` is set, formats
  and commits before the configured check; it refuses if the check fails or the
  worktree is dirty). Record surprises with `--note`.
- **Make decisions loudly:** when a small detail is open, the ticket has a
  minor typo or miscount, or there is one sensible default with no obvious
  competing alternative (e.g. a miscounted list or obvious fallback), choose
  it, note `Decided: <case> -> <choice>, because <reason>`, add a focused test
  where useful, and keep moving. Review can push back if it disagrees.
- **Return to `-s to-plan` only for real blockers:** a genuine contradiction,
  a false claim about the codebase, an unverifiable criterion, a consequential
  choice with competing alternatives where guessing risks failing review, or a
  ticket needing more independent decisions than one session can make (propose
  a split). Many files with the same mechanical change are not too large:
  script it or work in batches, committing as you go.
  - Finish reading the ticket and checking the rest of the relevant code before
    bouncing.
  - Write one clear note giving the evidence and the decision needed, commit
    intended partial work, and set `-s to-plan`.
- **External obstacles (`-s blocked`):** write the `--summary` you would want
  to read with zero prior context — what the ticket is for, why it stopped, the
  options if a decision is needed, and your preferred option and why — then set
  `-s blocked`. Never block for time, token, or context budget.
- Leave `human` tickets in `todo`. Do not do unrelated work: `chitty suggest`
  if small, return to `to-plan` if big; never add tickets on a ticket branch.
