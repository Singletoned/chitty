import os
import stat
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.config import INITIAL_CONFIG
from chitty.errors import ChittyError
from chitty.run import _model_arguments
from chitty.store import Repo
from tests.conftest import CliRepo


class RunModelDefaultsRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def add(self, title, *, status="todo"):
        return self.json("add", title, "-d", "Description.", "-s", status)["id"]

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake-agent default {mode} {id}"\n'
                'work_model = "work-model"\nreview_model = "review-model"\n'
                'rebase_model = "rebase-model"\n\n'
                '[agent_commands]\nchosen = "fake-agent chosen {mode} {id}"\n'
                'pinned = "fake-agent pinned {mode} {id} --model pinned-model"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        fake = self.root / "bin" / "fake-agent"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import subprocess, sys\n"
            "from pathlib import Path\n"
            "Path('invocation').write_text(' '.join(sys.argv[1:]))\n"
            "id = next(arg for arg in sys.argv if arg.startswith('TASK-'))\n"
            "path = next(Path('chitty/tasks').glob(f'{id}--*.md'))\n"
            "text = path.read_text().replace('status: doing', 'status: blocked')"
            ".replace('status: review', 'status: blocked')\n"
            "path.write_text(text)\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        self.add_cleanup(os.environ.__setitem__, "PATH", old_path)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

    def run_ticket(self, *, status="todo", agent=None, arguments=(), unqualified=False):
        ticket = self.add("Model ticket", status=status)
        if status == "review":
            self.git(
                "worktree",
                "add",
                "--quiet",
                "-b",
                f"task-{ticket.split('-')[1]}",
                str(self.root / f".worktrees/task-{ticket.split('-')[1]}"),
            )
        command = ["run"] if unqualified else ["run", "--ticket", ticket]
        if agent:
            command.extend(["--agent", agent])
        if arguments:
            command.extend(["--", *arguments])
        self.run(*command)
        return (self.root / f".worktrees/task-{ticket.split('-')[1]}/invocation").read_text()


@pytest.fixture
def models(cli: CliRepo):
    case = RunModelDefaultsRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_unqualified_work_and_review_select_independent_models(
    models: RunModelDefaultsRepo,
):
    """Defaults apply to the top-level command, not a selected named agent."""
    assert models.run_ticket(unqualified=True) == "default work TASK-1 --model work-model"
    assert (
        models.run_ticket(status="review", unqualified=True)
        == "default review TASK-2 --model review-model"
    )
    assert (
        models.run_ticket(status="review", agent="chosen", unqualified=True)
        == "chosen review TASK-3"
    )


def test_forwarded_and_command_models_suppress_defaults(models: RunModelDefaultsRepo):
    """A `--model` forwarded after `--` or written in the agent command replaces the default model,
    so the agent never gets two conflicting defaults.
    """
    assert (
        models.run_ticket(agent="chosen", arguments=("--model", "manual"))
        == "chosen work TASK-1 --model manual"
    )
    assert models.run_ticket(arguments=("--model=other",)) == "default work TASK-2 --model=other"
    assert models.run_ticket(agent="pinned") == "pinned work TASK-3 --model pinned-model"
    assert (
        models.run_ticket(agent="pinned", arguments=("--model", "manual"))
        == "pinned work TASK-4 --model pinned-model --model manual"
    )


def test_unset_defaults_leave_agent_arguments_unchanged(models: RunModelDefaultsRepo):
    """With no model defaults set, the agent command runs exactly as configured."""
    config = models.root / "chitty.toml"
    config.write_text(
        "\n".join(
            line
            for line in config.read_text().splitlines()
            if not line.startswith(("work_model =", "review_model ="))
        )
        + "\n"
    )
    models.git("add", "chitty.toml")
    models.git("commit", "--quiet", "-m", "no model defaults")
    assert models.run_ticket() == "default work TASK-1"


def test_initial_template_places_models_before_tables():
    """The initial config lists the model settings before `[agent_commands]`, so uncommenting them
    does not put them in the wrong TOML table.
    """
    assert INITIAL_CONFIG.index("# work_model =") < INITIAL_CONFIG.index("[agent_commands]")
    assert INITIAL_CONFIG.index("# review_model =") < INITIAL_CONFIG.index("[agent_commands]")
    assert INITIAL_CONFIG.index("# review_model =") < INITIAL_CONFIG.index("# rebase_model =")


