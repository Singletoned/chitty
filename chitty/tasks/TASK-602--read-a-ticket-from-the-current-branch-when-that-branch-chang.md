---
title: Read a ticket from the current branch when that branch changed it
status: planning
priority: high
created: 2026-11-22
---

## Description

Decided with the person, 2026-11-22 and 2026-11-23: Chitty, and cold readers, read tickets from the branch they are on. A command on one ticket that would read a copy that is out of date on this branch refuses and says to rebase. Listing never refuses. This is needed for planning on a branch (`TASK-340`): a planner in a worktree on a planning branch must see, and be able to edit, the tickets as that branch has them.

Today `ticket_source` (`src/chitty/ticket_source.py`) looks only at `main` and the ticket's own `task-<n>` branch (and its remote-tracking refs). On any other branch, with no ticket branch ahead of `main`, it returns `main`: a planner on a branch reads `main`'s copy of a ticket, not the branch's, even after editing it there.

Scope: a checkout on a branch `B` that is neither the configured main branch nor the ticket's own branch (`str(task_id).lower()`), a ticket that is not provisional, and `main` has a tip. Everywhere else (on `main`, on the ticket's branch, on a detached `HEAD`, with no `main` tip), nothing changes. The checks compare commits only: Chitty commits every write it makes, so an uncommitted hand edit on `B` is not seen, as today.

Decisions:

- `ticket_source` itself is unchanged. `Repo._choose_source` calls it first, as today, so its errors (`has diverged refs`, and `changed on both` between a ticket branch and `main`) are raised first, in listing too, exactly as now. Call its result `today`.
- Paths: the ticket's files in `B`'s working tree (`Repo._working_ticket_files`) together with its files on `main` (`Repo._ref_ticket_files(main_ref, task_id)`), so a ticket `B` added or renamed is included. `current_changed = git.changed_since_split(root, "HEAD", main_ref, paths)`; `main_changed = git.changed_since_split(root, main_ref, "HEAD", paths)`. Compute them only in the scope above.
- A new pure function in `ticket_source.py`, `branch_choice(task_id: TaskId, branch: str, main_branch: str, today: str, current_changed: bool, main_changed: bool) -> BranchChoice`, where `BranchChoice` is a frozen dataclass with `ref: str` (a short name, or `WORKING_TREE`) and `conflict: str | None`. `ahead` means `today` is neither `main_branch` nor `WORKING_TREE` (a ticket branch is ahead of `main`):

  | `current_changed` | `main_changed` | `ahead` | `ref` | `conflict` |
  |---|---|---|---|---|
  | yes | no | no | `WORKING_TREE` | none |
  | yes | yes | no | `WORKING_TREE` | ``ticket `<id>` changed on both `<B>` and `<main>`; rebase `<B>` onto `<main>` `` |
  | yes | either | yes | `WORKING_TREE` | ``ticket `<id>` changed on both `<B>` and `<today>` `` |
  | no | no | no | `WORKING_TREE` | none (the copies are the same; edits then go to `B`) |
  | no | yes | no | `today` (`main`) | ``ticket `<id>` changed on `<main>` since `<B>` split from it; rebase `<B>` onto `<main>`, then read it again`` |
  | no | either | yes | `today` | none (the ticket branch wins, as today) |

- `Repo._choose_source` uses `ref` for every read, and records `conflict` in a new cache `_branch_conflicts: dict[TaskId, str]`, cleared in `_invalidate` with the other caches. A new public `Repo.branch_conflict(task_id) -> str | None` returns it (choosing the source first if needed).
- Commands on one ticket refuse: `Repo.lookup` raises `ChittyError(conflict)` when there is one, so `find`, `show`, `edit`, `note` and every other command that names a ticket refuse, with no change to `cli.py` or `mcp.py`.
- Listing never refuses for a conflict: `Repo.tasks` and `children_of` already read through `_source_files` and must stay that way. The dependency lookup in `_selection_facts` (`repo.find(dependency_id)`, `store.py`) must not turn a conflict into a broken dependency: add `Repo.find_listed(task_id)`, the same as `find` without the conflict check, and use it there.
- Writes follow `ref`, as today: with `WORKING_TREE`, `chitty edit` on `B` writes and commits on `B`.

Out of scope: showing conflicts in `chitty list` (`TASK-603`); landing a planning branch (`TASK-340`); the cold-read guide's wording (readers started in the planner's worktree get this for free).

Tests:

