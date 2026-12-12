---
title: 'Plan guide: specify outcomes, not implementation'
status: planning
labels:
  - untestable
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-B6GTAJ
---

## Description

### Problem

Planners over-specify tickets. Every extra implementation detail is one more thing that can be wrong, and one more thing each cold read checks. Fixing reader findings by adding still more detail creates new findings, so cold reads do not converge.

### Evidence: circuitry CIRCUIT-158, 2026-12-11

Ticket "Venue tickets: list expected gigs and other sites". Its outcome is small: venue scraper tickets should carry the evidence a worker needs (candidate site and its source, other sites found, up to 10 expected gigs with links) and offer a route to hand a doubtful site to the human.

It took 8 cold reads (haiku readers via `chitty guide cold-read`):

1. Data-loading code left private; candidate list format unclear; blocking command not named. Real gaps.
2. The new helper needed a towns path; dates would sort as text. Real gaps.
3. What the helper returns; whether the caller or the renderer sorts. Real gaps.
4. The ticket's blocking command lacked the `--note` that `chitty edit -s blocked` requires. Planner error: checked that the option existed, not what it requires.
5. Hypothesis strategy missing new fields; generated dates unparseable. Test details.
6. One-letter performer names match ordinary words in a substring check. Introduced by the planner's fix to read 5.
7. `/gig/1` is a substring of `/gig/10`; no review rule for the blocked route. Introduced by the planner's fix to read 6.
8. Reader misread which criteria the ticket meant. Nothing real.

About half the ticket text was detail a worker would settle from the code in minutes, and it caused reads 2, 3, 5, 6 and 7:

- names and placement of new functions (`upcoming_venue_gigs`, `load_listings_and_matches`) and how data loading is shared between a CLI and a script;
- who sorts, which record fields to read, how dates are displayed;
- test recipes: test class names, how to generate data, what to patch;
- the exact `chitty edit -s blocked` command, which `chitty guide work` already teaches.

What the ticket needed: the outcome; the rule for judging a candidate site; the three outcomes for the generated ticket (build, skip, hand to the human with lettered linked options), because they shape the human's experience; out of scope; and criteria stating what tests must show (rendered ticket contains the evidence in order, capped at 10; offers the hand-to-human route; `mate check`).

### Suggested changes to `chitty guide plan`

1. Add a rule: specify what other code or people depend on (interfaces, file formats, the human's experience) and decisions with real alternatives. Leave function names, placement, internal data flow, test recipes, and anything another Chitty guide covers to the worker.
2. Criteria state the property a test must show, not how to write the test. Name the test (so review can run it), not its data generation, fixtures or patches.
3. When fixing a reader finding, prefer removing or loosening detail over adding it. The guide already says "prefer changes that make the ticket shorter"; make this the first option, with this case as the reason.
4. Before naming any command in a ticket, check it with `--help`, including options it requires.
5. After two reads that both found blockers, require a split or a cut before a third read (today the guide only says the ticket is "likely too big").

### Suggested changes to `chitty guide cold-read`

6. Ask readers to flag over-specification as a finding in its own right ("this detail belongs to the worker"), so cutting becomes a normal outcome of a read, not only adding.
7. Start the report with a verdict, `blockers` or `clean`, and make simplifications clearly optional, so planners know when to stop. (The earlier suggestion eb5be9a7 covers the verdict and the `cold-read <ID>` refusal.)

## Notes

### 2026-12-12T11:17:59Z plucky-zinc-wren

Suggestion origin: circuitry

### 2026-12-12T11:20:19Z plucky-zinc-wren

Triage: points 6-7 (cold-read guide) belong with TASK-10480; keep this one to the planning guide.

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:59Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:19Z plucky-zinc-wren: changed title, labels, priority, notes
- 2026-12-12T11:20:19Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-B6GTAJ
- 2026-12-12T11:41:15Z plan-loop: changed owner
- 2026-12-12T11:41:15Z plan-loop to-plan → planning