def test_pyproject_models_and_init_comments_use_chitty_table(
    models: RunModelDefaultsRepo,
):
    """In `pyproject.toml`, `chitty init` puts the model comments inside `[tool.chitty]` once, so
    uncommenting them configures Chitty and not another tool.
    """
    (models.root / "chitty.toml").unlink()
    config = models.root / "pyproject.toml"
    config.write_text(
        "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\n"
        "autocommit = true\nsetup = 'true'\nreview = true\n"
        "\n[tool.other]\nwork_model = 'not-chitty'\nvalue = true\n"
        "\n[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
    )
    models.git("add", "-A")
    models.git("commit", "--quiet", "-m", "configure pyproject")
    models.run("init")
    text = config.read_text()
    assert (
        text.splitlines()[
            text.splitlines().index(
                '# review_model = "provider/model"'
                " # review model; only for agent_command when no model is given"
            )
            + 1
        ]
        == '# rebase_model = "provider/model"'
        " # rebase model; only for agent_command when no model is given"
    )
    models.run("init")
    assert config.read_text().count("# rebase_model =") == 1
    assert text.index("[tool.chitty]") < text.index("# work_model =")
    assert text.index("# review_model =") < text.index("[tool.other]")
    config.write_text(
        text.replace("# work_model =", "work_model =").replace("# review_model =", "review_model =")
    )
    parsed = tomllib.loads(config.read_text())
    assert parsed["tool"]["chitty"]["work_model"] == "provider/model"
    assert Repo.open(models.root).config.review_model == "provider/model"


def test_init_does_not_find_review_model_in_another_pyproject_table(
    models: RunModelDefaultsRepo,
):
    """`chitty init` ignores a `review_model` in another tool's table, so it neither edits that
    table nor skips adding Chitty's own comment.
    """
    (models.root / "chitty.toml").unlink()
    config = models.root / "pyproject.toml"
    config.write_text(
        "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\n"
        "autocommit = true\nsetup = 'true'\nreview = true\n"
        "# review_model = 'provider/model'\n\n"
        "[tool.other]\nreview_model = 'other/model'\nvalue = true\n\n"
        "[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
    )

    models.git("add", "-A")
    models.git("commit", "--quiet", "-m", "configure pyproject")
    models.run("init")

    parsed = tomllib.loads(config.read_text())
    assert parsed["tool"]["other"]["review_model"] == "other/model"
    assert (
        '# rebase_model = "provider/model"'
        " # rebase model; only for agent_command when no model is given"
    ) in config.read_text()


def test_init_adds_rebase_model_once_when_upgrading(models: RunModelDefaultsRepo):
    """Rerunning `chitty init` on an older config adds the `rebase_model` comment once, and the
    result is still valid TOML.
    """
    config = models.root / "chitty.toml"
    config.write_text(config.read_text().replace('rebase_model = "rebase-model"\n', ""))
    models.git("add", "chitty.toml")
    models.git("commit", "--quiet", "-m", "remove model")

    models.run("init")
    models.run("init")

    # Both fresh and upgraded configs put the models in the same order.
    text = config.read_text()
    assert text.count("# rebase_model =") == 1
    tomllib.loads(text)


def test_model_arguments_select_each_mode_and_reject_unknown_modes(
    models: RunModelDefaultsRepo, subtests: pytest.Subtests
):
    """Each mode gets its own default model, a manual `--model` wins, and an unknown mode is an
    error rather than silently getting no model.
    """
    repo = Repo.open(models.root)
    for mode, expected in (
        ("work", ("--model", "work-model")),
        ("review", ("--model", "review-model")),
        ("rebase", ("--model", "rebase-model")),
    ):
        with subtests.test(mode=mode):
            assert _model_arguments(repo, mode, (), (), "agent_command") == expected
            assert _model_arguments(repo, mode, (), ("--model", "manual"), "agent_command") == ()

    with pytest.raises(ChittyError, match="other"):
        _model_arguments(repo, "other", (), (), "agent_command")

    config = models.root / "chitty.toml"
    config.write_text(config.read_text().replace('rebase_model = "rebase-model"\n', ""))
    repo = Repo.open(models.root)
    assert _model_arguments(repo, "rebase", (), (), "agent_command") == ()


@given(
    mode=st.sampled_from(("work", "review", "rebase", "triage")),
    setting=st.sampled_from(("agent_command", "agent_commands.chosen")),
    location=st.sampled_from(("none", "command", "arguments")),
    equals=st.booleans(),
)
def test_model_defaults_follow_selected_setting(mode, setting, location, equals):
    from chitty.config import RepoConfig

    config = RepoConfig.model_validate(
        {
            "prefix": "TASK",
            "format": 1,
            "autocommit": False,
            **{f"{name}_model": f"{name}-model" for name in ("work", "review", "rebase", "triage")},
        }
    )
    repo = Repo(Path.cwd(), config)
    supplied = ("--model=manual",) if equals else ("--model", "manual")
    command = supplied if location == "command" else ()
    arguments = supplied if location == "arguments" else ()
    expected = (
        ("--model", f"{mode}-model") if setting == "agent_command" and location == "none" else ()
    )
    assert _model_arguments(repo, mode, command, arguments, setting) == expected


def test_blank_models_are_rejected(models: RunModelDefaultsRepo, subtests: pytest.Subtests):
    """A blank model setting is refused when the config loads, so a half-edited config fails loudly
    instead of passing an empty model.
    """
    config = models.root / "chitty.toml"
    original = config.read_text()
    for name in ("work_model", "review_model", "rebase_model"):
        with subtests.test(name=name):
            config.write_text(
                original.replace(f'{name} = "{name.split("_")[0]}-model"', f'{name} = "  "')
            )
            with pytest.raises(ChittyError, match=name):
                Repo.open(models.root)
    config.write_text(original)
