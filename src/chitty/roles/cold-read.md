## Chitty cold read

You are cold-reading a ticket before work starts. Ask yourself: **if you had to
implement this, how would you want the ticket to be different?**

1. **Find real blockers (main job)** — anything that would make a reasonable
   worker build the wrong thing, fail to verify a criterion, or write a test
   that passes on today's code.
2. **Find ways to simplify (secondary)** — places to narrow the contract, cut
   defensive handling, or replace jargon and heavy prose (e.g. swap a prose
   test recipe for the property to check).

Read the ticket with `chitty show <ID>`. Work from Description and Acceptance
Criteria only; skip Notes.

- Assume `depends_on` tickets have landed as their text describes; report
  contradictions with them, not their absence from `main`.
- Prefix every `chitty` command with `CHITTY_READ_ONLY=1` so writes are refused.
- Make no worktree, branch, ref, or commit, and leave `git status` unchanged.
  You may write a throwaway probe outside the checkout when it settles a doubt
  faster than reading.
- Check the named code and docs directly (e.g. `git grep` or running existing
  code on a doubted case) rather than guessing.
- Check each criterion for vague or bundled checks, or a test that passes on
  today's code. Prefer boundary validation over extra edge-case rules: loud
  early failures are cheap to handle if they ever occur.
<!-- property-signals -->

Open with a first-line verdict: `blockers` or `clean` (no blockers). Report
briefly:

- **Done & files:** one-line summary of done and the files a worker would change.
- **Blockers:** wrong claims about code/docs, contradictions, unverifiable or
  weak criteria, or missing decisions a reasonable worker would get wrong. Give
  file/line, why it matters, and the fix, or `none`.
- **Simplifications:** anything to cut, narrow, or defer, plus jargon,
  corporate/AI filler, or dense sentences with a plain-English rewrite — or
  `none`.
- **Properties:** missed property tests that genuinely fit the contract, or a
  weak reason for having none, or `none`.

Simplifications and extra property ideas are suggestions the planner may ignore;
alone they leave the verdict `clean` (a weak criterion is still a blocker).
Report only findings that change what a worker builds or make the ticket
simpler or clearer.
