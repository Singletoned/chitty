import json
import re
import subprocess
import tempfile
import tomllib
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import config as config_module
from chitty import store as store_module
from chitty.cli import cli as command
from chitty.config import (
    AGENT_COMMANDS_COMMENT,
    CHITTY_VERSION,
    INITIAL_CONFIG,
    TICKETS_CONFIG,
    resolve_workflow,
)
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import new_task, parse
from chitty.store import add_runner_workflow, init_repo
from tests import examples
from tests.conftest import CliRepo, RepoDirs
from tests.support import CONFIG
from tests.ticket_strategies import ticket_texts

VERSIONS = st.one_of(
    st.sampled_from(("0.4.2", "0.5.0", "0.5.0.0", "0.5.1", "0.6", "0.10.0")),
    st.lists(st.integers(0, 6), min_size=1, max_size=4).map(
        lambda parts: ".".join(map(str, parts))
    ),
    st.text(
        st.characters(max_codepoint=0xFFFF, exclude_characters="\x7f", exclude_categories=("Cs",))
    ),
)
SECTION_LINES = (
    "format = 1",
    'default_context = "tasks"',
    "autocommit = true",
    "review = true",
    "# a comment",
    '# workflow = "tickets"',
    '# chitty_version = "0.1.0"',
    "",
)


@st.composite
def config_cases(draw):
    version = draw(VERSIONS)
    pyproject = draw(st.booleans())
    extras = draw(st.lists(st.sampled_from(SECTION_LINES), unique=True))
    workflow = draw(st.one_of(st.none(), st.sampled_from(("runner", "tickets"))))
    section_lines = extras + [f"chitty_version = {json.dumps(version)}"]
    if workflow is not None:
        section_lines.append(f"workflow = {json.dumps(workflow)}")
    section_lines = draw(st.permutations(section_lines))
    version_index = section_lines.index(f"chitty_version = {json.dumps(version)}")
    if pyproject:
        prefix = '[project]\nname = "x"\nchitty_version = "9.9.9"\n[tool.chitty]\n'
        suffix = (
            '[tool.other]\nworkflow = "tickets"\nchitty_version = "9.9.9"\n'
            if draw(st.booleans())
            else ""
        )
    else:
        prefix = ""
        suffix = '[contexts.tasks]\nprefix = "TASK"\n'
        if draw(st.booleans()):
            suffix += '[agent_commands]\nworkflow = "pi -p {prompt}"\n'
    text = prefix + "\n".join(section_lines) + "\n" + suffix
    return text, version, pyproject, prefix.count("\n") + version_index, workflow


@settings(max_examples=examples(50))
@given(config_cases(), st.sampled_from(("tickets", "runner")))
def test_set_workflow_changes_only_the_workflow_line(case, target):
    text, _, pyproject, version_index, workflow = case
    lines = text.splitlines(keepends=True)
    replacement = f'workflow = "{target}"\n'
    if workflow is None:
        lines.insert(version_index + 1, replacement)
    else:
        start = text.index("[tool.chitty]") if pyproject else 0
        index = text[:start].count("\n")
        while not lines[index].startswith("workflow = "):
            index += 1
        lines[index] = replacement
    updated = store_module.set_workflow(text, target, pyproject)
    assert updated == "".join(lines)
    data = tomllib.loads(updated)
    assert (data["tool"]["chitty"] if pyproject else data)["workflow"] == target
    assert store_module.set_workflow(updated, target, pyproject) == updated


def prepare_init(cli: CliRepo):
    (cli.root / "chitty.toml").unlink()
    for args in (
        ("init", "-b", "main"),
        ("config", "user.name", "Test"),
        ("config", "user.email", "test@example.com"),
    ):
        subprocess.run(["git", *args], cwd=cli.root, check=True, capture_output=True)


