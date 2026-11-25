---
title: Read and write a ticket on the current branch, warning when another branch changed it
status: planning
priority: high
depends_on:
  - TASK-604
  - TASK-10027
created: 2026-11-22
---

## Description

Decided with the person, 2026-11-23. The earlier detailed spec in this ticket's history is superseded; plan afresh from these decisions.

- Commands on one ticket (`show`, `edit`, `note`, in the CLI and MCP alike) read and write the copy in the current checkout, on every branch, `main` included, with the same rules everywhere. No exception was found: workers do not file tickets from their branches (`TASK-605`), and editing a ticket on `main` while a worker has it is deliberate; the worker is warned and rebases.
- Chitty does not refuse for any of this; it warns, generously, on stderr (and in MCP results). It can be made stricter later if needed. This removes today's refusal `latest committed version is on branch <b>` (see `tests/test_check_cross_branch_references.py`, `tests/test_cli.py` around `test_allows_writes_in_the_branch_with_the_latest_version`, `tests/test_mcp.py::test_cross_branch_write_error_matches_the_cli`), and `TASK-521`'s `plan/...` special case with its edit refusal (`Repo.planning_branch`, `find_for_show`, `edit_planning`, `_reject_planning_conflicts`; `tests/test_planning_worktrees.py`), which the general rule replaces.
- Warnings name every other branch that changed the ticket since it split from this one, with the ticket's status there, for example that it is `done` on another branch. A warning does not tell the agent to rebase; the guides do (`TASK-605`). When the ticket is not in this checkout at all, show the copy from the branch that has it, and say so.
- The runner and other internal reads keep using today's cross-branch selection (`Repo.find`): `chitty run` decides landing from the status on the ticket branch, read in the main checkout.
- The branch facts come from `TASK-604`'s once-per-command index, never from per-ticket Git calls.

To be planned: exact messages, store methods, the tests replaced, and real-Git cases.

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

Planner, 2026-11-23: the write-guard tickets built on the 2026-11-22 "refuse" decision are parked in `backlog` as superseded by this ticket: `TASK-385` (refuse only when a different copy exists, `write_refusal`), `TASK-397` (multi-ticket writes refusing too late), `TASK-647` (`Edit.skip_current_version`, `allow_stale`), `TASK-648` (`_prepare_write` before the guard) and `TASK-387` (docs). When planning this ticket, decide what replaces each: removing `Repo._require_current_version` (`src/chitty/store.py`) probably makes `skip_current_version` and `allow_stale` dead, so their removal may belong here or in one small follow-up. `TASK-547`'s `src/chitty/write_guard.py` (done) will have no caller and can be deleted. A real example of the refusal, 2026-11-23: `chitty edit TASK-385` in the main checkout failed with `TASK-385's latest committed version is on branch task-385; run Chitty in worktree .worktrees/task-385`.

Folded in 2026-11-25, two reports this ticket's rules settle:
- TASK-662 (shelfpath): `chitty archive 11` in a `plan/data-bankruptcy` worktree failed with "TASK-11's latest committed version is on branch main; run Chitty in worktree <main checkout>", right after `chitty edit 11` had committed on that plan branch. The only way through was archiving from the main checkout, which commits on `main`. Include `archive` among the one-ticket commands that read and write the current checkout's copy, or say why not.
- TASK-678: a `cold-reader` for TASK-464 ran `chitty show TASK-464` from the main checkout while the planner's newer copy was on `plan/branch-race-setup-commit`. It got the stale `main` copy with no criteria, nothing warned it, and the read was wasted. The warning here should cover `plan/` branches, naming the branch and its worktree.

Planner, 2026-11-25: TASK-10027 does the `plan/` part first, without TASK-604: `Repo.edit_current` and `Repo.archive_current` for the CLI and MCP front ends. Generalise those methods to every branch here, rather than adding a second mechanism.

Planner, 2026-11-25 (later): TASK-10027 now covers every branch except the configured main branch and ticket branches (`task-<n>`), through `Repo.edit_current` and `Repo.archive_current`. What is left here: those two kinds of branch, and the warnings.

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
- 2026-11-23T08:47:32Z plucky-umber-wren: changed title, dependencies, description
- 2026-11-23T16:07:58Z youthful-quartz-zander: changed notes
- 2026-11-25T20:44:53Z golden-coral-stoat: changed notes
- 2026-11-25T22:59:40Z calm-ochre-quail: changed dependencies, notes
- 2026-11-25T23:07:23Z calm-ochre-quail: changed notes
