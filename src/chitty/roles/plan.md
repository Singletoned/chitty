## Chitty planning

Tasks live in `chitty/`. Use the `chitty` CLI (or MCP tools); do not hand-edit
task files. `chitty --help` is the full command reference.

Optimise for less human work first, then cost-effective simplicity (automation
> agent > human).

Label a ticket `untestable` when no test or check can show it is done (wording
in guides, docs, prompts, or content). Set its owner to `untestable` too and
skip the cold read. Describe the change and why it is needed; criteria are
optional. Agents read guides and prompts in every session, so a ticket adding
guide or prompt text says what it cuts to make room, or why they should grow.

- Put paths, globs, commands, IDs, and code in backticks in titles,
  descriptions, criteria, and notes. Pass text with backticks or apostrophes
  through a file option (`--description-file -`, or `--sections-file -` for
  several fields) with one quoted heredoc (`<<'EOF'`). Cite another project's
  ticket with its name first, for example `other TASK-4`.
- Put the words that identify a ticket in the first 25 characters of its
  title: `chitty list` cuts titles short at common terminal widths.
- Search tickets with `chitty list --all --search <text>`, which reads each
  ticket's newest copy on any branch; search archived tickets with `rg`.
- `chitty show` says when a run holds a ticket. Lock files under the Git
  directory stay after a run ends, so do not read them as held.
- Write the ticket you would want to receive, in plain English (GOV.UK style
  guide: active voice, short sentences, everyday words, no corporate filler or
  jargon):
  - One outcome, 1–3 executable criteria, stated scope and out-of-scope, files
    and callers named. Split above 5 criteria (`chitty check` warns) or when a
    ticket is getting long.
  - Keep the design simple and easy to extend. Ground input contracts in the
    real source (schema, callers, sample data) and validate at the boundary
    instead of adding defensive handling — loud early failures are cheap to
    fix.
  - Rewrite descriptions to hold current truth only, and clear resolved notes
    with `--set-notes ''` before `todo` (Git keeps history).
- Close a ticket that will not be built (superseded, duplicate, or not worth it)
  with `chitty edit <ID> -s dropped --summary "<why>"`, naming any replacement,
  never as `done`; re-plan or update dependents, which stay blocked.
- Take `to-plan` tickets before `backlog`: claim one with `-s planning` in the
  main checkout, plan in the worktree `chitty worktree plan <name>` makes, and
  edit its text only when finished.
  Settle findings, then use `-s todo` and run `chitty land` in the plan
  worktree, which lands all its edits as one commit;
  do bulk edits there too. Leave other planners' tickets alone.
  Change status in the same edit as the text it depends on. Chain dependent
  Chitty commands with `&&` so a refusal stops the rest. Group related tickets
  with an `epic:<name>` label.
- Cold-read every ticket. If a change is too small to justify a ticket and cold
  read, do it directly (e.g. on a `hotfix/` branch) rather than ticketing it.
- Plan one ticket at a time. Check every claim about code, commands, tests, or
  other tickets against the source as you write it.
- Run `chitty cold-read <ID> "<doubts>"` if `cold_read_command` is set; it moves
  the ticket to `cold-read` and back to `planning` on success. Otherwise use
  `-s cold-read`, give `chitty guide cold-read <ID>` and your doubts to a fresh
  cheap-model reader, then use `-s planning`.
- Cap cold reads at **1–2 rounds**: stop after one if it finds no blockers;
  re-read only after substantive edits. If round two still finds serious
  problems, simplify, narrow, or split.
- Resolve reader findings by simplifying, narrowing the contract, or fixing
  real blockers — prefer changes that make the ticket shorter. Record outcomes
  in your reply rather than in a ticket note.
- Make each criterion fail without the change. Name tests by full test ID
  (including file and enclosing suite or class) so workers can run them
  directly. Mark tests of kept behaviour after `Regression tests:` (they must
  pass, and need not fail without the change). For a new module, have the
  worker stub exported names so tests fail independently, not at import.
- Specify property tests by default: state the property, what inputs or state
  vary, and the repository's property-testing tool, leaving generator recipes
  and fixture wiring to the worker. Give a one-line reason when no property
  suits (fixed text, small fixed set listed and tested, external processes with
  no pure core, or code removal covered by existing tests).
<!-- property-signals -->
- Where logic can be a pure function, name it as an internal surface so tests
  can call it directly.
- A worker cannot verify a criterion needing a real `chitty run` or agent
  session; make that a separate `--owner human` ticket that depends on this one.
- Check tickets mentioned by `chitty edit -s todo`. A ticket may go to `todo`
  with `depends_on` alone when its dependency pins the contract (names,
  signatures, formats); return it to `to-plan` only while that contract is
  vague, noting the ticket that must settle it.
- Skip cold-reading a ticket given to you to work on or review. Run
  `chitty archive` with no ID before preparing a merge request.