@pytest.mark.parametrize("args", [(), ("--workflow", "tickets")])
def test_init_writes_tickets_config(cli: CliRepo, args: tuple[str, ...]):
    prepare_init(cli)
    cli.run("init", *args)
    config = cli.root / "chitty.toml"
    agents = cli.root / "AGENTS.md"
    assert config.read_text() == (
        'format = 1\nprefix = "TASK"\nproject = "repo"\n'
        f'chitty_version = "{CHITTY_VERSION}"\nworkflow = "tickets"\n'
        'autocommit = false\n\n# autoformat = "taidy format" # run on every written task file\n'
        '# cold_read_command = "pi -p {prompt}" # chitty cold-read runs it\n'
        '\n# "move" keeps completed task files in the archive; "delete" removes them\n'
        'archive = "move"\n'
    )
    assert store_module.managed_guide("tickets").strip() in agents.read_text()
    before = config.read_bytes(), agents.read_bytes()
    cli.run("init", *args)
    assert (config.read_bytes(), agents.read_bytes()) == before


def test_init_writes_commented_plan_commands(cli: CliRepo):
    prepare_init(cli)
    cli.run("init", "--workflow", "runner")
    config = cli.root / "chitty.toml"
    text = config.read_text()
    lines = [
        "[plan_commands]",
        'start = "claude --session-id {session} -p {prompt}"',
        'resume = "claude --resume {session} -p {prompt}"',
        'join = "claude --resume {session}"',
    ]
    for line in lines:
        assert f"# {line}\n" in text
        text = text.replace(f"# {line}\n", f"{line}\n")
    config.write_text(text)
    commands = config_module.load_repo_config(cli.root).plan_commands
    assert commands is not None
    assert commands.model_dump() == {
        "start": "claude --session-id {session} -p {prompt}",
        "resume": "claude --resume {session} -p {prompt}",
        "join": "claude --resume {session}",
    }


def test_init_workflow_new(cli: CliRepo):
    prepare_init(cli)
    cli.run("init", "--workflow", "runner")
    config = cli.root / "chitty.toml"
    initial = INITIAL_CONFIG.format(project=json.dumps("repo"), version=CHITTY_VERSION)
    assert config.read_text() == initial.replace(
        f'chitty_version = "{CHITTY_VERSION}"\n',
        f'chitty_version = "{CHITTY_VERSION}"\nworkflow = "runner"\n',
    )
    assert store_module.managed_guide("runner").strip() in (cli.root / "AGENTS.md").read_text()
    before = config.read_text()
    result = cli.run("init", "--workflow", "tickets")
    assert config.read_text() == before.replace(
        '\nworkflow = "runner"\n', '\nworkflow = "tickets"\n'
    )
    assert "reviews stay off" not in result.stdout
    assert store_module.managed_guide("tickets").strip() in (cli.root / "AGENTS.md").read_text()


@pytest.mark.parametrize("review_false", [False, True])
def test_init_workflow_upgrade(cli: CliRepo, review_false: bool):
    prepare_init(cli)
    config = cli.root / "chitty.toml"
    text = (
        f'format = 1\nprefix = "TASK"\nproject = "repo"\n'
        f'chitty_version = "{CHITTY_VERSION}"\nworkflow = "tickets"\n'
        f"{'review = false' + chr(10) if review_false else ''}"
        'autocommit = false\n\narchive = "move"\n'
    )
    config.write_text(text)
    subprocess.run(["git", "add", "chitty.toml"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "-m", "config"], cwd=cli.root, check=True, capture_output=True)
    result = cli.run("init", "--workflow", "runner")
    expected = text.replace('workflow = "tickets"', 'workflow = "runner"').splitlines()
    expected += list(RUNNER_LINES.values()) + ["[agent_commands]", AGENT_COMMANDS_COMMENT]
    if not review_false:
        expected.append("# review = true")
    assert Counter(line for line in config.read_text().splitlines() if line.strip()) == Counter(
        line for line in expected if line.strip()
    )
    message = f"reviews stay off until review = true is set in {config}"
    assert (message in result.stdout) == review_false
    agents = cli.root / "AGENTS.md"
    assert store_module.managed_guide("runner").strip() in agents.read_text()
    before = config.read_text(), agents.read_text()
    cli.run("init")
    assert (config.read_text(), agents.read_text()) == before


