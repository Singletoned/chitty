---
title: "Coverage floor: compare with the branch's base"
status: dropped
created: 2026-12-21
provisional: true
---

## Description

On 2026-12-17, `make test` on `hotfix/public-face` failed with `Coverage fell: 93.45425867507886 < 93.45660431448434`, although the branch did not touch `src/chitty` (the only coverage source). `src/chitty_dev/coverage_floor.py` takes its baseline from the newest recorded tree on `main`'s first-parent history, and `main` had gained a runner-landed ticket since the branch was made. The coverage was identical after adding tests; only rebasing onto `main` made it pass. Cost: one wasted full test run (3 minutes) and some investigation. Suggest: take the baseline from the newest recorded tree at or before `git merge-base HEAD main`, or say in the failure message that `main` has moved and the branch should be rebased.

## Notes

### 2026-12-21T20:41:46Z quick-zinc-ibis

Suggestion origin: chitty

## Summary

Already fixed: `src/chitty_dev/coverage_floor.py` takes its baseline from `git merge-base HEAD main` (commit 541fc4da7).

## History

- 2026-12-21T20:41:46Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:46Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:49Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:49Z quick-zinc-ibis backlog → dropped
