# Public project checklist

Every public project should look solid and maintained on GitHub and PyPI,
because people judge it from those pages. Check this at the end of each sprint
or release. In chitty, `make release` does it last.

## Checked by script

Run `python3 <chitty checkout>/scripts/public_check.py [REPO_DIR]`. It needs
`git`, an authenticated `gh` and network access, and exits 1 if anything fails:

- `main` is pushed: nothing on local `main` is missing from `origin/main`.
- GitHub About box: description, homepage (the PyPI page or docs) and topics.
- Repository name and README title are lowercase.
- The latest run of every workflow on `main` passed, and CI also runs on pull
  requests.
- The README has badges (CI, PyPI version, Python versions, licence) and a demo
  (a code block) near the top.
- `LICENSE` exists.
- No planning or design Markdown at the top level: it goes under `docs/`.
- `CHANGELOG.md` names the latest `v*` tag, and that tag has a GitHub Release.
- On PyPI: an author, a summary that matches the GitHub description, and a
  link to the GitHub repository.

## Needs judgement

- The README opens with one plain sentence on what the project does, then a
  short real demo (a terminal transcript, GIF or asciinema), then install and
  quick start.
- The top level holds nothing a newcomer would find confusing; explain
  anything unusual in the README.
- The project name is lowercase in prose, docs and metadata, unless there is a
  good reason not to.
- The changelog and release notes read well to someone outside the project.
