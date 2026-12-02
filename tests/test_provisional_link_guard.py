from chitty.ids import TaskId
from chitty.store import Repo
from tests.conftest import RepoDirs
from tests.support import commit_all, git, init_git, ticket_file


def fixture(repo: RepoDirs, stale, link):
    init_git(repo.root)
    ticket_file(repo.root, "tasks", "TASK-AAAAAA", provisional=True)
    if not stale:
        ticket_file(repo.root, "tasks", "TASK-BAAAAA", provisional=True)
    location, name = ("tasks", "TASK-3") if stale else ("other", "OTHER-1")
    path = ticket_file(repo.root, location, name)
    text = path.read_text()
    if link == "structured":
        field = "depends_on: [task-aaaaaa]" if stale else "depends_on: [TASK-BAAAAA]"
        text = text.replace("status: todo\n", f"status: todo\n{field}\n")
    elif link == "prose":
        text += "See TASK-AAAAAA.\n" if stale else "See TASK-BAAAAA.\n"
    else:
        text = text.replace("status: todo\n", "status: todo\ndepends_on: [TASK-CAAAAA]\n")
    path.write_text(text)
    commit_all(repo.root)
    if stale:
        git(repo.root, "switch", "-c", "task-3")
        path.write_text(
            path.read_text()
            .replace("depends_on: [task-aaaaaa]\n", "")
            .replace("See TASK-AAAAAA.\n", "")
        )
        if link != "structured" and link != "prose":
            path.write_text(path.read_text() + "\nBranch.\n")
        commit_all(repo.root)
        git(repo.root, "switch", "main")
        assert Repo.open(repo.root).source_of(TaskId.parse("TASK-3")) == "task-3"
    return path


def ref_fixture(repo: RepoDirs, case: str) -> None:
    init_git(repo.root)
    ticket_file(repo.root, "tasks", "TASK-AAAAAA", provisional=True)
    commit_all(repo.root)
    if case == "branch-adds":
        path = ticket_file(repo.root, "tasks", "TASK-3")
        commit_all(repo.root)
        git(repo.root, "switch", "-c", "task-3")
        path.write_text(
            path.read_text().replace("status: todo\n", "status: todo\ndepends_on: [task-aaaaaa]\n")
        )
    else:
        git(repo.root, "switch", "-c", "task-3")
        path = ticket_file(repo.root, "tasks", "TASK-3")
        if case == "branch-only":
            path.write_text(
                path.read_text().replace(
                    "status: todo\n", "status: todo\ndepends_on: [TASK-AAAAAA]\n"
                )
            )
        else:
            path.write_text(path.read_text() + "See TASK-AAAAAA.\n")
    commit_all(repo.root)
    git(repo.root, "switch", "main")
    assert Repo.open(repo.root).source_of(TaskId.parse("TASK-3")) == "task-3"


def check_ref_link(repo: RepoDirs, case, field):
    ref_fixture(repo, case)
    before = state(repo)
    mapping, _, skipped, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert mapping == {}
    assert skipped == (f"TASK-AAAAAA: TASK-3 links to it in {field}",)
    assert state(repo) == before


def test_branch_only_link(repo: RepoDirs):
    check_ref_link(repo, "branch-only", "depends_on")


def test_branch_adds_link(repo: RepoDirs):
    check_ref_link(repo, "branch-adds", "depends_on")


def test_branch_only_prose(repo: RepoDirs):
    ref_fixture(repo, "branch-only-prose")
    before = state(repo)
    mapping, _, _, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert mapping == {TaskId.parse("TASK-AAAAAA"): TaskId.parse("TASK-4")}
    assert state(repo) == before


def state(repo: RepoDirs):
    return (
        git(repo.root, "rev-parse", "HEAD"),
        git(repo.root, "ls-files", "-s"),
        {p: p.read_bytes() for p in (repo.root / "chitty").rglob("*") if p.is_file()},
    )


def test_links(repo: RepoDirs):
    check_refusal(repo, False)


def test_stale_link(repo: RepoDirs):
    check_refusal(repo, True)


def test_one_untouched_ticket_blocks_multiple_candidates(repo: RepoDirs):
    init_git(repo.root)
    ticket_file(repo.root, "tasks", "TASK-AAAAAA", provisional=True)
    ticket_file(repo.root, "tasks", "TASK-BAAAAA", provisional=True)
    other = ticket_file(repo.root, "other", "OTHER-1")
    other.write_text(
        other.read_text().replace(
            "status: todo\n",
            "status: todo\ndepends_on: [TASK-AAAAAA, TASK-BAAAAA]\n",
        )
    )
    commit_all(repo.root)
    before = state(repo)
    mapping, _, skipped, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert mapping == {}
    assert skipped == (
        "TASK-AAAAAA: OTHER-1 links to it in depends_on",
        "TASK-BAAAAA: OTHER-1 links to it in depends_on",
    )
    result = Repo.open(repo.root).renumber_provisional()
    assert result.changes == ()
    assert result.skipped == skipped
    assert state(repo) == before


def check_refusal(repo: RepoDirs, stale):
    fixture(repo, stale, "structured")
    before = state(repo)
    expected = (
        "TASK-AAAAAA: TASK-3 links to it in depends_on"
        if stale
        else "TASK-BAAAAA: OTHER-1 links to it in depends_on"
    )
    mapping, _, skipped, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert skipped == (expected,)
    assert {str(k): str(v) for k, v in mapping.items()} == (
        {} if stale else {"TASK-AAAAAA": "TASK-1"}
    )
    assert state(repo) == before


def check_success(repo: RepoDirs, stale, link):
    path = fixture(repo, stale, link)
    before = state(repo)
    mapping, writable, _, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    expected = {"TASK-AAAAAA": "TASK-4" if stale else "TASK-1"}
    if not stale:
        expected["TASK-BAAAAA"] = "TASK-2"
    assert {str(k): str(v) for k, v in mapping.items()} == expected
    assert path not in [t.path for t in writable]
    assert state(repo) == before


def test_unconfigured_prose(repo: RepoDirs):
    check_success(repo, False, "prose")


def test_stale_prose(repo: RepoDirs):
    check_success(repo, True, "prose")


def test_control(repo: RepoDirs):
    check_success(repo, False, "control")
