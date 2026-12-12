---
title: 'Unknown owner: say why `chitty run` skips it'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-VKEYNW
---

## Description

The person found this very confusing. They believed the owner field had been removed, yet it still silently decides what `chitty run` picks up.

What happened (project `circuitry`, chitty 0.14.0):
- `chitty list` showed 👤 on three tickets. None were owned by `human`. Two were owned by `antigravity` (CIRCUIT-118 and CIRCUIT-133, both in `review`), and one by `untestable` (CIRCUIT-140, `todo`). `[agent_commands]` in `chitty.toml` is empty.
- `skip_reason` in `selection.py` returns `f"{HUMAN_GLYPH} {owner}"` for any owner that is not a registered agent in todo/doing. So 👤 means "owned by something `chitty run` won't run", not "human". The person read it as "human ticket" and could not tell why the runner was ignoring them.
- `chitty list --needs-human` showed CIRCUIT-140 but not the antigravity tickets, even though all three had the same 👤 icon.
- A bulk `chitty: plan ...` commit on main (68b9843) rewrote `owner: "@antigravity"` into an `owner:antigravity` label. Meanwhile the ticket branches (`circuit-118`, `circuit-133`) still had `owner: "@antigravity"`, and selection read the branch copy. So the owner survived what looked like its removal. `chitty edit --owner ''` on main did nothing for selection, and chitty warned "also changed on refs/heads/circuit-118". The edit only worked when run inside the ticket worktrees.
- Cost: about 15 tool calls of reading chitty source to explain the icon, plus a wasted plan worktree.

Suggestions:
1. Use a different glyph for "owned by an unregistered/non-runnable owner", and keep 👤 for `owner: human` only. Or show plainly "skipped: owner `antigravity` has no agent_commands entry".
2. Warn in `chitty check`/`chitty list` when an owner names neither `human` nor a key in `[agent_commands]`, because such tickets are never run.
3. If owners were meant to be removed or migrated to labels, finish the migration across ticket branches too, not just main. Or say in `chitty edit --help` that owner edits must be made where the ticket's live copy is (its branch).
4. Make `--needs-human` and the 👤 icon agree on what "waiting on the person" means.

## Notes

### 2026-12-12T11:17:52Z plucky-zinc-wren

Suggestion origin: circuitry

### 2026-12-12T11:20:05Z plucky-zinc-wren

Triage: TASK-10387 made an owner naming a configured agent run with that agent. What remains: an owner naming no agent and not `human` shows the human glyph, and `--needs-human` disagrees with that glyph. Point 3 (owner surviving on ticket branches) is the general branch-copy rule, out of scope here.

## History

- 2026-12-12T11:17:52Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:52Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:05Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:05Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-VKEYNW
- 2026-12-12T11:51:56Z plan-loop: changed owner
- 2026-12-12T11:51:56Z plan-loop to-plan → planning
