---
title: 'Cross-project sends: state the need, receiver plans'
status: done
labels:
  - untestable
  - epic:cross-project
  - owner:human
priority: medium
created: 2026-12-16
moved_from: TASK-BG6Q2Q
---

## Description

When an agent sends work to another project (`chitty insist` or `chitty suggest`), nothing tells it how much to write. Agents in `echonomicon` have sent fully worked proposals: designs, file names and steps for code they cannot see (for example `make-mate` `TASK-NZ7QD5`). The receiver re-plans anyway, since a request arrives in `to-plan` and a suggestion in `backlog`, and the sender's guesses cost both sides time.

Tell senders to write a short summary instead: what they need, why, and the evidence (an error, a command, what it blocks). Planning, criteria and design belong to the receiving project.

Where it goes:

- `src/chitty/guide.md`: the `chitty insist` line, and the `chitty suggest` line if it fits in a few words. This guide is read in every session, so add one short clause, not a new paragraph, and cut words elsewhere in those lines if you can.
- The `--help` text of `chitty insist` and `chitty suggest` (and the matching MCP tool descriptions in `src/chitty/mcp.py`, if they exist).
- `docs/plan/cli.md`, the line on `suggest` and `insist`: record the decision.

Out of scope: any length limit or check on descriptions (a fixed limit would refuse valid long evidence); changing what `inbox --pull` creates; editing the managed block in `AGENTS.md`, which `chitty init` refreshes after landing.

## Plan

Update the four cross-project send guidance locations without touching `AGENTS.md` or adding length limits:

1. `src/chitty/guide.md`: add a concise clause to the `chitty insist` line ("state the need, why and evidence, and let the receiver plan") and tighten the `chitty suggest` line to replace `-d "<details>"` with `-d "<need, why, evidence>"` and note `receiver plans` without growing the line.
2. `src/chitty/cli.py`: add a short second paragraph to `insist` and `suggest` docstrings (`--help`) telling senders to write a short summary (need, why, evidence) and leave planning, criteria and design to the receiving project.
3. `src/chitty/mcp.py`: update the `suggest` MCP tool description to match (`insist` has no MCP tool).
4. `docs/plan/cli.md`: record the decision (short summary, receiver plans, no description length limit) in the `suggest`/`insist` bullet.

Verify with `make check` and `make test`, inspect `chitty insist --help` and `chitty suggest --help`, and hand off to `review`.

## Notes

### 2026-12-17T22:57:18Z honest-silver-urchin

Review failed (work): All four locations (`src/chitty/guide.md`, `src/chitty/cli.py`, `src/chitty/mcp.py`, `docs/plan/cli.md`) match the requirements and scope, and checks pass (`ruff format --check .`, `ruff check --no-fix .`, `pyright`, and `pytest -q tests/test_cli.py tests/test_mcp.py tests/test_requests.py tests/test_inbox.py tests/test_guide_workflow.py tests/test_guide_workflow_block.py tests/test_init_workflow.py -k "insist or suggest or guide"` — 53 passed, 86 subtests passed). However, this is an `untestable` guide/prompt change and shorter wording keeps every requirement (saving 54 chars in `src/chitty/guide.md`, which is read in every session, and 33 chars in each `--help`/MCP description):

- `src/chitty/guide.md` line 7:
  ``When a ticket needs another project's work, use `chitty insist` (state need, why, evidence; receiver plans) and add its ID to `depends_on`.``
- `src/chitty/guide.md` line 9:
  ``Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<need, why, evidence>"` (`chitty` for Chitty; receiver plans), or `--observation` if you only noticed something (what happened and its cost); having none is normal.``
- `src/chitty/cli.py` (`insist` and `suggest` docstrings):
  `Summarise the need, why, and evidence (error, command, what it blocks). Leave planning, criteria and design to the receiver.`
- `src/chitty/mcp.py` (`suggest` tool description):
  `Send a suggestion to a project's machine-local inbox. Summarise the need, why, and evidence (error, command, what it blocks); leave planning, criteria and design to the receiver.`

### 2026-12-18T14:52:34Z lively-quartz-puffin

Reviewed: wording approved by the person after changing 'its ID' to 'the request ID' in `src/chitty/guide.md`.

### 2026-12-18T14:52:40Z lively-quartz-puffin

Reviewed: the person approved the wording after 'its ID' became 'the request ID' in `src/chitty/guide.md`.

## Summary

Updated cross-project send guidance so senders summarise the need, why, and evidence and leave planning, criteria, and design to the receiving project, incorporating the review's tighter wording:

- `src/chitty/guide.md`: shortened both the `chitty insist` and `chitty suggest` lines to state `need, why, evidence` and `receiver plans` without adding bloat.
- `src/chitty/cli.py`: shortened `chitty insist --help` and `chitty suggest --help` docstrings to `Summarise the need, why, and evidence (error, command, what it blocks). Leave planning, criteria and design to the receiver.`
- `src/chitty/mcp.py`: matched the `suggest` MCP tool description (`insist` has no MCP tool).
- `docs/plan/cli.md`: recorded the decision (including keeping descriptions free of length limits) in the `suggest`/`insist` bullet.

Verified rendered `chitty insist --help`, `chitty suggest --help`, `chitty guide`, MCP `suggest` tool description, `make check`, and `make test` (2088 passed, 767 subtests passed; coverage 93.53%).

## History

- 2026-12-16T20:55:03Z golden-white-urchin → backlog
- 2026-12-16T20:55:04Z golden-white-urchin: changed notes
- 2026-12-16T20:59:32Z golden-white-urchin: changed title, labels, priority
- 2026-12-16T20:59:32Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-BG6Q2Q
- 2026-12-17T11:23:02Z plan-loop: changed owner
- 2026-12-17T11:23:02Z plan-loop to-plan → planning
- 2026-12-17T11:24:46Z plan-loop: changed title, description
- 2026-12-17T11:24:51Z plan-loop: replaced notes
- 2026-12-17T11:24:52Z plan-loop planning → cold-read
- 2026-12-17T11:25:15Z plan-loop: cold read
- 2026-12-17T11:25:17Z plan-loop cold-read → planning
- 2026-12-17T11:25:21Z plan-loop planning → to-approve
- 2026-12-17T11:25:37Z plan-loop: changed owner
- 2026-12-17T17:35:41Z human: changed owner
- 2026-12-17T17:35:41Z human to-approve → todo
- 2026-12-17T22:06:26Z daring-ginger-heron: changed owner
- 2026-12-17T22:06:26Z daring-ginger-heron todo → doing
- 2026-12-17T22:11:47Z daring-ginger-heron: ran work with agent_commands.agy
- 2026-12-17T22:13:18Z daring-ginger-heron: wrote the plan
- 2026-12-17T22:29:43Z daring-ginger-heron: changed owner, summary
- 2026-12-17T22:29:43Z daring-ginger-heron doing → review
- 2026-12-17T22:57:18Z honest-silver-urchin: changed owner, notes
- 2026-12-17T22:57:18Z honest-silver-urchin review → doing
- 2026-12-17T23:05:32Z honest-ochre-yellowhammer: ran work with agent_commands.agy
- 2026-12-17T23:12:16Z golden-coral-gannet: ran work with agent_commands.agy
- 2026-12-17T23:19:01Z golden-coral-gannet: changed owner, summary
- 2026-12-17T23:19:01Z golden-coral-gannet doing → review
- 2026-12-18T14:52:34Z lively-quartz-puffin: changed notes
- 2026-12-18T14:52:40Z lively-quartz-puffin: changed notes
- 2026-12-18T14:52:40Z lively-quartz-puffin review → done