RUNNER_LINES = {
    "setup": '# setup = "make install" # project install command; needed for the runner',
    "check": '# check = "make check" # project check command; needed for the runner',
    "agent_command": (
        '# agent_command = "pi -p {prompt}"'
        " # start one agent session (e.g. claude -p {prompt});"
        " can come from ~/.config/chitty/config.toml"
    ),
    "work_model": (
        '# work_model = "provider/model"'
        " # work model; only for agent_command when no model is given"
    ),
    "review_model": (
        '# review_model = "provider/model"'
        " # review model; only for agent_command when no model is given"
    ),
    "rebase_model": (
        '# rebase_model = "provider/model"'
        " # rebase model; only for agent_command when no model is given"
    ),
}


def upgrade_case(pyproject, workflow, review, states, project, archive, lines=None):
    if lines is None:
        lines = ['chitty_version = "0.7.0"']
        if review:
            lines.append(review)
        for key, state in zip(RUNNER_LINES, states, strict=True):
            if state != "absent":
                lines.append(f'{"# " if state == "commented" else ""}{key} = "x"')
        if project:
            lines.append('project = "p"')
        if archive:
            lines.append('archive = "move"')
    prefix = '[project]\nname = "x"\nreview = true\n[tool.chitty]\n' if pyproject else ""
    suffix = (
        "[tool.other]\nreview = true\n"
        if pyproject
        else (
            '[contexts.tasks]\nprefix = "TASK"\n'
            '[contexts.human]\nprefix = "HUMAN"\nreview = false\n'
        )
    )
    text = prefix + "\n".join(lines) + "\n" + suffix
    return text, pyproject, workflow, review, states, project, archive


@st.composite
def upgrade_cases(draw):
    pyproject = draw(st.booleans())
    workflow = draw(st.sampled_from(("tickets", "runner")))
    review = draw(
        st.sampled_from(("", "review = true", "review = false", "# review = true", "#review=false"))
    )
    states = tuple(draw(st.sampled_from(("absent", "active", "commented"))) for _ in RUNNER_LINES)
    project, archive = draw(st.tuples(st.booleans(), st.booleans()))
    case = upgrade_case(pyproject, workflow, review, states, project, archive)
    text = case[0]
    section = text.split("[tool.chitty]\n", 1)[-1] if pyproject else text
    lines = section.split("[", 1)[0].splitlines()
    return upgrade_case(
        pyproject, workflow, review, states, project, archive, draw(st.permutations(lines))
    )


@pytest.mark.parametrize("workflow", ["runner", "tickets"])
@example(upgrade_case(False, "runner", "", ("absent",) * 6, False, False))
@settings(max_examples=examples(50))
@given(upgrade_cases())
def test_generated_config_has_no_inline_comments(workflow, case):
    text, pyproject, *_ = case
    required = 'format = 1\nautocommit = false\nprefix = "TASK"\n'
    if pyproject:
        text = text.replace("[tool.chitty]\n", "[tool.chitty]\n" + required)
    else:
        text = required + text
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / ("pyproject.toml" if pyproject else "chitty.toml")
        path.write_text(text)
        config = config_module.load_repo_config(root)
        updated = store_module.upgrade_config(text, pyproject, "example", config, workflow=workflow)
    added = Counter(updated.splitlines()) - Counter(text.splitlines())
    for line in added:
        assert line.lstrip().startswith("#") or "#" not in line
    for template in (INITIAL_CONFIG, TICKETS_CONFIG):
        for line in template.splitlines():
            assert line.lstrip().startswith("#") or "#" not in line


