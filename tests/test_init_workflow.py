import json
import os
import subprocess
import tomllib
from datetime import date
from pathlib import Path
from unittest import mock

from click.testing import CliRunner
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import config as config_module
from chitty import store as store_module
from chitty.cli import cli
from chitty.config import resolve_workflow
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import new_task, parse
from chitty.store import add_runner_workflow, init_repo
from tests import examples
from tests.support import CONFIG, RepoTestCase
from tests.test_cli import CliTestCase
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


RUNNER_LINES = {
    "setup": '# setup = "make install" # run before the agent starts in a ticket worktree',
    "check": '# check = "make check" # validate the ticket worktree before the agent starts',
    "agent_command": '# agent_command = "pi -p {prompt}"',
    "work_model": '# work_model = "provider/model" # default for work sessions',
    "review_model": '# review_model = "provider/model" # default for review sessions',
    "rebase_model": '# rebase_model = "provider/model" # default for rebase sessions',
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


def unconfigured_worktree(case):
    (case.root / "chitty.toml").unlink()

    def git(*args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or case.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-b", "main")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    git("commit", "--allow-empty", "-m", "base")
    worktree = case.tmp / "setup"
    git("worktree", "add", "-b", "plan/setup", str(worktree))
    case.addCleanup(git, "worktree", "remove", "--force", str(worktree))
    return worktree, git


class TestFirstTimeWorktreeInit(CliTestCase):
    def test_init_records_nondefault_main_checkout_branch(self):
        worktree, git = unconfigured_worktree(self)
        git("branch", "-m", "integration")
        os.chdir(worktree)
        self.run_cli("init")
        config = tomllib.loads((worktree / "chitty.toml").read_text())
        self.assertEqual(config["main_branch"], "integration")

    def test_init_and_configured_main_refusal(self):
        worktree, git = unconfigured_worktree(self)
        os.chdir(worktree)
        self.run_cli("init")
        self.assertTrue((worktree / "chitty.toml").is_file())
        self.assertTrue((worktree / "AGENTS.md").is_file())
        self.assertTrue((worktree / "CLAUDE.md").is_symlink())
        self.assertNotIn('main_branch = "plan/setup"', (worktree / "chitty.toml").read_text())
        self.assertEqual(git("status", "--porcelain"), "")
        (self.root / "chitty.toml").write_text(CONFIG)
        git("add", "chitty.toml")
        git("commit", "-m", "configure main")
        other = self.tmp / "other"
        git("worktree", "add", "-b", "plan/other", str(other))
        self.addCleanup(git, "worktree", "remove", "--force", str(other))
        os.chdir(other)
        self.assertIn("cannot run in linked worktree", self.run_cli("init", exit_code=1).output)


class TestCommentedChittyHeader(RepoTestCase):
    def test_autocommit_with_commented_header(self):
        (self.root / "chitty.toml").unlink()
        text = CONFIG.replace("[contexts.", "[tool.chitty.contexts.")
        (self.root / "pyproject.toml").write_text("[tool.chitty] # settings\n" + text)
        for args in (
            ("init", "-b", "main"),
            ("config", "user.name", "Test"),
            ("config", "user.email", "test@example.com"),
            ("add", "pyproject.toml"),
            ("commit", "-m", "setup"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        init_repo(self.root, True, "upgrade")
        self.assertTrue(config_module.load_repo_config(self.root).autocommit)


class TestUpgradeSettings(RepoTestCase):
    @example(upgrade_case(False, "tickets", "", ("absent",) * 6, False, False))
    @example(upgrade_case(False, "runner", "# review = true", ("absent",) * 6, False, False))
    @example(upgrade_case(False, "runner", "", ("absent",) * 6, False, False))
    @settings(max_examples=examples(50))
    @given(upgrade_cases())
    def test_upgrade_adds_only_the_workflow_settings(self, case):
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
        self.assertEqual(result, expected)
        self.assertEqual(
            store_module._add_missing_settings(
                result, section(result), pyproject, "p", workflow=workflow
            ),
            result,
        )


class TestAddRunnerWorkflow(RepoTestCase):
    def test_missing_pyproject_header_fails_clearly(self):
        with self.assertRaisesRegex(ChittyError, r"init needs a \[tool.chitty\] table header"):
            add_runner_workflow("[tool.other]\n", None, True)

    @example(('chitty_version = "0.4.2"\n', "0.4.2", False, 0, None))
    @example(('chitty_version = "0.5.0"\n', "0.5.0", False, 0, None))
    @example(('chitty_version = "0.5.0.0"\n', "0.5.0.0", False, 0, None))
    @example(('chitty_version = "0.5.1"\n', "0.5.1", False, 0, None))
    @example(('chitty_version = "0.6"\n', "0.6", False, 0, None))
    @example(('chitty_version = "0.10.0"\n', "0.10.0", False, 0, None))
    @given(config_cases())
    def test_section_is_migrated_idempotently(self, case):
        text, version, pyproject, version_index, workflow = case
        should_add = workflow is None and resolve_workflow(None, version) == "runner"
        result = add_runner_workflow(text, version, pyproject)
        if should_add:
            lines = text.splitlines()
            lines.insert(version_index + 1, 'workflow = "runner"')
            self.assertEqual(result.splitlines(), lines)
            data = tomllib.loads(result)
            section = data["tool"]["chitty"] if pyproject else data
            self.assertEqual(section["workflow"], "runner")
        else:
            self.assertEqual(result, text)
        self.assertEqual(add_runner_workflow(result, version, pyproject), result)

    def test_missing_version_cases(self):
        with self.assertRaisesRegex(ChittyError, "chitty_version"):
            add_runner_workflow("format = 1\n", None, False)
        with self.assertRaisesRegex(ChittyError, "chitty_version"):
            add_runner_workflow("format = 1\n", "0.4.2", False)
        self.assertEqual(add_runner_workflow("format = 1\n", "0.6.0", False), "format = 1\n")

    def test_version_at_eof_gets_separating_newline(self):
        text = 'chitty_version = "0.4.2"'
        result = add_runner_workflow(text, "0.4.2", False)
        self.assertEqual(result, text + '\nworkflow = "runner"\n')
        self.assertEqual(tomllib.loads(result)["workflow"], "runner")


class TestParentMigration(RepoTestCase):
    def test_delimiter_suffix_in_title(self):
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
        self.assertNotIn("parent:", result)
        self.assertEqual(parse(result).frontmatter.labels, ["epic:TASK-2"])
        self.assertEqual(result.partition("\n---\n")[2], text.partition("\n---\n")[2])

    @given(ticket_texts([TaskId("TASK", "1"), TaskId("TASK", "2")]), st.booleans(), st.booleans())
    def test_parent_to_label_property(self, text, already_labelled, has_parent):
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
            self.assertEqual(result, text)
        else:
            migrated = parse(result)
            expected = list(task.frontmatter.labels)
            if f"epic:{parent}" not in expected:
                expected.append(f"epic:{parent}")
            self.assertEqual(migrated.frontmatter.labels, expected)
            self.assertNotIn("parent:", result.split("---\n", 2)[1])
            self.assertEqual(result.split("---\n", 2)[2], text.split("---\n", 2)[2])
        self.assertEqual(store_module.parent_to_label(result), result)


class TestSharedPlanningUpgrade(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.planning = self.ticket("tasks", "TASK-1--planning.md", "planning", "planner")
        self.todo = self.ticket("human", "HUMAN-1--todo.md", "todo", None)
        self.archived = self.ticket("tasks/archive", "TASK-2--archived.md", "planning", "planner")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def ticket(self, context, name, status, owner):
        path = self.root / "chitty" / context / name
        path.parent.mkdir(parents=True, exist_ok=True)
        task = new_task(
            name, date(2026, 1, 1), "Description", (), {"status": status, "owner": owner}
        )
        path.write_text(task.render())
        return path

    def commit_version(self, version):
        config = self.root / "chitty.toml"
        config.write_text(CONFIG.replace(config_module.CHITTY_VERSION, version))
        self.git("add", ".")
        self.git("commit", "-m", "initial setup")

    def test_old_setup_migrates_active_planning_and_commits_it(self):
        self.commit_version("0.7.1")
        untouched = self.todo.read_bytes(), self.archived.read_bytes()
        written = init_repo(self.root, False, "chitty: upgrade repository setup")
        task = parse(self.planning.read_text())
        self.assertEqual(task.frontmatter.status, "to-plan")
        self.assertIsNone(task.frontmatter.owner)
        self.assertRegex(task.section("History") or "", r"chitty planning → to-plan")
        self.assertEqual((self.todo.read_bytes(), self.archived.read_bytes()), untouched)
        self.assertIn(self.planning, written)
        self.assertIn(
            str(self.planning.relative_to(self.root)), self.git("log", "-1", "--name-only")
        )

    def test_second_upgrade_changes_nothing(self):
        self.commit_version("0.7.1")
        init_repo(self.root, False, "chitty: upgrade repository setup")
        before = self.planning.read_bytes(), self.git("rev-parse", "HEAD")
        self.assertEqual(init_repo(self.root, False, "chitty: upgrade repository setup"), [])
        self.assertEqual((self.planning.read_bytes(), self.git("rev-parse", "HEAD")), before)

    def test_legacy_parent_is_rejected_then_migrated(self):
        self.planning.write_text(
            self.planning.read_text().replace("created:", "parent: TASK-1\ncreated:")
        )
        with self.assertRaisesRegex(
            ChittyError, r"parent was replaced by epic:<ID> labels; run `chitty init`"
        ):
            parse(self.planning.read_text())
        self.commit_version(config_module.CHITTY_VERSION)
        init_repo(self.root, False, "chitty: upgrade repository setup")
        self.assertEqual(parse(self.planning.read_text()).frontmatter.labels, ["epic:TASK-1"])

    def test_current_version_migrates_parents_in_active_and_archive(self):
        for path in (self.planning, self.archived):
            path.write_text(path.read_text().replace("created:", "parent: TASK-1\ncreated:"))
        self.commit_version(config_module.CHITTY_VERSION)
        untouched = self.todo.read_bytes()
        written = init_repo(self.root, False, "chitty: upgrade repository setup")
        for path in (self.planning, self.archived):
            task = parse(path.read_text())
            self.assertNotIn("parent:", path.read_text())
            self.assertEqual(task.frontmatter.labels, ["epic:TASK-1"])
            self.assertIn(path, written)
        self.assertEqual(self.todo.read_bytes(), untouched)

    def test_failed_upgrade_restores_before_both_migrations(self):
        self.planning.write_text(
            self.planning.read_text().replace("created:", "parent: TASK-1\ncreated:")
        )
        self.commit_version("0.7.1")
        before = self.planning.read_bytes()
        with (
            mock.patch.object(store_module.git, "commit", side_effect=RuntimeError("failed")),
            self.assertRaisesRegex(RuntimeError, "failed"),
        ):
            init_repo(self.root, False, "chitty: upgrade repository setup")
        self.assertEqual(self.planning.read_bytes(), before)

    def test_current_version_does_not_migrate(self):
        self.commit_version(config_module.CHITTY_VERSION)
        before = self.planning.read_bytes()
        init_repo(self.root, False, "chitty: upgrade repository setup")
        self.assertEqual(self.planning.read_bytes(), before)


class TestUpgradeWorkflow(RepoTestCase):
    def setUp(self):
        super().setUp()
        text = CONFIG.replace('workflow = "runner"\n', "")
        text = text.replace("autocommit = false", "autocommit = true")
        text = text.replace(
            'chitty_version = "' + config_module.CHITTY_VERSION + '"', 'chitty_version = "0.4.2"'
        )
        (self.root / "chitty.toml").write_text(text)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.git("add", "chitty.toml")
        self.git("commit", "-m", "init")
        self.old_cwd = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, self.old_cwd)
        self.actor = mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"})
        self.actor.start()
        self.addCleanup(self.actor.stop)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def invoke(self, *args):
        with (
            mock.patch.object(store_module, "CHITTY_VERSION", "0.5.1"),
            mock.patch.object(config_module, "CHITTY_VERSION", "0.5.1"),
        ):
            return CliRunner().invoke(cli, list(args), catch_exceptions=False)

    def test_init_migration_is_stable(self):
        self.invoke("init")
        config = self.root / "chitty.toml"
        agents = self.root / "AGENTS.md"
        text = config.read_text()
        self.assertIn('workflow = "runner"', text)
        for line in (
            "# review = true",
            "# setup",
            "# work_model",
            "# review_model",
            "# rebase_model",
        ):
            self.assertIn(line, text)
        self.assertTrue(text.rstrip().endswith("[agent_commands]"))
        self.assertNotIn("review", tomllib.loads(text))
        before = config.read_bytes(), agents.read_bytes()
        self.invoke("init")
        self.assertEqual((config.read_bytes(), agents.read_bytes()), before)
        self.assertIn("chitty guide work", agents.read_text())

    def assert_tickets_upgrade(self, explicit):
        config = self.root / "chitty.toml"
        text = config.read_text()
        if explicit:
            text = text.replace(
                'chitty_version = "0.4.2"', 'chitty_version = "0.4.2"\nworkflow = "tickets"'
            )
        else:
            text = text.replace('chitty_version = "0.4.2"', 'chitty_version = "0.5.1"')
        config.write_text(text)
        self.git("add", "chitty.toml")
        self.git("commit", "-m", "set workflow")
        self.invoke("init")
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
                f'default_context = "tasks"\nproject = "{self.root.name}"\n',
            )
            .replace('check = "true"', '\ncheck = "true"')
            + 'archive = "move"\n\n'
        )
        self.assertEqual(result.split("[", 1)[0], expected_top)
        self.assertNotIn("[agent_commands]", result)
        self.invoke("init")
        self.assertEqual(config.read_text(), result)

    def test_tickets_upgrade_from_version(self):
        self.assert_tickets_upgrade(False)

    def test_tickets_upgrade_explicit(self):
        self.assert_tickets_upgrade(True)

    def setup_init(self):
        self.invoke("init")
        self.git("add", ".")
        self.git("commit", "--allow-empty", "-m", "initial setup")

    def output(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def test_init_autocommits_restored_guide(self):
        self.setup_init()
        agents = self.root / "AGENTS.md"
        original = agents.read_text()
        agents.write_text(original.replace("## Chitty", "## Changed"))
        self.git("add", "AGENTS.md")
        self.git("commit", "-m", "edit guide")
        result = self.invoke("init")
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(agents.read_text(), original)
        self.assertEqual(self.output("status", "--porcelain"), "")
        self.assertEqual(
            self.output("log", "-1", "--format=%s"), "chitty: upgrade repository setup"
        )

    def test_init_refuses_dirty_setup_without_writing(self):
        self.setup_init()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + "\n# personal edit\n")
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text().replace("## Chitty", "## Changed"))
        before = config.read_bytes(), agents.read_bytes(), self.output("rev-parse", "HEAD")
        result = self.invoke("init")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("repository setup files have uncommitted changes", result.output)
        self.assertEqual(
            (config.read_bytes(), agents.read_bytes(), self.output("rev-parse", "HEAD")), before
        )

    def test_init_no_change_makes_no_commit(self):
        self.setup_init()
        before = self.output("rev-parse", "HEAD")
        self.assertEqual(self.invoke("init").exit_code, 0)
        self.assertEqual(self.output("rev-parse", "HEAD"), before)

    def test_init_without_autocommit_leaves_changes(self):
        self.setup_init()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
        self.git("add", "chitty.toml")
        self.git("commit", "-m", "disable autocommit")
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text().replace("## Chitty", "## Changed"))
        self.git("add", "AGENTS.md")
        self.git("commit", "-m", "edit guide")
        before = self.output("rev-parse", "HEAD")
        self.assertEqual(self.invoke("init").exit_code, 0)
        self.assertEqual(self.output("rev-parse", "HEAD"), before)
        self.assertIn("AGENTS.md", self.output("status", "--porcelain"))

    def test_autocommit_upgrade_precedes_add(self):
        self.invoke("add", "First", "--description", "x")
        commit = subprocess.run(
            ["git", "show", "HEAD~1:chitty.toml"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        subject = subprocess.run(
            ["git", "show", "-s", "--format=%s", "HEAD~1"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        self.assertEqual(subject, "chitty: upgrade repository setup")
        self.assertIn('workflow = "runner"', commit)
