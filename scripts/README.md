# Test reports

`make test` and `make thorough` save JUnit reports under the common Git
directory's `chitty/test-runs/` as `<UTC time>-<tier>-<commit>-<tree>.xml`.
The tree is the full hash of the working tree as tested. Older reports without
a tree hash have an unknown tree, not necessarily a clean one.

# Mutation testing

Run `make mutate` to test `main` overnight in a disposable worktree and write a
survivor report under `tmp/mutate/`. The report is for a planner; mutants in
subprocesses can be false survivors. No suggestions or tickets are created.

# Planning loop

Run `.venv/bin/python scripts/plan_loop.py run` from a Chitty repository to
claim and plan one ticket in a Claude session. Records go in `var/plan-loop/`;
worktrees are retained. Set `PLAN_LOOP_AGENT_COMMAND` to override the agent.
An idle run exits 3.

# Pi token analysis

Read-only analysis of Pi's saved sessions, with no LLM involved. Pass one or
more session directories. For this project:

```sh
python3 scripts/pi_tokens.py ~/.pi/agent/sessions/*chitty*
```

- `pi_tokens.py`: spend by model, billing kind, and what was in context.
- `pi_coldstart.py`: first-call size and cost before the first edit.
- `pi_usage.py`: tools and skills used, and which files are carried longest.
- `pi_commands.py`: every command agents ran, split out of compound shell.
- `pi_reads.py`: how much of each file is read, and whether reads seemed to matter.
- `pi_calls.py`: what model calls were for, by purpose, context size and phase.
- `pi_check.py`: causes of large uncached inputs, and tool argument sizes.
- `pi_capture_prompt.py OUT_DIR [pi options...]`: capture the real system prompt
  and tool definitions against a local stub, without contacting a provider.

Billing totals are exact. Splits within a call are estimated from characters,
then scaled to that call's exact total. Model calls that Pi does not log, such
as observational memory's, are not counted.

# Retro numbers

`python3 scripts/retro.py REPO [REPO ...]` prints, per ISO week, reviews passed
and failed, first-review pass rates with and without a cold read, `chitty run`
sessions and hours, and the share of Chitty autocommits; then failure causes
and the tickets that failed review most often. It reads ticket files, `git log`
and the machine-local usage log, and changes nothing.

# Test timings

Run `python3 scripts/test_timings.py` from the repository to summarise saved
reports by tier and find tests that both passed and failed at one commit. The
script reads the shared Git report directory and changes nothing.

# Worker trials

`scripts/worker_trial/` runs one `chitty run` work session per ticket and setup
(harness, model, prompt) in throwaway clones, then compares outcome, time,
API-equivalent cost and code against the landed reference. Method, round 1
results and the round 2 plan: `docs/plan/worker-trials.md`.