def unconfigured_worktree(cli: CliRepo, request: pytest.FixtureRequest):
    (cli.root / "chitty.toml").unlink()

    def git(*args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or cli.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-b", "main")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    git("commit", "--allow-empty", "-m", "base")
    worktree = cli.tmp / "setup"
    git("worktree", "add", "-b", "plan/setup", str(worktree))
    request.addfinalizer(lambda: git("worktree", "remove", "--force", str(worktree)))
    return worktree, git


def test_init_records_nondefault_main_checkout_branch(
    cli: CliRepo, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
):
    """`chitty init` records the main checkout's branch as `main_branch` when it is not
    `main`, so landing targets the right branch.
    """
    worktree, git = unconfigured_worktree(cli, request)
    git("branch", "-m", "integration")
    monkeypatch.chdir(worktree)
    cli.run("init")
    config = tomllib.loads((worktree / "chitty.toml").read_text())
    assert config["main_branch"] == "integration"


def test_init_and_configured_main_refusal(
    cli: CliRepo, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
):
    """`chitty init` sets up and commits from a linked worktree before any config exists,
    but refuses once main has a config, so setup changes are made only on main.
    """
    worktree, git = unconfigured_worktree(cli, request)
    monkeypatch.chdir(worktree)
    cli.run("init")
    assert (worktree / "chitty.toml").is_file()
    assert (worktree / "AGENTS.md").is_file()
    assert (worktree / "CLAUDE.md").is_symlink()
    assert 'main_branch = "plan/setup"' not in (worktree / "chitty.toml").read_text()
    assert git("status", "--porcelain") == ""
    (cli.root / "chitty.toml").write_text(CONFIG)
    git("add", "chitty.toml")
    git("commit", "-m", "configure main")
    other = cli.tmp / "other"
    git("worktree", "add", "-b", "plan/other", str(other))
    request.addfinalizer(lambda: git("worktree", "remove", "--force", str(other)))
    monkeypatch.chdir(other)
    assert "cannot run in linked worktree" in cli.run("init", exit_code=1).output


def test_autocommit_with_commented_header(repo: RepoDirs):
    """A `[tool.chitty]` header with a trailing comment still loads `autocommit`,
    so upgrading a `pyproject.toml` setup keeps its settings.
    """
    (repo.root / "chitty.toml").unlink()
    text = CONFIG.replace("[contexts.", "[tool.chitty.contexts.")
    (repo.root / "pyproject.toml").write_text("[tool.chitty] # settings\n" + text)
    for args in (
        ("init", "-b", "main"),
        ("config", "user.name", "Test"),
        ("config", "user.email", "test@example.com"),
        ("add", "pyproject.toml"),
        ("commit", "-m", "setup"),
    ):
        subprocess.run(["git", *args], cwd=repo.root, check=True, capture_output=True)
    init_repo(repo.root, True, "upgrade", workflow=None)
    assert config_module.load_repo_config(repo.root).autocommit


@example(upgrade_case(False, "tickets", "", ("absent",) * 6, False, False))
@example(upgrade_case(False, "runner", "# review = true", ("absent",) * 6, False, False))
@example(upgrade_case(False, "runner", "", ("absent",) * 6, False, False))
@settings(max_examples=examples(50))
@given(upgrade_cases())
def test_upgrade_adds_only_the_workflow_settings(case):
    """Upgrading adds only the settings that are missing, above the next table, and a
    second run changes nothing, so a person's own config lines are never touched.
    """
    text, pyproject, workflow, review, states, project, archive = case

    def section(value):
        data = tomllib.loads(value)
        return data["tool"]["chitty"] if pyproject else data

    additions = []
    if not project:
        additions.append('project = "p"')
    if not archive:
        additions.append('archive = "move"')
    if workflow == "runner":
        if not review:
            additions.append("# review = true")
        additions.extend(
            line
            for line, state in zip(RUNNER_LINES.values(), states, strict=True)
            if state == "absent"
        )
    position = text.index("[tool.other]") if pyproject else text.index("[contexts.tasks]")
    expected = (
        text[:position] + "\n".join(additions) + "\n\n" + text[position:] if additions else text
    )
    result = store_module._add_missing_settings(
        text, section(text), pyproject, "p", workflow=workflow
    )
    assert result == expected
    assert (
        store_module._add_missing_settings(
            result, section(result), pyproject, "p", workflow=workflow
        )
        == result
    )


def test_missing_pyproject_header_fails_clearly():
    """A `pyproject.toml` without a `[tool.chitty]` header fails with a clear error
    instead of writing settings into the wrong table.
    """
    with pytest.raises(ChittyError, match=r"init needs a \[tool.chitty\] table header"):
        add_runner_workflow("[tool.other]\n", None, True)


@example(('chitty_version = "0.4.2"\n', "0.4.2", False, 0, None))
@example(('chitty_version = "0.5.0"\n', "0.5.0", False, 0, None))
@example(('chitty_version = "0.5.0.0"\n', "0.5.0.0", False, 0, None))
@example(('chitty_version = "0.5.1"\n', "0.5.1", False, 0, None))
@example(('chitty_version = "0.6"\n', "0.6", False, 0, None))
@example(('chitty_version = "0.10.0"\n', "0.10.0", False, 0, None))
@given(config_cases())
def test_section_is_migrated_idempotently(case):
    """Old configs gain `workflow = "runner"` right after `chitty_version`, and only
    when the old version implied it, so the upgrade keeps their behaviour and is idempotent.
    """
    text, version, pyproject, version_index, workflow = case
    should_add = workflow is None and resolve_workflow(None, version) == "runner"
    result = add_runner_workflow(text, version, pyproject)
    if should_add:
        lines = text.splitlines()
        lines.insert(version_index + 1, 'workflow = "runner"')
        assert result.splitlines() == lines
        data = tomllib.loads(result)
        section = data["tool"]["chitty"] if pyproject else data
        assert section["workflow"] == "runner"
    else:
        assert result == text
    assert add_runner_workflow(result, version, pyproject) == result


def test_missing_version_cases():
    """Migration needs `chitty_version` in the file before it can choose a workflow,
    and leaves configs from versions after the change alone.
    """
    with pytest.raises(ChittyError, match="chitty_version"):
        add_runner_workflow("format = 1\n", None, False)
    with pytest.raises(ChittyError, match="chitty_version"):
        add_runner_workflow("format = 1\n", "0.4.2", False)
    assert add_runner_workflow("format = 1\n", "0.6.0", False) == "format = 1\n"


def test_version_at_eof_gets_separating_newline():
    """A `chitty_version` line with no final newline still gets the new `workflow`
    line on a line of its own.
    """
    text = 'chitty_version = "0.4.2"'
    result = add_runner_workflow(text, "0.4.2", False)
    assert result == text + '\nworkflow = "runner"\n'
    assert tomllib.loads(result)["workflow"] == "runner"


def test_delimiter_suffix_in_title():
    """Migrating `parent:` to an `epic:` label works when the title ends in `---`,
    and leaves the body byte-for-byte unchanged.
    """
    text = (
        new_task(
            "TASK-1--hello.md",
            date(2026, 1, 1),
            "Description",
            (),
            {"title": "hello---"},
        )
        .render()
        .replace("created:", "parent: TASK-2\ncreated:")
    )
    result = store_module.parent_to_label(text)
    assert "parent:" not in result
    assert parse(result).frontmatter.labels == ["epic:TASK-2"]
    assert result.partition("\n---\n")[2] == text.partition("\n---\n")[2]


@given(ticket_texts([TaskId("TASK", "1"), TaskId("TASK", "2")]), st.booleans(), st.booleans())
def test_parent_to_label_property(text, already_labelled, has_parent):
    """`parent_to_label` swaps `parent:` for an `epic:` label without duplicating it
    or touching the body, and is idempotent, so any ticket upgrades safely.
    """
    task = parse(text)
    parent = "TASK-2" if has_parent else None
    if parent and already_labelled:
        label = f"epic:{parent}"
        labels = task.frontmatter.labels
        text = task.with_field("labels", [*labels, label]).render()
        task = parse(text)
    if parent:
        text = text.replace("created:", f"parent: {parent}\ncreated:", 1)
    result = store_module.parent_to_label(text)
    if parent is None:
        assert result == text
    else:
        migrated = parse(result)
        expected = list(task.frontmatter.labels)
        if f"epic:{parent}" not in expected:
            expected.append(f"epic:{parent}")
        assert migrated.frontmatter.labels == expected
        assert "parent:" not in result.split("---\n", 2)[1]
        assert result.split("---\n", 2)[2] == text.split("---\n", 2)[2]
    assert store_module.parent_to_label(result) == result


def run_git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


@dataclass
class PlanningRepo:
    root: Path
    planning: Path
    todo: Path
    archived: Path

    def git(self, *args: str) -> str:
        return run_git(self.root, *args)

    def commit_version(self, version: str) -> None:
        config = self.root / "chitty.toml"
        config.write_text(CONFIG.replace(config_module.CHITTY_VERSION, version))
        self.git("add", ".")
        self.git("commit", "-m", "initial setup")


def planning_ticket(root: Path, context: str, name: str, status: str, owner: str | None) -> Path:
    path = root / "chitty" / context / name
    path.parent.mkdir(parents=True, exist_ok=True)
    task = new_task(name, date(2026, 1, 1), "Description", (), {"status": status, "owner": owner})
    path.write_text(task.render())
    return path


@pytest.fixture
def shared(repo: RepoDirs) -> PlanningRepo:
    root = repo.root
    run_git(root, "init", "-b", "main")
    run_git(root, "config", "user.name", "Test")
    run_git(root, "config", "user.email", "test@example.com")
    return PlanningRepo(
        root,
        planning_ticket(root, "tasks", "TASK-1--planning.md", "planning", "planner"),
        planning_ticket(root, "human", "HUMAN-1--todo.md", "todo", None),
        planning_ticket(root, "tasks/archive", "TASK-2--archived.md", "planning", "planner"),
    )


def test_old_setup_migrates_active_planning_and_commits_it(shared: PlanningRepo):
    """Upgrading moves active `planning` tickets to `to-plan` and preserves archived status."""
    shared.commit_version("0.7.1")
    archived = shared.archived.read_bytes()
    written = init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    task = parse(shared.planning.read_text())
    assert task.frontmatter.status == "to-plan"
    assert task.frontmatter.owner is None
    assert re.search(r"chitty planning → to-plan", task.section("History") or "")
    moved = shared.root / "chitty/tasks" / shared.todo.name
    assert parse(moved.read_text()).frontmatter.owner == "human"
    assert shared.archived.read_bytes() == archived
    assert shared.planning in written
    assert str(shared.planning.relative_to(shared.root)) in shared.git("log", "-1", "--name-only")


def test_second_upgrade_changes_nothing(shared: PlanningRepo):
    """A second upgrade writes and commits nothing, so `chitty init` is safe to re-run."""
    shared.commit_version("0.7.1")
    init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    before = shared.planning.read_bytes(), shared.git("rev-parse", "HEAD")
    assert init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None) == []
    assert (shared.planning.read_bytes(), shared.git("rev-parse", "HEAD")) == before


