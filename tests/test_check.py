import shutil
from collections import Counter

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.check import check, code_span_problems, fix
from chitty.config import CHITTY_VERSION, inbox_path, register_project
from chitty.errors import ChittyError
from chitty.shared_state import project_prefixes, record_project
from chitty.store import Repo
from tests.conftest import CliRepo, RepoDirs
from tests.support import commit_all, git, init_git, ticket_file
from tests.test_store import Store, open_store


@pytest.fixture(autouse=True)
def clean_config(repo: RepoDirs):
    source = repo.root / "chitty.toml"
    source.write_text(source.read_text().replace('\n[contexts.human]\nprefix = "HUMAN"\n', "\n"))


def test_check_warns_about_shared_prefix(cli: CliRepo):
    source = cli.root / "chitty.toml"
    source.write_text('format = 1\nprefix = "ECHO"\nproject = "echo-a"\nautocommit = false\n')
    record_project("echo-b", "ECHO")
    ticket = ticket_file(cli.root, "tasks", "ECHO-1")
    message = "prefix ECHO is also used by echo-b; choose a unique prefix (see chitty init)"
    assert f"warning: {message}" in cli.run("check").output
    assert {"path": str(source), "message": message, "severity": "warning"} in cli.json("check")
    assert message not in cli.run("check", str(ticket)).output
    record_project("echo-b", "OTHER")
    assert "prefix ECHO is also used" not in cli.run("check").output


