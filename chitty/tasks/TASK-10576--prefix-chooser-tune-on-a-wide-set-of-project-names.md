---
title: 'Prefix chooser: tune on a wide set of project names'
status: planning
labels:
  - epic:cross-project
depends_on:
  - TASK-10468
created: 2026-12-21
moved_from: TASK-Z6SS5Z
---

## Description

The prefix chooser's weights (`suggest_prefix` in `src/chitty/ids.py`, `TASK-10468`) were tuned on about 50 project names from the person's own folders and nine prefixes they judged. Test it on a much wider set of real project names, such as repository names harvested from GitHub or package names from PyPI and npm, and retune.

Evidence so far (2026-12-21): the cheap model Jev (`jev-latest` through `typesafe_sdk`, as echonomicon's `tests/data/podcast-key-corpus/review.py` calls it) was shown each name, the candidate prefixes and the other projects' prefixes. It chose one of the person's prefixes for 9 of 10 names (it preferred `TADY` to `TDY` for `taidy`), and preferred `CDTF` for `cde-apps-tofu` beside `cde-apps`. For the 41 names the person did not judge, it disagreed with the chooser on 21. Most of those disagreements lean the same way: Jev takes letters from every word (`ci-templates` `CTLS` over `CMPL`, `repository-template` `RPRT` over `RMPL`, `lambda-test` `LTST` over `LMBD`, `nhs-price-branding` `NHPB` over `NHSP`). The person asked for the front of the name to carry more weight, so check which reading people share before changing weights. It also judged no candidate good for `x2`, `Circuitry.lol` and `margay-eye-south`. The script and results were in `tmp/prefix-jev/` in the main checkout, which Git ignores; if they have gone, rerun the script.

Questions to settle with the person:

- Where the names come from, and how many.
- Who judges: Jev, the person on a sample, or both. Jev was given the answer by mistake on the first run (the state showed every project's chosen prefix), so do not show the chosen prefix to the judge.
- Whether 2-letter prefixes should be allowed. The person on 2026-12-21: "2 is probably fine in smaller contexts, particularly if most have 3 or 4." The chooser makes only 3 letters or more.
- Whether the result is a fixed test set (names with accepted prefixes, like the current `ACCEPTED` table in `tests/test_suggest_prefix.py`) checked by `make test`.

## History

- 2026-12-21T20:01:58Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T20:09:14Z friendly-violet-yellowhammer: renumbered from TASK-Z6SS5Z
- 2026-12-21T22:58:17Z plan-loop to-plan → planning