- Pure, in `tests/test_property_ticket_source.py`: a property drawing `today` (`WORKING_TREE` is not drawn; draw `main` or a ticket-branch name such as `task-3` or `origin/task-3`), both booleans, and branch and main names, asserting the table; and a plain loop (or `subTest`s) over every combination of the two booleans with `today` = `main` and `today` = `task-3`, with fixed names, asserting each row's `ref` and exact `conflict`, so every row is checked whatever the Hypothesis profile. The existing `ticket_source` tests are not touched.
- Real Git, in a new `tests/test_source_current_branch.py` with `RepoTestCase`: a repository with `TASK-1`, `TASK-2`, and `TASK-4` (which `depends_on` `TASK-2`) committed on `main`; a branch `plan-a` in a linked worktree.
  - (a) On `plan-a`, `chitty edit TASK-1 --title "Branch title"`; then `chitty show TASK-1` in that worktree prints `Branch title`, and in the main checkout prints the old title.
  - (b) Commit a title change to `TASK-2` on `main`. In the `plan-a` worktree, `chitty show TASK-2` exits non-zero with the `changed on <main> since` message; `chitty list` exits 0, its `TASK-2` line has `main`'s new title, and its stderr does not contain `depends on`.
  - (c) Then change `TASK-2` on `plan-a` too (commit with `git` directly): `chitty show TASK-2` there fails with the `changed on both <plan-a> and <main>` message; `chitty list` exits 0 and its `TASK-2` line has `plan-a`'s title.
  - (d) `TASK-3` with a `task-3` branch ahead of `main`: on `plan-a`, `chitty show TASK-3` gives the `task-3` copy.
  - (e) A fresh branch `plan-b` from `main` with no commits: `chitty show TASK-1` there prints `main`'s copy (this passes today too), and `chitty edit TASK-1 --title X` there exits 0 and makes a commit on `plan-b` that changes `TASK-1`'s file (this fails today; record it).
  - (f) Then change `TASK-3` on `plan-a` too (commit with `git` directly): `chitty show TASK-3` there fails with the `changed on both` message naming `plan-a` and `task-3`.

## Acceptance Criteria

- [ ] The property, the row loop and the six real-Git cases pass; before the change the pure tests, the edit and show steps of (a), the `show` steps of (b), (c) and (f), and the edit step of (e) fail; record both runs in a note
- [ ] All existing `ticket_source` and source-copy tests pass unchanged; `make check` passes

## Notes

Planning blocker: the table requires a `current_changed` + K case to report the ref that today's logic would choose, but K means only that at least one candidate remains. With divergent local `task-3` and `origin/task-3` candidates, neither contains the other: `src/chitty/ticket_source.py` raises `has diverged refs` before choosing any ref, as covered by `test_rule_5_divergence_names_generated_remaining_candidates` and `tests/test_source_copy_errors.py`. Thus no such chosen ref exists, yet the table requires a both-changed message naming it. Decide whether divergence takes precedence in this case or specify another deterministic conflict message and its test fixture and assertions. The existing priority instruction only resolves ordering against `changed_on_both`, not divergence.

I inspected the remaining table, source selection and existing property and source-copy tests; the prescribed single-candidate real-Git scenarios do not resolve this multi-candidate case. No implementation or regression runs were performed because the policy for this valid graph is unresolved. No code changes were made.

Resolved the planning blocker above, with the person (2026-11-23): `ticket_source` is unchanged and runs first, so `has diverged refs` still wins; the new rule is a separate pure `branch_choice` applied to its result. Also changed: when only `main` changed the ticket, commands on that ticket refuse and say to rebase, and listing shows `main`'s copy without refusing (flagging is `TASK-603`).

Cold read 2026-11-23 found that `TASK-521` (done, commit `b80348dd`) already covers most of this ticket, for branches named `plan/...` only. In that checkout, `chitty show ID` and `chitty edit ID` use the checkout's copy (`Repo.planning_branch`, `Repo.find_for_show`, `Repo.edit_planning`). The edit refuses with `planning edit for <id> conflicts with <ref>` when any other visible branch, `main` included, changed the ticket since the split (`Repo._reject_planning_conflicts`). Gaps against the person's 2026-11-23 rule: `show` does not refuse on such a conflict, the message does not say to rebase, and `note` and other single-ticket commands are not covered. The rewrite above duplicates `TASK-521` with a second mechanism, so it should not be built as written. Waiting for the person to decide: stay with `plan/` branches, or extend to every branch.

Decided with the person, 2026-11-23: an out-of-date copy on the branch is never refused. The command proceeds and prints a strong warning, which does not tell the agent to rebase. The agent instructions (the plan and cold-read guides) say to rebase when the warning appears. `chitty note`, like `edit`, writes to the branch's copy. Still open: whether this replaces `TASK-521`'s refusal in `edit` too, and whether it applies only to `plan/...` branches or to every branch.

Decided with the person, 2026-11-23 (later): every edit, note and other write to a ticket goes to the branch the checkout is on, with the same rules on every branch (only small exceptions; if the rules do not work, fix the rules first). Chitty should avoid refusing: warn instead, and warn generously. It can be made stricter once we see the need. So the `plan/` special case from `TASK-521`, including its edit refusal, gives way to the general rule. Exceptions under discussion: a ticket being worked on its own `task-<n>` branch, edited from another checkout; tickets filed from a ticket branch.

## History

- 2026-11-22T22:51:27Z plucky-umber-wren → cold-read
- 2026-11-22T22:53:28Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:56:25Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:57:16Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T22:57:16Z plucky-umber-wren cold-read → todo
- 2026-11-22T22:59:45Z zesty-ochre-adder todo → doing
- 2026-11-22T23:02:17Z zesty-ochre-adder: changed owner, notes
- 2026-11-22T23:02:17Z zesty-ochre-adder doing → planning
- 2026-11-23T08:22:27Z plucky-umber-wren: changed description, acceptance criteria, notes
- 2026-11-23T08:22:40Z plucky-umber-wren planning → cold-read
- 2026-11-23T08:24:25Z plucky-umber-wren: changed notes
- 2026-11-23T08:24:25Z plucky-umber-wren cold-read → planning
- 2026-11-23T08:29:51Z plucky-umber-wren: changed notes
- 2026-11-23T08:34:09Z plucky-umber-wren: changed notes