def test_forget_deleted_checkout_clears_prefix(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    (cli.root / "chitty.toml").write_text(
        'format = 1\nprefix = "ECHO"\nproject = "echo-a"\nautocommit = false\n'
    )
    init_git(cli.root)
    cli.run("init")
    other = cli.tmp / "other"
    other.mkdir()
    init_git(other)
    (other / "chitty.toml").write_text(
        'format = 1\nprefix = "ECHO"\nproject = "echo-b"\nautocommit = false\n'
    )
    monkeypatch.chdir(other)
    cli.run("init")
    monkeypatch.chdir(cli.root)
    shutil.rmtree(other)
    assert "prefix ECHO is also used by echo-b" in cli.run("check").output
    output = cli.run("forget", "echo-b").output
    assert "shared record" in output and "inbox" in output
    assert not inbox_path("echo-b").exists()
    assert "echo-b" not in project_prefixes().get("ECHO", [])
    assert "prefix ECHO is also used" not in cli.run("check").output


def test_forget_record_or_orphan_inbox(cli: CliRepo):
    record_project("record-only", "REC")
    assert "shared record" in cli.run("forget", "record-only").output
    assert "record-only" not in project_prefixes().get("REC", [])
    register_project("orphan", cli.tmp / "gone")
    assert "inbox" in cli.run("forget", "orphan").output
    assert not inbox_path("orphan").exists()


def test_check_warns_from_recorded_projects(cli: CliRepo, monkeypatch):
    source = cli.root / "chitty.toml"
    source.write_text('format = 1\nprefix = "ECHO"\nproject = "echo-a"\nautocommit = false\n')
    cli.run("check")
    other = cli.tmp / "echo-b"
    other.mkdir()
    (other / "chitty.toml").write_text(
        'format = 1\nprefix = "ECHO"\nproject = "echo-b"\nautocommit = false\n'
    )
    monkeypatch.chdir(other)
    shutil.rmtree(cli.root)
    assert (
        "warning: prefix ECHO is also used by echo-a; choose a unique prefix (see chitty init)"
        in cli.run("check").output
    )


def test_check_records_only_from_main_checkout(cli: CliRepo, monkeypatch):
    source = cli.root / "chitty.toml"
    source.write_text('format = 1\nprefix = "OLD"\nproject = "echo-a"\nautocommit = false\n')
    init_git(cli.root)
    cli.run("init")
    assert project_prefixes() == {"OLD": ["echo-a"]}
    commit_all(cli.root)
    worktree = cli.tmp / "worktree"
    git(cli.root, "worktree", "add", "-b", "work", str(worktree))
    source.write_text(source.read_text().replace('prefix = "OLD"', 'prefix = "NEW"'))
    work_source = worktree / "chitty.toml"
    work_source.write_text(work_source.read_text().replace('prefix = "OLD"', 'prefix = "NEW"'))
    record_project("echo-b", "NEW")
    monkeypatch.chdir(worktree)
    assert "prefix NEW is also used by echo-b" in cli.run("check").output
    assert project_prefixes() == {"OLD": ["echo-a"], "NEW": ["echo-b"]}
    monkeypatch.chdir(cli.root)
    ticket = ticket_file(cli.root, "tasks", "NEW-1")
    cli.run("check", str(ticket))
    assert project_prefixes() == {"OLD": ["echo-a"], "NEW": ["echo-b"]}
    monkeypatch.setenv("CHITTY_READ_ONLY", "1")
    assert "prefix NEW is also used by echo-b" in cli.run("check").output
    assert project_prefixes() == {"OLD": ["echo-a"], "NEW": ["echo-b"]}
    monkeypatch.delenv("CHITTY_READ_ONLY")
    cli.run("check")
    assert project_prefixes() == {"NEW": ["echo-a", "echo-b"]}


@pytest.mark.parametrize("pyproject", [False, True])
def test_warns_about_ignored_context_keys(cli: CliRepo, pyproject):
    cli.run("add", "-s", "todo", "Example", "-d", "Description.")
    source = cli.root / "chitty.toml"
    text = (
        'format = 1\nprefix = "TASK"\nautocommit = false\n'
        '[contexts.human]\nprefix = "HUMAN"\nreview = false\n'
        "[contexts.backlog]\nrandom_ids = true\n"
    )
    text = f'chitty_version = "{CHITTY_VERSION}"\n' + text
    if pyproject:
        source.unlink()
        source = cli.root / "pyproject.toml"
        text = "[tool.chitty]\n" + text.replace("[contexts.", "[tool.chitty.contexts.")
    source.write_text(text)
    output = cli.run("check").output
    warnings = [line for line in output.splitlines() if "warning:" in line]
    human = [line for line in warnings if "contexts.human" in line]
    backlog = [line for line in warnings if "contexts.backlog" in line]
    assert len(warnings) == 2
    assert len(human) == len(backlog) == 1
    assert "prefix" in human[0] and "review" in human[0]
    assert "random_ids" in backlog[0]
    assert "contexts.human" not in cli.run("check", "TASK-1").output
    assert "contexts.backlog" not in cli.run("check", "TASK-1").output


@pytest.fixture
def store(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Store:
    return open_store(repo, monkeypatch)


def check_problems(store: Store, contexts=None, paths=()):
    contexts = store.repo.contexts() if contexts is None else contexts
    return [str(p) for p in check(store.repo, contexts, list(paths))]


@settings(deadline=None)
@given(
    st.data(),
    st.lists(st.booleans(), min_size=4, max_size=4),
    st.lists(st.sampled_from([[], ["TASK-1"], ["TASK-2"], ["TASK-99"]]), min_size=4, max_size=4),
    st.booleans(),
)
def test_check_paths_matches_filtered_full_check(
    repo: RepoDirs, data, broken, dependencies, duplicate
):
    shutil.rmtree(repo.root / "chitty", ignore_errors=True)
    paths = [
        ticket_file(
            repo.root,
            "tasks",
            f"TASK-{i + 1}",
            title=f"Ticket {i + 1}",
            text="Unpaired `" if broken[i] else "Valid.",
            depends_on=dependencies[i],
        )
        for i in range(4)
    ]
    if duplicate:
        paths.append(ticket_file(repo.root, "tasks", "TASK-1", title="Duplicate"))
    selected = data.draw(st.sets(st.sampled_from(paths), min_size=1))
    store = Repo.open(repo.root)
    contexts = store.contexts()
    full = check(store, contexts, [], include_worktree_state=False)
    partial = check(store, contexts, list(selected), include_worktree_state=False)
    assert Counter(partial) == Counter(problem for problem in full if problem.path in selected)


def test_check_paths_parses_markdown_only_for_given_paths(repo: RepoDirs, monkeypatch):
    import chitty.check as check_module

    paths = [ticket_file(repo.root, "tasks", f"TASK-{i}") for i in range(1, 21)]
    store = Repo.open(repo.root)
    original = check_module._markdown_warnings
    calls = []

    def counted(path, task):
        calls.append(path)
        return original(path, task)

    monkeypatch.setattr(check_module, "_markdown_warnings", counted)
    check(store, store.contexts(), [paths[0]], include_worktree_state=False)
    assert calls == [paths[0]]


def test_fix_reports_unresolved_problems_without_writing(store: Store):
    """`fix` reports problems it cannot repair and leaves those files untouched, so a broken file is
    never made worse.
    """
    stored = store.add("Broken")
    stored.path.write_text("nope\n")

    fixed, problems = fix(store.repo, store.repo.contexts(), [])

    assert fixed == []
    assert len(problems) == 1
    assert stored.path.read_text() == "nope\n"


def test_clean_repo(store: Store):
    """A freshly added ticket passes `check`, so new tickets never start out invalid."""
    store.add("One")
    assert check_problems(store) == []


def test_reports_every_problem(store: Store):
    """`check` reports every problem in one pass with its path, so the user fixes them all at once
    instead of one per run.
    """
    good = store.add("Good")
    blocker = ticket_file(store.root, "tasks", "HUMAN-1", title="Blocker")
    store.add("Blocked")
    broken = store.add("Broken")
    broken.path.write_text("nope\n")
    duplicate = store.tasks.directory / "TASK-1--again.md"
    duplicate.write_text(good.path.read_text())
    blocker.unlink()
    (store.tasks.directory / "stray.txt").write_text("")
    problems = "\n".join(check_problems(store))
    assert f"{broken.path}: file must start" in problems
    assert f"{duplicate}: TASK-1 is used by more than one file" in problems
    assert f"{good.path}: TASK-1 is used by more than one file" in problems
    assert f"{duplicate}: filename slug is stale; expected TASK-1--good.md" in problems
    assert "stray.txt: task filename" in problems
    assert len(check_problems(store)) == 5


def test_reports_duplicate_note_references_without_repairing(store: Store):
    """Duplicate note headings are an error `fix` leaves alone, since only a person can tell which
    note a reference means.
    """
    stored = store.add("Duplicate notes")
    reference = "2026-11-01T14:32:05Z peach-fox"
    notes = (
        f"### {reference}\n\nFirst.\n\n### {reference}\n\nSecond.\n\n### {reference}\n\nThird.\n"
    )
    original = stored.path.read_text().replace("## History\n", f"## Notes\n\n{notes}\n## History\n")
    stored.path.write_text(original)

    problems = check(store.repo, store.repo.contexts(), [])

    assert len(problems) == 1
    assert problems[0].severity == "error"
    assert reference in problems[0].message
    fixed, remaining = fix(store.repo, store.repo.contexts(), [])
    assert fixed == []
    assert remaining == problems
    assert stored.path.read_text() == original


def test_fix_refuses_stale_setup_before_repairing(store: Store):
    """`fix` refuses a stale setup before renaming anything, so repairs never run under outdated
    rules.
    """
    stored = store.add("Correct title")
    stale_path = stored.path.with_name("TASK-1--stale.md")
    stored.path.rename(stale_path)
    config = store.root / "chitty.toml"
    config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
    stale_repo = Repo.open(store.root)

    with pytest.raises(ChittyError, match="run `chitty init`"):
        fix(stale_repo, stale_repo.contexts(), [])

    assert stale_path.exists()


def test_reports_and_repairs_stale_filename_slug(store: Store):
    """A filename slug that no longer matches the title is reported, and `fix` renames the file to
    match.
    """
    stored = store.add("Correct title")
    stale_path = stored.path.with_name("TASK-1--stale.md")
    stored.path.rename(stale_path)
    expected_path = stale_path.with_name("TASK-1--correct-title.md")

    assert check_problems(store) == [
        f"{stale_path}: filename slug is stale; expected {expected_path.name}"
    ]

    fixed, problems = fix(store.repo, store.repo.contexts(), [])

    assert problems == []
    assert [problem.message for problem in fixed] == [f"renamed to {expected_path.name}"]
    assert expected_path.exists()


def test_warns_for_indented_line_inside_notes_paragraph(store: Store):
    """An indented line inside a Notes paragraph warns to use a code fence, since formatters would
    reflow pasted output.
    """
    stored = store.add("Indented notes")
    text = stored.path.read_text()
    notes = "Pasted output:\n  Using cached ad detection: true\n"
    stored.path.write_text(text.replace("## History\n", f"## Notes\n\n{notes}\n## History\n"))

    problems = check(store.repo, store.repo.contexts(), [])

    assert [problem.severity for problem in problems] == ["warning"]
    assert [problem.message for problem in problems] == [
        ("Notes has an indented line inside a paragraph; put pasted output in a fenced code block")
    ]


def test_does_not_warn_for_indented_lines_in_other_markdown_constructs(store: Store, subtests):
    """Indented lines in fences, indented code and lists are valid Markdown and raise no warning."""
    cases = {
        "fenced": "```\noutput\n  indented output\n```",
        "indented": "    output\n    indented output",
        "list": "1. output\n   indented output",
    }
    for name, notes in cases.items():
        with subtests.test(name=name):
            stored = store.add(f"{name} notes")
            text = stored.path.read_text()
            stored.path.write_text(
                text.replace("## History\n", f"## Notes\n\n{notes}\n\n## History\n")
            )

            assert check_problems(store) == []


def test_warns_only_for_literal_delimiters_formatters_escape(store: Store):
    """Only a literal `*` warns, not `_` inside words, since only the former would be escaped or
    reformatted by formatters.
    """
    stored = store.add("Literal delimiters")
    stored.path.write_text(
        stored.path.read_text().replace(
            "Describe.",
            "static/photos/*.jpg and snake_case and a * b",
        )
    )

    problems = check(store.repo, store.repo.contexts(), [])

    assert [problem.severity for problem in problems] == ["warning"]
    assert [problem.message for problem in problems] == [
        "Description contains literal '*' Markdown delimiter; use backticks for code"
    ]


def test_escaped_and_unescaped_delimiters(store: Store, subtests):
    """Escaped delimiters pass and each unescaped `*` warns once, so users can keep a literal
    asterisk by escaping it.
    """
    cases = [
        (r"static/photos/\*.jpg", []),
        (r"static/photos/\_x\_.jpg", []),
        ("static/photos/*.jpg", ["*"]),
        (r"a\* and files/*.jpg", ["*"]),
        ("snake_case *a and b_c", ["*"]),
    ]
    stored = store.add("Delimiter cases")
    original = stored.path.read_text()
    for description, expected in cases:
        with subtests.test(description=description):
            stored.path.write_text(original.replace("Describe.", description))
            problems = check(store.repo, store.repo.contexts(), [])
            assert [problem.message for problem in problems] == [
                f"Description contains literal '{delimiter}' Markdown delimiter; "
                "use backticks for code"
                for delimiter in expected
            ]


def test_does_not_warn_for_markdown_constructs(store: Store):
    """Emphasis, links and code spans raise no delimiter warning, so intended Markdown is left
    alone.
    """
    stored = store.add("Markdown constructs")
    stored.path.write_text(
        stored.path.read_text().replace(
            "Describe.", "*emphasis*, [a link](https://example.com), and `static/photos/*.jpg`"
        )
    )

    assert check_problems(store) == []


@given(data=st.data())
def test_code_span_problems_property(data):
    word = st.text(alphabet="abcXYZ012", min_size=1, max_size=10)
    content = st.lists(word, min_size=1, max_size=3).map(" ".join)
    parts = data.draw(
        st.lists(st.one_of(word, content.map(lambda s: f"`{s}`")), min_size=1, max_size=6)
    )
    text = " ".join(parts)
    assert code_span_problems(text) == []

    positions = []
    offset = 0
    for part in parts:
        positions.extend(
            [offset, offset + len(part)]
            if part.startswith("`")
            else range(offset, offset + len(part) + 1)
        )
        offset += len(part) + 1
    position = data.draw(st.sampled_from(positions))
    assert code_span_problems(text[:position] + "`" + text[position:])

    prefix = data.draw(word)
    span = data.draw(content)
    assert code_span_problems(" ".join([*parts, f"{prefix}`{span}`"]))

    paragraphs = data.draw(st.lists(content, min_size=2, max_size=5))
    index = data.draw(st.integers(min_value=0, max_value=len(paragraphs) - 1))
    line = 2 * index + 1
    for broken in (f"{prefix} `", f"{prefix}`{span}`"):
        field = "\n\n".join([*paragraphs[:index], broken, *paragraphs[index + 1 :]])
        problems = code_span_problems(field)
        assert problems
        assert all(problem.endswith(f"on line {line}") for problem in problems)


def test_code_span_problem_in_list_second_paragraph():
    assert code_span_problems("- first paragraph\n\n  second ` paragraph") == [
        "unpaired backtick on line 3"
    ]


def test_errors_for_broken_code_spans(store: Store, subtests):
    cases = [
        ("replace `Use `parent` to group flat IDs.` with the new sentence.", True),
        ("fails with ``chitty run` requires setup to be configured`.", True),
        ("`TaskId`s", False),
        (r"an escaped \` backtick", False),
        ("```\nmispaired ` backtick\n```", False),
        ("    mispaired ` backtick", False),
    ]
    stored = store.add("Code span cases")
    original = stored.path.read_text()
    for description, expected in cases:
        with subtests.test(description=description):
            stored.path.write_text(original.replace("Describe.", description))
            problems = check(store.repo, store.repo.contexts(), [])
            assert len(problems) == int(expected)
            if expected:
                assert problems[0].severity == "error"
                assert problems[0].message.startswith("Description has broken backticks: ")
                assert problems[0].message.endswith("; check the pairs")


def test_archived_broken_code_spans_warn(cli: CliRepo):
    archived = ticket_file(
        cli.root, "tasks/archive", "TASK-1", text="Unpaired ` backtick", status="done"
    )
    repo = Repo.open(cli.root)
    problems = check(repo, repo.contexts(), [])
    assert [(p.path, p.severity) for p in problems] == [(archived, "warning")]
    assert "broken backticks" in problems[0].message
    assert "warning:" in cli.run("check").output

    invalid = ticket_file(cli.root, "tasks/archive", "TASK-2", status="done")
    invalid.write_text("---\ntitle: [invalid\n---\n\n## Description\n\nText.\n")
    problems = check(repo, repo.contexts(), [])
    assert any(p.path == invalid and p.severity == "error" for p in problems)
    cli.run("check", exit_code=1)


def test_fix_leaves_markdown_warnings(store: Store):
    """`fix` does not rewrite text that only has a Markdown warning, since the right fix needs
    judgement.
    """
    stored = store.add("Warning")
    original = stored.path.read_text().replace("Describe.", "static/photos/*.jpg")
    stored.path.write_text(original)

    fixed, problems = fix(store.repo, store.repo.contexts(), [])

    assert fixed == []
    assert [problem.severity for problem in problems] == ["warning"]
    assert stored.path.read_text() == original


def test_fix_canonicalizes_dependency_ids(store: Store):
    """Lower-case dependency IDs are reported and `fix` upper-cases them without adding history, so
    references stay canonical.
    """
    blocker = store.add("Blocker")
    dependent = store.add("Dependent")
    dependent.path.write_text(
        dependent.path.read_text().replace("status", "depends_on: [task-1]\nstatus")
    )

    assert "must be upper-case" in "\n".join(check_problems(store))
    history_before_fix = store.repo.find(dependent.id).task.section("History")
    fixed, problems = fix(store.repo, store.repo.contexts(), [])

    assert problems == []
    assert [problem.message for problem in fixed] == ["rewrote depends_on IDs as upper-case"]
    assert "depends_on:\n  - TASK-1" in dependent.path.read_text()
    assert store.repo.find(dependent.id).task.section("History") == history_before_fix
    assert blocker.id.number == 1


def test_self_dependency(store: Store):
    """A ticket that depends on itself is reported, since it could never become ready."""
    stored = store.add("One")
    stored.path.write_text(
        stored.path.read_text().replace("status", "depends_on: [TASK-1]\nstatus")
    )
    assert check_problems(store) == [f"{stored.path}: depends_on lists the task itself"]


def test_reports_each_dependency_cycle_once(store: Store):
    """A dependency cycle is reported once per ticket in it, naming the whole cycle, so the user
    sees every file to fix.
    """
    first = store.add("First")
    second = store.add("Second")
    third = store.add("Third")
    for stored, dependency in ((first, second.id), (second, third.id), (third, first.id)):
        stored.path.write_text(
            stored.path.read_text().replace("status", f"depends_on: [{dependency}]\nstatus")
        )

    problems = check_problems(store)

    assert len(problems) == 3
    for stored in (first, second, third):
        assert f"{stored.path}: depends_on cycle: TASK-1, TASK-2, TASK-3" in problems


def test_scoped_to_context_and_paths(store: Store):
    """`check` limits itself to given contexts or paths, and a path outside every context is
    reported as such.
    """
    bad_task = store.add("Bad")
    bad_human = ticket_file(store.root, "tasks", "HUMAN-1", title="Bad")
    for path in (bad_task.path, bad_human):
        path.write_text("nope\n")
    assert len(check_problems(store, contexts=[store.tasks])) == 2
    assert len(check_problems(store, paths=[bad_task.path])) == 1
    outside = store.root / "README.md"
    outside.write_text("")
    assert check_problems(store, paths=[outside]) == [
        f"{outside}: not a task file in any chitty context"
    ]
