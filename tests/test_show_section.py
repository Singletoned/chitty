import re

from hypothesis import given
from hypothesis import strategies as st

from chitty.model import SECTION_ORDER
from tests.conftest import CliRepo
from tests.support import commit_all, git, init_git


@given(
    sections=st.sets(st.sampled_from(SECTION_ORDER)),
    text=st.text(alphabet="abc XYZ012", min_size=1, max_size=30).filter(str.strip),
    casing=st.lists(st.booleans(), min_size=19, max_size=19),
)
def test_section_matches_full_show(cli: CliRepo, sections, text, casing):
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    sections = sections | {"Description"}
    bodies = {name: text.strip() for name in sections}
    for name in ("Acceptance Criteria", "Questions"):
        if name in bodies:
            bodies[name] = f"- [ ] {text.strip()}\n- [x] second"
    if "History" in bodies:
        bodies["History"] = f"- 2026-01-01T00:00:00Z actor: {text.strip()}"
    path.write_text(
        "---\ntitle: Example\nstatus: todo\ncreated: 2026-01-01\n---\n"
        + "".join(f"\n## {name}\n\n{bodies[name]}\n" for name in SECTION_ORDER if name in bodies)
    )
    full = cli.run("show", "TASK-1", "--history").stdout
    for name in sections:
        match = re.search(rf"(?m)^## {re.escape(name)}\n\n(.*?)(?=\n\n## |\Z)", full, re.DOTALL)
        assert match is not None
        varied = "".join(c.upper() if casing[i] else c.lower() for i, c in enumerate(name))
        assert (
            cli.run("show", "TASK-1", "--section", varied).stdout == match.group(1).rstrip() + "\n"
        )


def test_section_errors(cli: CliRepo):
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.parent.mkdir(parents=True)
    header = "---\ntitle: Example\nstatus: todo\ncreated: 2026-01-01\n---\n"
    for name in SECTION_ORDER:
        for body in ("", f"\n## {name}\n\n   \n"):
            description = "" if name == "Description" else "\n## Description\n\nValid\n"
            path.write_text(header + description + body)
            result = cli.run("show", "TASK-1", "--section", name, exit_code=1)
            assert name in result.stderr
    result = cli.run("show", "TASK-1", "--section", "Description", "--json", exit_code=2)
    assert "cannot be combined" in result.stderr


def test_section_uses_ticket_branch(cli: CliRepo):
    init_git(cli.root)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\ntitle: Example\nstatus: todo\ncreated: 2026-01-01\n---\n\n## Description\n\nMain\n"
    )
    commit_all(cli.root)
    git(cli.root, "switch", "-c", "task-1")
    path.write_text(path.read_text().replace("Main", "Branch"))
    commit_all(cli.root)
    git(cli.root, "switch", "main")
    assert cli.run("show", "TASK-1", "--section", "description").stdout == "Branch\n"
