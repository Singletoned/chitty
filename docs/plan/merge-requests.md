# Merge requests

For repositories owned by other people, where work reaches `main` through a
merge request (MR) that someone else reviews and merges. Decided with the
person on 2026-12-19; epic label `epic:mr-workflow`.

## Flow

1. `chitty target feature/x` makes `feature/x` the **target branch**. While a
   target is set, it takes over everything `main_branch` does: tickets are
   numbered, read and written on it, ticket branches start from it, and
   landings fast-forward it. The main checkout is switched to it.
2. Chitty's own work and review run as usual against the target.
3. When the target is ready, `chitty mr` pushes it and opens or updates an MR
   into `main_branch`. Chitty drafts the description from the tickets that
   landed on the target, and a small agent checks it before it is used.
4. A ticket is `done` when it lands on the target. The MR review is the other
   person's process, outside chitty. Tickets show as `done` on `main` once the
   MR merges upstream.
5. `chitty target --clear` returns to `main_branch`.

One target at a time per checkout. Several targets at once (a per-ticket
target, with tickets kept on `main` and copied to and from target branches)
was considered and set aside until real use shows the need.

## Where the target is stored

In the repository's local Git config, not in `chitty.toml`: the config file
is pushed with the MR in the default mode, and the target is local state.
`main_branch` in `chitty.toml` stays the upstream branch MRs merge into.

## GitHub and GitLab merge requests

`chitty mr` compares local target and `main_branch` tips, selecting tickets
that are done on the target but not done on main. It refuses an empty selection
or a missing target before pushing. It uses `branch.<target>.remote`, falling
back to `origin`. GitHub remotes use `gh`; hosts containing `gitlab` use
`glab`. HTTPS, scp-style SSH and `ssh://` remotes are supported, including
nested GitLab groups. Every `glab` call names the full HTTPS repository URL;
HTTPS ports are retained and SSH ports are omitted. Other hosts are refused.
It pushes the target without force to the same-named branch, then creates or
updates the sole open request into `main_branch`. Multiple matches are an error.

The title is the ticket title for one ticket, otherwise the target branch.
The body lists ticket IDs and titles in ID order, with each ticket's Summary if
present. Before pushing, the required `mr_check_command` receives a prompt with
the draft and selected IDs, runs read-only in the repository root with closed
stdin, and prints the checked description. Failure or empty output stops the
push. Each run replaces the host title and body; host-side edits are lost.

## Pushing ticket files

- Default: ticket files are pushed with the code, so `chitty/` appears in the
  MR. This suits projects that accept the directory.
- `push_tickets = false`, chosen at `chitty init`: `chitty mr` fetches remote
  `main_branch` and rewrites only target commits not reachable from it, on
  their rewritten parents, without rebasing onto the remote tip. It removes
  `chitty/`, `chitty.toml`, the managed `AGENTS.md` block, the `.worktrees/`
  ignore line, and a `CLAUDE.md` symlink to a removed `AGENTS.md`; empty files
  and commits are dropped. Metadata is preserved. The deterministic copy is
  pushed without force, leaving the local target unchanged; adding commits
  extends the copy even if remote main advances. Rebasing the target may make
  the push non-fast-forward. Missing remote main and merge commits to rewrite
  are refused before pushing.
- In that mode the local `main_branch` holds chitty's setup commits upstream
  lacks. Keep it current with `git pull --rebase`; the stripped copy drops
  those commits.

## Who pushes

`chitty mr` is the one command that pushes. Agents run it only when the
person or a ticket explicitly tells them to.