def test_legacy_parent_is_rejected_then_migrated(shared: PlanningRepo):
    """A ticket with the old `parent:` field fails to parse with a hint to run
    `chitty init`, which then migrates it.
    """
    shared.planning.write_text(
        shared.planning.read_text().replace("created:", "parent: TASK-1\ncreated:")
    )
    with pytest.raises(
        ChittyError,
        match=r"parent was replaced by epic:<ID> labels; on the main branch run `chitty init`",
    ):
        parse(shared.planning.read_text())
    shared.commit_version(config_module.CHITTY_VERSION)
    init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    assert parse(shared.planning.read_text()).frontmatter.labels == ["owner:planner", "epic:TASK-1"]


def test_current_version_migrates_parents_in_active_and_archive(shared: PlanningRepo):
    """`chitty init` migrates `parent:` in active and archived tickets even at the
    current version, so no old ticket is left unreadable.
    """
    for path in (shared.planning, shared.archived):
        path.write_text(path.read_text().replace("created:", "parent: TASK-1\ncreated:"))
    shared.commit_version(config_module.CHITTY_VERSION)
    written = init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    for path in (shared.planning, shared.archived):
        task = parse(path.read_text())
        assert "parent:" not in path.read_text()
        assert task.frontmatter.labels == ["owner:planner", "epic:TASK-1"]
        assert path in written
    moved = shared.root / "chitty/tasks" / shared.todo.name
    assert parse(moved.read_text()).frontmatter.owner == "human"


