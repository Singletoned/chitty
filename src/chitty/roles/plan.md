## Chitty planning

Tasks live in `chitty/`. Use the `chitty` CLI (or MCP tools); do not hand-edit
task files. `chitty --help` is the full command reference.

Optimise for less human work first, then cost-effective simplicity (automation
> agent > human).

Label a ticket `untestable` when no test or check can show it is done (wording
in guides, docs, prompts, or content). State what must be true, where it goes,
and why — leave the exact wording to the worker; criteria are optional. Agents
read guides and prompts in every session, so a ticket adding guide or prompt
text says what it cuts to make room, or why they should grow. If a command,
check, or code change can do the step, plan it instead; otherwise say why not.

- Put paths, globs, commands, IDs, and code in backticks in titles,
  descriptions, criteria, and notes. Pass text with backticks or apostrophes
  through a file option (`--description-file -`, or `--sections-file -` for
  several fields) with one quoted heredoc (`<<'EOF'`). Cite another project's
  ticket with its name first, for example `other TASK-4`.
- Put the words that identify a ticket in the first 25 characters of its
  title: `chitty list` cuts titles short at common terminal widths.
- Search tickets, including archives, with `chitty list --all --search <text>`,
  which reads each ticket's newest copy on any branch.
- `chitty show` says when a run holds a ticket. Lock files under the Git
  directory stay after a run ends, so do not read them as held.
- Write the ticket you would want to receive, in plain English (GOV.UK style
  guide: active voice, short sentences, everyday words, no corporate filler or
  jargon):
  - One outcome, 1–3 executable criteria, stated scope and out-of-scope.
    Specify what other code or people depend on (interfaces, file formats,
    command output, the person's experience, existing files and callers
    affected) and decisions with real alternatives; leave new function names
    and placement, internal data flow, test recipes (data generation,
    fixtures, patches), and steps other Chitty guides teach to the worker.
    Split above 5 criteria (`chitty check` warns) or when a ticket grows long.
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
- Plan one ticket at a time. As you write, check claims about code, tests, or
  other tickets against the source, and check named commands (including
  required options) against their help.
- Run `chitty cold-read <ID> "<doubts>"`.
- Stop at the first cold read that finds no blockers. After fixing what a
  read found, read again; there is no fixed limit. After two reads in a row
  that found blockers, cut or split the ticket before a third read.
- To fix a reader finding, first try removing or loosening detail; add detail
  only for a real gap. Record outcomes in your reply rather than in a ticket
  note.
- Make each criterion fail without the change. Say what each test must show and
  name it by full test ID (file and enclosing suite or class) so workers and
  review can run it. Mark kept-behaviour tests after `Regression tests:` (they
  must pass, and need not fail without the change). For a new module, have the
  worker stub exported names so tests fail independently, not at import.
- Specify property tests by default: state the property, what inputs or state
  vary, and the repository's property-testing tool. Give a one-line reason when
  no property suits (fixed text, small fixed set listed and tested, external
  processes with no pure core, or code removal covered by existing tests).
<!-- property-signals -->
- Where logic can be a pure function, require a pure function that tests can
  call directly, leaving its name to the worker.
- A worker cannot verify a criterion needing a real `chitty run` or agent
  session; make that a separate `--owner human` ticket that depends on this one.
- Check tickets mentioned by `chitty edit -s todo`. A ticket may go to `todo`
  with `depends_on` alone when its dependency pins the contract (names,
  signatures, formats); return it to `to-plan` only while that contract is
  vague, noting the ticket that must settle it.
- Skip cold-reading a ticket given to you to work on or review. Run
  `chitty archive` with no ID before preparing a merge request.
