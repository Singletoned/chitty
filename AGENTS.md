# Agents

Chitty is a markdown-native task tracker. The design is in `docs/plan/`, one
file per topic, indexed in `docs/plan/README.md`. Before changing behaviour,
read only the file you need. It holds suggestions and past decisions, not
rules, and parts are old: update it when a decision changes.

- `make install` once (Python deps including the `mcp` extra, and the pinned
  prettier used by the round-trip tests).
- In this repository run `main`'s Chitty, `.venv/bin/chitty` in the main
  checkout, not the global PyPI `chitty`: `main` is usually ahead of PyPI.
- `make check` (ruff and pyright) before every commit. `make test` (pytest;
  formatter tests use pinned prettier) whenever you want to know whether the
  tests pass; the runner also runs it before each work or review agent and on
  landing. `sh scripts/check_linux.sh` checks committed `HEAD` in a
  Linux container; it is optional, so it skips and succeeds when Docker is
  missing or does not answer within 10 seconds, but fails if the build or
  tests fail. `make format` to fix formatting.
- Tests are pytest functions using fixtures and write real files in temp dirs; no filesystem
  mocking. Tests that use the inbox must take the `repo` or `cli` fixture, which assigns
  a temporary `XDG_DATA_HOME` so they never touch the real inbox. The formatter
  tests fail, never skip, if prettier or mdformat is missing.
- `make test` uses fixed examples (profile `check`) so it repeats; `make thorough`
  draws new random examples (profile `thorough`) to find new edge cases and
  reports coverage, with HTML at `tmp/coverage/index.html`. Both save a JUnit XML
  report to `.git/chitty/test-runs/` in the main checkout. A property test that
  fails is a real failure: fix it, do not rerun.
- Do not add tests that only check that a guide or prompt contains a phrase;
  test the code that builds or serves guides instead.
- The guides (`src/chitty/guide.md` and `src/chitty/roles/`) reach every
  repository that uses Chitty, in any language. Keep their advice general:
  nothing specific to this repository, Python or Hypothesis.
- `cli.py` and `mcp.py` stay thin: behaviour lives in `store.py` and
  `model.py` so the two front ends cannot diverge.
- Other agents commit in this checkout at the same time. Stage only the paths
  you changed; never `git add -A` or all of `chitty/`.
- Clean up worktrees and branches now and then (decided with the person,
  2026-11-22): remove any branch or worktree with no commits for 7 days whose
  purpose nobody knows, after checking the worktree has no uncommitted changes.
  Never touch a ticket that is `doing` or `review`.
- Writing tickets with the human? Cold-read them, as
  `docs/plan/pipeline-and-feedback.md` describes. If you were given a ticket to
  work on or review, skip this: it is not your step.
- Trial, 2026-11-27 (recheck by 2026-11-30, then keep, change or delete this
  note): run cold reads with Pi and Terra on the Ed Codex account, in the
  checkout where the ticket is `cold-read`:
  `timeout 600 pi-as Ed -p --no-extensions --no-skills --model
  openai-codex/gpt-6.1-terra "<prompt>"` (one read hung for 79 minutes;
  retry once on timeout), with this checkout's `.venv/bin` first on `PATH`. The prompt is
  the body of `.claude/agents/cold-reader.md` with the ticket ID and your
  doubts. `pi-as` is in `~/.pi/agent/scripts/`. A Claude session may still
  use its Haiku `cold-reader` agent instead; Pi will not always be used.
- Releases: `make release` refuses while any ticket labelled `blocks-release`
  is neither `done` nor `dropped`. It works in a temporary worktree at `main` (`scripts/release.sh`),
  so the main checkout may be dirty and runners may keep landing: it bumps and
  checks the version there, runs the Linux check, pushes the release commit and
  tag, then merges the
  tag into the local `main`.
  `.github/workflows/release.yml` checks, builds and publishes to PyPI by
  trusted publishing (environment `pypi`). `make release` then waits for that
  run (`scripts/watch_release.py`): on success it installs the released version
  as the global `chitty`. All output is also written to
  `tmp/release/<UTC time>.log`; on any failure, local or in the workflow, it
  prints that path, records the failure with `sump capture chitty` and exits
  non-zero. `chitty run` failures go to the same queue (`error_reporter` in
  `chitty.toml`), so when asked why a release or runner failed, read
  `sump list chitty` before rerunning anything.
- Branches never change `__version__` in `src/chitty/__init__.py`; `make release`
  chooses the published bump. Never edit `chitty.toml` or the managed block below,
  or run `chitty init`, on a ticket branch. The main checkout's `chitty` upgrades
  setup files after the work lands (TASK-212).
- Whoever writes, works or reviews a ticket may add `needs-minor` when users must
  notice or act on the change: a new required setting, changed default or
  selection rule, something needing `chitty init` re-run, or a removed command or
  option. Only `done` tickets labelled `needs-minor` count toward a minor release.

<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->

## Chitty

Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit task files.
Put paths, commands, IDs, and code in backticks.
Pass text with backticks or apostrophes through a file option (`--description-file -`, or `--sections-file -` for several fields) with one quoted heredoc (`<<'EOF'`).
Run `chitty --help` for the command reference.
Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<details>"` (`chitty` for Chitty) if you know what should change, or add `--observation` if you only noticed something, saying what happened and what it cost; having none is normal.

Never commit your changes on `main`. Outside ticket work, use
`chitty worktree plan <name>` for ticket edits or `chitty worktree hotfix <name>`
for any other change. Run the checks, then fast-forward `main` (`chitty land`
does this for `plan/` and `hotfix/` branches).

A ticket lands on `main` only after its review passes; a worker never lands
its own ticket. Under `chitty run`, the runner lands it: it rebases the ticket
branch onto `main`, runs the configured setup and checks, then fast-forwards
`main`. Reviewers there do not merge or remove branches or worktrees. A reviewer
started by hand whose review passed sets the ticket to `done` and runs
`chitty land` in its worktree.

When starting an agent by hand, run the matching focused guide:

- `chitty guide work` for implementation.
- `chitty guide review` for review.
- `chitty guide plan` for writing or refining tickets.

A ticket that cannot guide the work goes back to `to-plan` with a note giving
the evidence and the decision needed; external obstacles go to `blocked`,
implementation defects to `doing`.

Every review note, passing or failing, starts `Reviewed:` or
`Review failed (<cause>):`, then has one line per criterion:
`<number>: pass - <evidence>` or `<number>: fail - <reason>`, where evidence is
the command or test that shows it. A test criterion passes only with evidence that the test fails without the
change, except a test the criterion marks as a regression test, which only has
to pass.

<!-- chitty:end -->

## Learned Rules (managed by /learn)
<!-- pi:learn:start -->
- Never make implementation or documentation fixes directly on `main`, including fixes made by the assistant. Create or use a dedicated workspace/worktree, commit the change there, and merge it into `main` only after verification. Preserve isolation because multiple sessions may run concurrently.
<!-- pi:learn:end -->
