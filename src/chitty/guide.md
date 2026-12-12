## Chitty

Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit task files.
Put paths, commands, IDs, and code in backticks.
Pass text with backticks or apostrophes through a file option (`--description-file -`, or `--sections-file -` for several fields) with one quoted heredoc (`<<'EOF'`).
Run `chitty --help` for the command reference.
When a ticket needs another project's work, use `chitty insist` and add the printed request ID to `depends_on`.

Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<details>"` (`chitty` for Chitty) if you know what should change, or add `--observation` if you only noticed something, saying what happened and what it cost; having none is normal.

Never commit on `main`. Exception: make and commit setup changes (`chitty init`
and `chitty guide setup` config edits) in the main checkout. Outside ticket
work, use `chitty worktree plan|hotfix <name>` (ticket edits or other changes);
run checks and fast-forward `main` (`chitty land` does both).