def test_failed_upgrade_restores_before_both_migrations(shared: PlanningRepo):
    """A failed upgrade commit restores ticket files, so a half-done migration is
    never left on disk.
    """
    shared.planning.write_text(
        shared.planning.read_text().replace("created:", "parent: TASK-1\ncreated:")
    )
    shared.commit_version("0.7.1")
    before = shared.planning.read_bytes()
    with (
        mock.patch.object(store_module.git, "commit", side_effect=RuntimeError("failed")),
        pytest.raises(RuntimeError, match="failed"),
    ):
        init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    assert shared.planning.read_bytes() == before


def test_current_version_does_not_migrate(shared: PlanningRepo):
    """A repo already at the current version keeps its `planning` tickets as they are."""
    shared.commit_version(config_module.CHITTY_VERSION)
    before = shared.planning.read_bytes()
    init_repo(shared.root, False, "chitty: upgrade repository setup", workflow=None)
    assert shared.planning.read_bytes() == before


@dataclass
class UpgradeRepo:
    root: Path

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def output(self, *args: str) -> str:
        return run_git(self.root, *args).strip()

    def invoke(self, *args: str):
        with (
            mock.patch.object(store_module, "CHITTY_VERSION", "0.5.1"),
            mock.patch.object(config_module, "CHITTY_VERSION", "0.5.1"),
        ):
            return CliRunner().invoke(command, list(args), catch_exceptions=False)

    def setup_init(self) -> None:
        self.invoke("init")
        self.git("add", ".")
        self.git("commit", "--allow-empty", "-m", "initial setup")


