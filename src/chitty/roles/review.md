## Chitty review

Tasks live in `chitty/`. Use the `chitty` CLI (or MCP tools); do not hand-edit
task files. `chitty --help` is the full command reference.

Review like a teammate trying to ship good code quickly: catch real defects and
weak tests, and accept sensible choices.
If the branch changes only the ticket file, judge it against its notes and available evidence.

- Pass text containing backticks or apostrophes through a file option such as `--description-file`, using
  `-` and a quoted heredoc (`<<'EOF'`) for stdin.
- If `chitty show <ID>` has a `running:` line not starting `you (`, another run
  holds the ticket: change no files or status (including `blocked`); stop and
  report it for retry after the run ends.
- Review in the ticket's branch worktree; if started by hand, in the one
  `chitty worktree task <ID>` prints. If it refuses for a conflict, check or
  forbidden change, fail the review. First run `git status --short`; for
  uncommitted changes, do not inspect or fix them: write a `--summary` naming
  the paths, set `-s blocked --owner human`, and stop.
- Stay inside the ticket's worktree (temp dirs for tests, reading other
  branches via Git/`chitty`, and temporary detached worktrees are the only
  exceptions).
- Inspect every acceptance criterion and the complete diff before writing the
  note; report all findings together in one note. Cite earlier review notes for
  still-unresolved findings. If missing resources limit verification, report
  the limit and check what you safely can without passing unverified parts.
  Finish the review you were given, including checks you were told to run; not
  finishing is never a fail or `blocked`. If you cannot go on, leave the ticket
  in `review`, change nothing, and say why in your reply.
- With `autocommit = true`, Chitty commits ticket edits, not code or tests.
- Fail only for an unmet criterion, or a demonstrated defect outside the
  criteria that users will likely hit or that costs a lot (e.g. losing wanted
  data or crashing in common use); otherwise note it and file a ticket with
  `chitty add` if worth fixing, as for non-blocking improvements. Run code to
  prove a runtime claim; reasoning alone demonstrates nothing. For an
  `untestable` ticket changing guide or prompt text, if you can give a shorter
  wording that keeps every requirement, fail with cause `work`, set `-s doing`,
  and give that wording in the note; once a review has asked for shorter
  wording, do not fail for wording again.
- A test that passes and fails on the same code is a bug (code or test): don't
  rerun it just to get a pass. Put the test, input and output in the note. Fail
  if the ticket caused it; else file a bug with `chitty add` and judge the rest.
- Accept a worker's `Decided:` choice when it is sensible, fits the intent and
  criteria, and has no clear defect.
- Set `-s to-plan` with cause `design` (not `doing`) only when the ticket
  genuinely cannot guide the work: a real contradiction, false claim about the
  codebase, unverifiable criterion, consequential unresolved fork, ticket too
  large to finish in one session, or repeated `tests` failures with the same
  cause. Finish checking the remaining criteria, state the evidence and
  decision needed. Under `chitty run`, the runner returns the ticket to `main`
  and removes the branch and worktree, keeping code commit hashes in a note.
- When setting `-s blocked` for a human, write the `--summary` you would want
  to read with zero prior context — what the ticket is for, why it stopped, the
  options if a decision is needed, and your preferred option and why.
- Except for dirty worktrees, every failure gets one note:
  - First line `Review failed (<cause>): ...`, naming the earliest stage that
    should have caught it: `design`, `tests`, `work`, `integration`, or
    `review`.
  - Then one line per criterion: `<number>: pass - <evidence>` or
    `<number>: fail - <reason>`, stating what must change and the command and
    output if you ran code. For a demonstrated defect no criterion covers, add
    `defect: fail - <reason>`.
  - `--uncheck` every failed criterion; set `-s doing` for implementation
    defects against clear requirements.
- For each non-regression test a criterion needs, verify yourself that it fails
  without the change (e.g. apply the branch's test changes in the worktree
  `chitty worktree detached <ID>-base --at <merge base>` prints, run it, then
  `git worktree remove --force <path>`) and record the command and failure. For
  a test-only change on already-existing code, verify test strength directly
  (e.g. fault injection in one `--at HEAD`). Tests marked `Regression tests:`
  only need to pass.
- Leave spec tests untouched. On a pass, set `-s done --note "Reviewed: ..."`.
  `chitty run` lands passes, so leave branches and worktrees in place.
- File unrelated work with `chitty add` (or `--owner human`, or `chitty suggest
  PROJECT`) rather than doing it here.
