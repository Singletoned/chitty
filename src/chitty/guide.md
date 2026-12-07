## Chitty

Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit task files.
Put paths, commands, IDs, and code in backticks.
Pass text with backticks or apostrophes through a file option (`--description-file -`, or `--sections-file -` for several fields) with one quoted heredoc (`<<'EOF'`).
Run `chitty --help` for the command reference.
Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<details>"` (`chitty` for Chitty) if you know what should change, or add `--observation` if you only noticed something, saying what happened and what it cost; having none is normal.

Never commit your changes on `main`. Outside ticket work, use
`chitty worktree plan <name>` for ticket edits or `chitty worktree hotfix <name>`
for any other change. Run the checks, then fast-forward `main` (`chitty land`
does this for `plan/` and `hotfix/` branches).