@pytest.fixture
def upgrade(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> UpgradeRepo:
    text = CONFIG.replace('workflow = "runner"\n', "")
    text = text.replace("autocommit = false", "autocommit = true")
    text = text.replace(
        'chitty_version = "' + config_module.CHITTY_VERSION + '"', 'chitty_version = "0.4.2"'
    )
    (repo.root / "chitty.toml").write_text(text)
    result = UpgradeRepo(repo.root)
    result.git("init", "-b", "main")
    result.git("config", "user.name", "Test")
    result.git("config", "user.email", "test@example.com")
    result.git("add", "chitty.toml")
    result.git("commit", "-m", "init")
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "tester")
    return result


def test_init_migration_is_stable(upgrade: UpgradeRepo):
    """Upgrading an old config adds the runner workflow and commented settings, and a
    second `chitty init` changes nothing.
    """
    upgrade.invoke("init")
    config = upgrade.root / "chitty.toml"
    agents = upgrade.root / "AGENTS.md"
    text = config.read_text()
    assert 'workflow = "runner"' in text
    for line in (
        "# review = true",
        "# setup",
        "# work_model",
        "# review_model",
        "# rebase_model",
    ):
        assert line in text
    assert text.rstrip().endswith(f"[agent_commands]\n{AGENT_COMMANDS_COMMENT}")
    assert "review" not in tomllib.loads(text)
    before = config.read_bytes(), agents.read_bytes()
    upgrade.invoke("init")
    assert (config.read_bytes(), agents.read_bytes()) == before
    assert "chitty guide work" in agents.read_text()


def assert_tickets_upgrade(upgrade: UpgradeRepo, explicit: bool) -> None:
    config = upgrade.root / "chitty.toml"
    text = config.read_text()
    if explicit:
        text = text.replace(
            'chitty_version = "0.4.2"', 'chitty_version = "0.4.2"\nworkflow = "tickets"'
        )
    else:
        text = text.replace('chitty_version = "0.4.2"', 'chitty_version = "0.5.1"')
    config.write_text(text)
    upgrade.git("add", "chitty.toml")
    upgrade.git("commit", "-m", "set workflow")
    upgrade.invoke("init")
    result = config.read_text()
    original_top = text.split("[", 1)[0].replace(
        'chitty_version = "0.4.2"', 'chitty_version = "0.5.1"'
    )
    expected_top = (
        original_top.replace(
            'default_context = "tasks"\n',
            'prefix = "TASK"\ndefault_context = "tasks"\n',
        )
        .replace(
            'default_context = "tasks"\n',
            f'default_context = "tasks"\nproject = "{upgrade.root.name}"\n',
        )
        .replace('check = "true"', '\ncheck = "true"')
        + 'archive = "move"\n\n'
    )
    assert result.split("[", 1)[0].rstrip() == expected_top.rstrip()
    assert "[agent_commands]" not in result
    upgrade.invoke("init")
    assert config.read_text() == result


def test_tickets_upgrade_from_version(upgrade: UpgradeRepo):
    """A `tickets` repo identified by its version upgrades without runner settings."""
    assert_tickets_upgrade(upgrade, False)


