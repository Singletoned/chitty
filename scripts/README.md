New Python logic with tests belongs in `src/chitty_dev/`. Scripts that mainly run
other programs stay in `scripts/`; older scripts move over one by one.

# Test reports

`make test` and `make thorough` save JUnit reports under the common Git
directory's `chitty/test-runs/` as `<UTC time>-<tier>-<commit>-<tree>.xml`.
The tree is the full hash of the working tree as tested. Older reports without
a tree hash have an unknown tree, not necessarily a clean one.

# Coverage floor

`make test` reports coverage and fails if it falls below the newest recorded
tree in the first-parent history of the merge base of `HEAD` and `main`.
Records are local to the shared Git directory,
keyed by the `src` and `tests` trees; a missing baseline allows the run.
CI and fresh clones therefore start without a baseline.

# Mutation testing

Run `make mutate` to test `main` overnight in a disposable worktree and write a
survivor report under `tmp/mutate/`. The report is for a planner; mutants in
subprocesses can be false survivors. No suggestions or tickets are created.

# Pi token analysis

Read-only analysis of Pi's saved sessions, with no LLM involved. Pass one or
more session directories. For this project:

```sh
python3 scripts/pi/tokens.py ~/.pi/agent/sessions/*chitty*
```

- `pi/tokens.py`: spend by model, billing kind, and what was in context.
- `pi/coldstart.py`: first-call size and cost before the first edit.
- `pi/usage.py`: tools and skills used, and which files are carried longest.
- `pi/commands.py`: every command agents ran, split out of compound shell.
- `pi/reads.py`: how much of each file is read, and whether reads seemed to matter.
- `pi/calls.py`: what model calls were for, by purpose, context size and phase.
- `pi/check.py`: causes of large uncached inputs, and tool argument sizes.
- `pi/capture_prompt.py OUT_DIR [pi options...]`: capture the real system prompt
  and tool definitions against a local stub, without contacting a provider.

Billing totals are exact. Splits within a call are estimated from characters,
then scaled to that call's exact total. Model calls that Pi does not log, such
as observational memory's, are not counted.

# Retro numbers

`.venv/bin/python -m chitty_dev.retro REPO [REPO ...]` prints, per ISO week, reviews passed
and failed, first-review pass rates with and without a cold read, `chitty run`
sessions and hours, and the share of Chitty autocommits; then failure causes
and the tickets that failed review most often. It reads ticket files, `git log`
and the machine-local usage log, and changes nothing.

# Test utility

Run `make thorough`, then `.venv/bin/python -m chitty_dev.test_utility` from the
repository root. Open `tmp/test-utility.html` to compare each check-tier test's
median time with caught failures and unique covered lines. The script reads saved
reports and the current `.coverage` file.

# Test timings

Run `.venv/bin/python -m chitty_dev.test_timings` from the repository to summarise saved
reports by tier and find tests that both passed and failed at one commit. The
script reads the shared Git report directory and changes nothing.
