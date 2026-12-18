## Chitty

Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit task files.
Put paths, commands, IDs, and code in backticks.
Pass text with backticks or apostrophes through a file option (`--description-file -`, or `--sections-file -` for several fields) with one quoted heredoc (`<<'EOF'`).
Run `chitty --help` for the command reference.
Do not change another project's files or repo unless the person asks; send the work with `chitty insist` (state need, why, evidence; receiver plans) and add the request ID to `depends_on`, or `chitty suggest` if optional.

Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<need, why, evidence>"` (`chitty` for Chitty; receiver plans), or `--observation` if you only noticed something (what happened and its cost); having none is normal.

Never commit on `main`. Exception: make and commit setup changes (`chitty init`
and `chitty guide setup` config edits) in the main checkout. Outside ticket
work, use `chitty worktree plan|hotfix <name>` (ticket edits or other changes);
run checks and fast-forward `main` (`chitty land` does both).