def test_tickets_upgrade_explicit(upgrade: UpgradeRepo):
    """A repo with explicit `workflow = "tickets"` upgrades without runner settings."""
    assert_tickets_upgrade(upgrade, True)


def test_init_autocommits_restored_guide(upgrade: UpgradeRepo):
    """With autocommit, `chitty init` restores an edited guide block and commits it,
    so the repo is left clean.
    """
    upgrade.setup_init()
    agents = upgrade.root / "AGENTS.md"
    original = agents.read_text()
    agents.write_text(original.replace("## Chitty", "## Changed"))
    upgrade.git("add", "AGENTS.md")
    upgrade.git("commit", "-m", "edit guide")
    result = upgrade.invoke("init")
    assert result.exit_code == 0, result.output
    assert agents.read_text() == original
    assert upgrade.output("status", "--porcelain") == ""
    assert upgrade.output("log", "-1", "--format=%s") == "chitty: upgrade repository setup"


def test_init_refuses_dirty_setup_without_writing(upgrade: UpgradeRepo):
    """`chitty init` refuses uncommitted setup-file edits and writes nothing,
    so the person's changes are never overwritten or swept into its commit.
    """
    upgrade.setup_init()
    config = upgrade.root / "chitty.toml"
    config.write_text(config.read_text() + "\n# personal edit\n")
    agents = upgrade.root / "AGENTS.md"
    agents.write_text(agents.read_text().replace("## Chitty", "## Changed"))
    before = config.read_bytes(), agents.read_bytes(), upgrade.output("rev-parse", "HEAD")
    result = upgrade.invoke("init")
    assert result.exit_code != 0
    assert "repository setup files have uncommitted changes" in result.output
    assert (
        config.read_bytes(),
        agents.read_bytes(),
        upgrade.output("rev-parse", "HEAD"),
    ) == before


def test_init_no_change_makes_no_commit(upgrade: UpgradeRepo):
    """`chitty init` with nothing to change makes no empty commit."""
    upgrade.setup_init()
    before = upgrade.output("rev-parse", "HEAD")
    assert upgrade.invoke("init").exit_code == 0
    assert upgrade.output("rev-parse", "HEAD") == before


def test_init_without_autocommit_leaves_changes(upgrade: UpgradeRepo):
    """With autocommit off, `chitty init` writes its changes but leaves committing
    to the person.
    """
    upgrade.setup_init()
    config = upgrade.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
    upgrade.git("add", "chitty.toml")
    upgrade.git("commit", "-m", "disable autocommit")
    agents = upgrade.root / "AGENTS.md"
    agents.write_text(agents.read_text().replace("## Chitty", "## Changed"))
    upgrade.git("add", "AGENTS.md")
    upgrade.git("commit", "-m", "edit guide")
    before = upgrade.output("rev-parse", "HEAD")
    assert upgrade.invoke("init").exit_code == 0
    assert upgrade.output("rev-parse", "HEAD") == before
    assert "AGENTS.md" in upgrade.output("status", "--porcelain")


def test_autocommit_upgrade_precedes_add(upgrade: UpgradeRepo):
    """The first command in an outdated repo commits the setup upgrade before its own
    change, so the two never share a commit.
    """
    upgrade.invoke("add", "-s", "todo", "First", "--description", "x")
    commit = upgrade.output("show", "HEAD~1:chitty.toml")
    subject = upgrade.output("show", "-s", "--format=%s", "HEAD~1")
    assert subject == "chitty: upgrade repository setup"
    assert 'workflow = "runner"' in commit


@pytest.mark.parametrize("args", [(), ("--workflow", "runner")])
def test_init_writes_commented_cold_read_command(cli: CliRepo, args: tuple[str, ...]):
    prepare_init(cli)
    cli.run("init", *args)
    config = cli.root / "chitty.toml"
    lines = config.read_text().splitlines()
    commented = [line for line in lines if line.startswith("# cold_read_command = ")]
    assert len(commented) == 1
    config.write_text("\n".join(line[2:] if line in commented else line for line in lines) + "\n")
    cold_read = config_module.load_repo_config(cli.root).cold_read_command
    assert cold_read is not None
    assert "{prompt}" in cold_read
