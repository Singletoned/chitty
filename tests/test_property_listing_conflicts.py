import os
import tempfile
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from tests import examples
from tests.conftest import CliRepo
from tests.support import SourceCopy


@settings(max_examples=examples(25), deadline=None)
@given(states=st.lists(st.sampled_from(["plain", "both", "diverged"]), min_size=1, max_size=4))
def test_conflicts(cli: CliRepo, states):
    """`list` marks with 🔀 and the error only tickets whose local and remote branches diverged, and
    shows the branch copy of a ticket changed on both sides.
    """
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as temp:
        example = SourceCopy(Path(temp))
        os.chdir(example.root)
        try:
            (example.root / "chitty.toml").write_text((cli.root / "chitty.toml").read_text())
            example.init_git()
            for number in range(1, len(states) + 1):
                example.file(number)
            example.commit()
            errors = {}
            for number, state in enumerate(states, 1):
                if state == "plain":
                    continue
                example.git("checkout", "-b", f"task-{number}")
                example.file(number, "branch")
                example.commit()
                if state == "diverged":
                    example.git(
                        "update-ref",
                        f"refs/remotes/origin/task-{number}",
                        example.git("rev-parse", "HEAD"),
                    )
                    example.git("reset", "--hard", "main")
                    example.file(number, "local")
                    example.commit()
                    errors[f"TASK-{number}"] = (
                        f"ticket `TASK-{number}` has diverged refs: "
                        f"`origin/task-{number}`, `task-{number}`"
                    )
                example.git("checkout", "main")
                if state == "both":
                    example.file(number, "main")
                    example.commit()

            output = cli.run("list").output
            listed = cli.json("list")
            assert {item["id"] for item in listed} == {
                f"TASK-{n}" for n in range(1, len(states) + 1)
            }
            assert len(listed) == len(states)
            for item in listed:
                ticket = item["id"]
                line = next(line for line in output.splitlines() if line.startswith(ticket + " "))
                if ticket in errors:
                    assert "🔀" in line
                    assert errors[ticket] in output
                    assert item["conflict"] == errors[ticket]
                else:
                    assert "🔀" not in line
                    assert "conflict" not in item
                    if states[int(ticket.split("-")[1]) - 1] == "both":
                        assert item["title"] == "branch"
        finally:
            os.chdir(original_cwd)


def test_next_and_show_use_branch_changed_on_both(cli: CliRepo, source: SourceCopy):
    """For a ticket changed on both `main` and its branch, `next` and `show` use the branch copy."""
    source.setup_changed_both()
    path = source.file(1, "main")
    path.write_text(path.read_text().replace("status: todo", "status: todo\npriority: high"))
    source.commit()
    assert "TASK-1" in cli.run("next").output
    assert "title: branch" in cli.run("show", "TASK-1").output
