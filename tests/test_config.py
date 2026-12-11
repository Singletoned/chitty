import contextlib
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty import config as config_module
from chitty.config import (
    CHITTY_VERSION,
    find_root,
    load_repo_config,
    load_user_contexts,
    search_root,
)
from chitty.errors import ChittyError
from chitty.ids import PREFIX_RE
from chitty.store import Repo
from tests import examples
from tests.conftest import RepoDirs
from tests.support import CONFIG

PYPROJECT_CONFIG = CONFIG.replace("[contexts.", "[tool.chitty.contexts.")


@given(
    st.booleans(),
    st.sampled_from(["human", "backlog", "missing"]),
    st.one_of(
        st.integers(),
        st.dictionaries(
            st.sampled_from(["human", "backlog"]),
            st.one_of(
                st.integers(),
                st.dictionaries(
                    st.sampled_from(["prefix", "old_prefixes", "review", "random_ids"]),
                    st.integers(),
                ),
            ),
        ),
    ),
)
def test_ignored_context_keys_partition(has_prefix, selected, contexts):
    settings = {"default_context": selected, "contexts": contexts}
    if has_prefix:
        settings["prefix"] = "TASK"
    result = config_module.ignored_context_keys(settings)
    expected = {}
    if isinstance(contexts, dict):
        for name, table in contexts.items():
            if not isinstance(table, dict):
                continue
            keys = [
                key
                for key in table
                if has_prefix or name != selected or key not in ("prefix", "old_prefixes")
            ]
            if keys:
                expected[name] = keys
    assert result == expected


def test_project_prefixes(repo: RepoDirs):
    for name, text in (
        ("echo-b", 'prefix = "ECHO"\nold_prefixes = ["TASK"]\n'),
        ("plinth", 'prefix = "PLTH"\n'),
        ("echo-a", 'default_context = "legacy"\n[contexts.legacy]\nprefix = "ECHO"\n'),
    ):
        checkout = repo.tmp / name
        checkout.mkdir()
        (checkout / "chitty.toml").write_text("format = 1\nautocommit = false\n" + text)
        config_module.register_project(name, checkout)
    config_module.register_project("deleted", repo.tmp / "deleted")
    config_module.inbox_path("no-owner").mkdir(parents=True)
    config_module.register_project("empty", None)
    no_config = repo.tmp / "no-config"
    no_config.mkdir()
    config_module.register_project("no-config", no_config)

    assert config_module.project_prefixes() == {"PLTH": ["plinth"], "ECHO": ["echo-a", "echo-b"]}
    (no_config / "chitty.toml").write_text("invalid = [\n")
    with pytest.raises(ChittyError, match="invalid TOML"):
        config_module.project_prefixes()


def test_loads(repo: RepoDirs):
    """`chitty.toml` loads with its contexts and documented defaults, so a minimal config works."""
    config = load_repo_config(repo.root)
    assert config.default_context == "tasks"
    assert set(config.contexts) == {"tasks"}
    assert config.contexts["tasks"].prefix == "TASK"
    assert config.archive == "move"
    assert config.review
    assert config.agent_command == "pi --chitty-{mode} {id}"
    assert config.agent_timeout == 7200


def test_untestable_agent_refused(repo: RepoDirs):
    path = repo.root / "chitty.toml"
    path.write_text(
        path.read_text().replace(
            "autocommit = false", 'autocommit = false\nuntestable_agent = "writer"'
        )
    )
    path.write_text(path.read_text() + '\n[agent_commands]\nwriter = "fake"\n')
    with pytest.raises(ChittyError, match="untestable_agent"):
        load_repo_config(repo.root)


def test_label_owners_refuses_unknown_owner(repo: RepoDirs):
    path = repo.root / "chitty.toml"
    original = path.read_text()
    for entry in ('work = "unknown"', 'typo = "human"'):
        path.write_text(original + f"\n[label_owners.example]\n{entry}\n")
        with pytest.raises(ChittyError, match="label_owners.example"):
            load_repo_config(repo.root)
    machine = repo.config_home / "chitty" / "config.toml"
    machine.parent.mkdir(parents=True, exist_ok=True)
    machine.write_text('[agent_commands]\nwriter = "fake"\n')
    path.write_text(original + '\n[label_owners.example]\nwork = "writer"\n')
    assert load_repo_config(repo.root).label_owners == {"example": {"work": "writer"}}


def test_join_commands_merge_and_validate(repo: RepoDirs):
    path = repo.root / "chitty.toml"
    machine = repo.config_home / "chitty" / "config.toml"
    machine.parent.mkdir(parents=True, exist_ok=True)
    machine.write_text('[join_commands]\nwriter = "machine"\nother = "other"\n')
    path.write_text(path.read_text() + '\n[agent_commands]\nwriter = "work"\n')
    with pytest.raises(ChittyError, match="join_commands.other"):
        load_repo_config(repo.root)
    path.write_text(path.read_text() + 'other = "work"\n[join_commands]\nwriter = "repo"\n')
    assert load_repo_config(repo.root).join_commands == {"writer": "repo", "other": "other"}
    path.write_text(path.read_text().replace('writer = "repo"', 'writer = "  "'))
    with pytest.raises(ChittyError, match="blank"):
        load_repo_config(repo.root)


def test_job_order_validates_statuses_and_duplicates(repo: RepoDirs, subtests):
    """`job_order` rejects an empty list, unknown statuses and repeats, so a typo cannot silently
    stop the runner picking work.
    """
    config_path = repo.root / "chitty.toml"
    config_path.write_text(
        CONFIG.replace("autocommit = false", 'job_order = ["todo", "review"]\nautocommit = false')
    )
    assert load_repo_config(repo.root).job_order == ["todo", "review"]
    for value, message in (
        ("[]", "empty"),
        ('["typo"]', "typo"),
        ('["todo", "todo"]', "repeat"),
    ):
        with subtests.test(value=value):
            config_path.write_text(
                CONFIG.replace("autocommit = false", f"job_order = {value}\nautocommit = false")
            )
            with pytest.raises(ChittyError, match=message):
                load_repo_config(repo.root)


def test_protected_paths_validation(repo: RepoDirs, subtests):
    """`protected_paths` rejects blank, absolute, trailing-slash and non-normal entries, since they
    could never match the exact git paths compared.
    """
    config_path = repo.root / "chitty.toml"
    config_path.write_text(
        CONFIG.replace("autocommit = false", 'protected_paths = ["a..b"]\nautocommit = false')
    )
    assert load_repo_config(repo.root).protected_paths == ["a..b"]
    for entry, value in (
        ("", "''"),
        ("  ", "'  '"),
        ("/x", '"/x"'),
        ("x/", '"x/"'),
        ("a//b", '"a//b"'),
        ("./x", '"./x"'),
        ("a/../b", '"a/../b"'),
        ("a\\b", "'a\\b'"),
    ):
        with subtests.test(entry=entry):
            config_path.write_text(
                CONFIG.replace(
                    "autocommit = false",
                    f"protected_paths = [{value}]\nautocommit = false",
                )
            )
            with pytest.raises(ChittyError) as raised:
                load_repo_config(repo.root)
            assert repr(entry) in str(raised.value)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.integers(min_value=-(2**63), max_value=2**63 - 1))
def test_command_timeout_signed_integer(repo: RepoDirs, value):
    """`command_timeout` accepts any non-negative integer and rejects negatives, so a bad limit
    fails at load time.
    """
    config_path = repo.root / "chitty.toml"
    config_path.write_text(
        CONFIG.replace("autocommit = false", f"command_timeout = {value}\nautocommit = false")
    )
    if value < 0:
        with pytest.raises(ChittyError, match="command_timeout"):
            load_repo_config(repo.root)
    else:
        assert load_repo_config(repo.root).command_timeout == value


def test_command_timeout_default_and_invalid_types(repo: RepoDirs, subtests):
    """`command_timeout` defaults to an hour and rejects booleans, floats and strings, so a mistyped
    value is never misread.
    """
    config_path = repo.root / "chitty.toml"
    assert load_repo_config(repo.root).command_timeout == 3600
    for value in ("true", "1.0", '"1"'):
        with subtests.test(value=value):
            config_path.write_text(
                CONFIG.replace(
                    "autocommit = false", f"command_timeout = {value}\nautocommit = false"
                )
            )
            with pytest.raises(ChittyError, match="command_timeout"):
                load_repo_config(repo.root)


def test_agent_timeout_can_be_disabled_and_uses_patchable_default(repo: RepoDirs):
    """`agent_timeout = 0` disables the limit, and the default is read at load time so tests can
    shorten it.
    """
    config_path = repo.root / "chitty.toml"
    config_path.write_text(
        CONFIG.replace("autocommit = false", "agent_timeout = 0\nautocommit = false")
    )
    assert load_repo_config(repo.root).agent_timeout == 0
    config_path.write_text(CONFIG)
    with patch.object(config_module, "DEFAULT_AGENT_TIMEOUT", 2):
        assert load_repo_config(repo.root).agent_timeout == 2


def test_agent_timeout_requires_nonnegative_toml_integer(repo: RepoDirs, subtests):
    """`agent_timeout` rejects negatives and quoted numbers, so a bad limit fails loudly."""
    config_path = repo.root / "chitty.toml"
    for value in ("-5", '"10"'):
        with subtests.test(value=value):
            config_path.write_text(
                CONFIG.replace("autocommit = false", f"agent_timeout = {value}\nautocommit = false")
            )
            with pytest.raises(ChittyError, match="agent_timeout"):
                load_repo_config(repo.root)


def test_loads_pyproject_tool_table(repo: RepoDirs):
    """Config loads from `[tool.chitty]` in `pyproject.toml`, so Python repos need no other file."""
    (repo.root / "chitty.toml").unlink()
    (repo.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")

    config = load_repo_config(repo.root)

    assert config.default_context == "tasks"
    assert set(config.contexts) == {"tasks"}
    assert config.contexts["tasks"].prefix == "TASK"
    assert config.agent_command == "pi --chitty-{mode} {id}"


def test_main_branch_defaults_and_loads_from_both_sources(repo: RepoDirs, subtests):
    """`main_branch` defaults to `main` and can be set in either config file, for repos whose main
    branch is `master`.
    """
    for config_name, config_text in (
        ("chitty.toml", CONFIG),
        ("pyproject.toml", f"[tool.chitty]\n{PYPROJECT_CONFIG}"),
    ):
        with subtests.test(config_name=config_name):
            (repo.root / "chitty.toml").unlink(missing_ok=True)
            (repo.root / "pyproject.toml").unlink(missing_ok=True)
            path = repo.root / config_name
            path.write_text(config_text)
            assert load_repo_config(repo.root).main_branch == "main"
            path.write_text(
                config_text.replace(
                    "autocommit = false", 'main_branch = "master"\nautocommit = false'
                )
            )
            assert load_repo_config(repo.root).main_branch == "master"


def test_rejects_both_config_sources(repo: RepoDirs):
    """Config in both `chitty.toml` and `pyproject.toml` is refused, so it is never unclear which
    one applies.
    """
    (repo.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")

    with pytest.raises(ChittyError, match="both chitty.toml and pyproject.toml"):
        load_repo_config(repo.root)


def test_project_name_is_validated(repo: RepoDirs):
    """A `project` name that is not lower-case is refused, since it names the project in commands
    and paths.
    """
    text = CONFIG.replace(
        'default_context = "tasks"', 'default_context = "tasks"\nproject = "Bad Name"'
    )
    (repo.root / "chitty.toml").write_text(text)
    with pytest.raises(ChittyError, match="lowercase"):
        load_repo_config(repo.root)


def test_unknown_keys_warn_and_load_from_both_sources(repo: RepoDirs, subtests):
    """Unknown keys warn once, naming each key, whatever the config version, so typos are seen but
    newer configs still load.
    """
    for config_name, config_text in (
        ("chitty.toml", CONFIG),
        ("pyproject.toml", f"[tool.chitty]\n{PYPROJECT_CONFIG}"),
    ):
        for version in ("99.0.0", CHITTY_VERSION, "0.0.0", None):
            with subtests.test(config_name=config_name, version=version):
                config_module._WARNED_UNKNOWN_KEYS.clear()
                (repo.root / "chitty.toml").unlink(missing_ok=True)
                config_path = repo.root / config_name
                text = config_text.replace(
                    f'chitty_version = "{CHITTY_VERSION}"',
                    (f'chitty_version = "{version}"\n' if version else "") + 'colour = "blue"',
                )
                text = text.replace('prefix = "TASK"', 'prefix = "TASK"\ncolour = true')
                config_path.write_text(text)
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    config = load_repo_config(repo.root)
                    load_repo_config(repo.root)

                assert config.default_context == "tasks"
                assert (
                    stderr.getvalue() == f"{config_path}: ignoring unknown configuration key(s) "
                    "colour; check the spelling or upgrade Chitty\n"
                )


def test_context_tables_are_ignored_silently(repo: RepoDirs, capsys):
    config_path = repo.root / "chitty.toml"
    config_path.write_text(
        'prefix = "WORK"\nformat = 1\nautocommit = false\n'
        '\n[contexts.backlog]\nrandom_ids = true\ncolour = "red"\n'
    )
    load_repo_config(repo.root)
    assert capsys.readouterr().err == ""


def test_agent_command_names_are_not_unknown(repo: RepoDirs):
    """Names under `[agent_commands]` are user-chosen, so they never trigger the unknown-key
    warning.
    """
    config_path = repo.root / "chitty.toml"
    config_path.write_text(config_path.read_text() + '\n[agent_commands]\ncolour = "x"\n')
    stderr = io.StringIO()
    with contextlib.redirect_stderr(stderr):
        config = load_repo_config(repo.root)
    assert config.agent_commands == {"colour": "x"}
    assert stderr.getvalue() == ""


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126), max_size=40))
def test_plan_commands(repo: RepoDirs, command: str):
    """Each optional planning command requires its placeholders and rejects unknown keys."""
    path = repo.root / "chitty.toml"
    path.write_text(CONFIG)
    assert load_repo_config(repo.root).plan_commands is None
    required = {
        "start": ("{session}", "{prompt}"),
        "resume": ("{session}", "{prompt}"),
        "join": ("{session}",),
    }
    values = {key: command + " ".join(placeholders) for key, placeholders in required.items()}

    def load_table(entries: dict[str, str]):
        lines = [f"{key} = {json.dumps(value)}" for key, value in entries.items()]
        path.write_text(CONFIG + "\n[plan_commands]\n" + "\n".join(lines) + "\n")
        return load_repo_config(repo.root).plan_commands

    loaded = load_table(values)
    assert loaded is not None
    assert loaded.model_dump() == values
    assert load_table({}) is not None
    for key, placeholders in required.items():
        partial = load_table({key: values[key]})
        assert partial is not None
        assert getattr(partial, key) == values[key]
        for missing in placeholders:
            invalid = " ".join(p for p in placeholders if p != missing)
            with pytest.raises(ChittyError, match=key):
                load_table({key: invalid})
        with pytest.raises(ChittyError, match=key):
            load_table({key: "  "})
    with pytest.raises(ChittyError, match="unknown_command"):
        load_table({"unknown_command": command})


def test_plan_commands_pyproject_and_invalid_types(repo: RepoDirs):
    (repo.root / "chitty.toml").unlink()
    path = repo.root / "pyproject.toml"
    base = f"[tool.chitty]\n{PYPROJECT_CONFIG}\n[tool.chitty.plan_commands]\n"
    path.write_text(base + 'join = "open {session}"\n')
    commands = load_repo_config(repo.root).plan_commands
    assert commands is not None and commands.join == "open {session}"
    with pytest.raises(ValueError):
        commands.join = "changed"
    path.write_text(base + "start = 42\n")
    with pytest.raises(ChittyError, match="start"):
        load_repo_config(repo.root)


def test_non_table_contexts_is_still_rejected(repo: RepoDirs):
    """A `contexts` value that is not a table is refused, not silently ignored."""
    config_path = repo.root / "chitty.toml"
    text = config_path.read_text().split("[contexts.tasks]")[0]
    config_path.write_text(text + 'contexts = "not a table"\n')
    with pytest.raises(ChittyError, match="contexts"):
        load_repo_config(repo.root)


@settings(max_examples=examples(150))
@given(
    st.sampled_from(["A", "B", "C", "bad"]),
    st.lists(st.sampled_from(["A", "B", "C", "bad"]), max_size=3),
    st.sampled_from(["A", "B", "C", "bad"]),
    st.lists(st.sampled_from(["A", "B", "C", "bad"]), max_size=3),
)
def test_context_prefixes_are_valid_and_unique(
    repo: RepoDirs, first, first_old, second, second_old
):
    """Only the selected context's prefixes must be valid and unique."""
    text = CONFIG.replace('prefix = "TASK"', f'prefix = "{first}"\nold_prefixes = {first_old!r}')
    text = text.replace('prefix = "HUMAN"', f'prefix = "{second}"\nold_prefixes = {second_old!r}')
    (repo.root / "chitty.toml").write_text(text)
    prefixes = [first, *first_old]
    invalid = {p for p in prefixes if not PREFIX_RE.fullmatch(p)}
    duplicates = {p for p in prefixes if prefixes.count(p) > 1}
    if invalid or duplicates:
        with pytest.raises(ChittyError) as raised:
            load_repo_config(repo.root)
        assert any(p in str(raised.value) for p in invalid or duplicates)
    else:
        load_repo_config(repo.root)


@settings(max_examples=examples(300))
@given(
    st.one_of(st.none(), st.sampled_from(["A", "B", "bad"])),
    st.one_of(st.none(), st.lists(st.sampled_from(["A", "B", "bad"]), max_size=2)),
    st.sampled_from([None, "tasks", "other", "missing"]),
    st.dictionaries(
        st.sampled_from(["tasks", "other"]),
        st.tuples(
            st.one_of(st.none(), st.sampled_from(["A", "B", "bad"])),
            st.one_of(st.none(), st.lists(st.sampled_from(["A", "B", "bad"]), max_size=2)),
        ),
    ),
)
def test_top_level_prefix_resolution(repo: RepoDirs, prefix, old, default, tables):
    """A top-level `prefix` sets the default context's prefix and is validated with the context
    tables, so the short config form behaves like the long one.
    """
    lines = ["format = 1", "autocommit = false"]
    if prefix is not None:
        lines.append(f"prefix = {prefix!r}")
    if old is not None:
        lines.append(f"old_prefixes = {old!r}")
    if default is not None:
        lines.append(f"default_context = {default!r}")
    for name, (current, previous) in tables.items():
        lines.append(f"[contexts.{name}]")
        if current is not None:
            lines.append(f"prefix = {current!r}")
        if previous is not None:
            lines.append(f"old_prefixes = {previous!r}")
    (repo.root / "chitty.toml").write_text("\n".join(lines) + "\n")
    selected = tables.get(default) if default is not None else None
    current, previous = (prefix, old or []) if prefix is not None else (selected or (None, []))
    values = [p for p in [current, *(previous or [])] if p is not None]
    valid = (
        not (prefix is None and (old is not None or default is None or selected is None))
        and current is not None
        and all(PREFIX_RE.fullmatch(p) for p in values)
        and len(values) == len(set(values))
    )
    if not valid:
        with pytest.raises(ChittyError):
            load_repo_config(repo.root)
    else:
        config = load_repo_config(repo.root)
        assert config.default_context == "tasks"
        assert set(config.contexts) == {"tasks"}
        assert config.contexts["tasks"].prefix == current
        assert config.contexts["tasks"].old_prefixes == (previous or [])


def test_top_level_prefix_errors_and_ignored_context_values(repo: RepoDirs, subtests):
    """Bad top-level prefix settings are refused, and a top-level `prefix` overrides the default
    context's own prefix values.
    """
    path = repo.root / "chitty.toml"
    for text, message in (
        ("old_prefixes = []", "old_prefixes"),
        ("", "prefix"),
        ('prefix = "bad"', "prefix"),
        ('prefix = "A"\nold_prefixes = ["bad"]', "old_prefixes"),
    ):
        path.write_text(f"format = 1\nautocommit = false\n{text}\n")
        with subtests.test(text=text), pytest.raises(ChittyError, match=message):
            load_repo_config(repo.root)
    path.write_text(
        'format = 1\nautocommit = false\nprefix = "A"\n'
        "[contexts.tasks]\nprefix = 42\nold_prefixes = false\nreview = false\n"
    )
    context = load_repo_config(repo.root).contexts["tasks"]
    assert context.prefix == "A"
    assert context.old_prefixes == []
    for ignored in ('contexts = "not a table"', "default_context = 42\ncontexts = false"):
        path.write_text(f'format = 1\nautocommit = false\nprefix = "A"\n{ignored}\n')
        config = load_repo_config(repo.root)
        assert config.default_context == "tasks"
        assert set(config.contexts) == {"tasks"}
        assert config.contexts["tasks"].prefix == "A"


def test_context_old_prefixes(repo: RepoDirs):
    """`old_prefixes` reach the store's contexts, so IDs with a renamed prefix still resolve."""
    path = repo.root / "chitty.toml"
    path.write_text(CONFIG.replace('prefix = "TASK"', 'prefix = "TK"\nold_prefixes = ["TASK"]'))
    store = Repo.open(repo.root)
    assert store.context("tasks").old_prefixes == ("TASK",)
    assert set(store.config.contexts) == {"tasks"}


def test_rejections(repo: RepoDirs, subtests):
    """Bad config values each fail with a message naming the problem, so mistakes are caught at load
    time.
    """
    cases = {
        "default_context 'nope'": CONFIG.replace('"tasks"', '"nope"', 1),
        "autocommit": CONFIG.replace("autocommit = false", 'autocommit = "no"'),
        "archive": CONFIG.replace("autocommit = false", 'archive = "remove"'),
        "review": CONFIG.replace("autocommit = false", 'review = "sometimes"'),
        "format": CONFIG.replace("format = 1", "format = 2"),
        "invalid TOML": CONFIG + "[[[",
    }
    for reason, text in cases.items():
        with subtests.test(reason=reason):
            (repo.root / "chitty.toml").write_text(text)
            with pytest.raises(ChittyError, match=reason):
                load_repo_config(repo.root)


@given(
    st.lists(
        st.tuples(st.booleans(), st.sampled_from([None, "file", "directory"])),
        min_size=1,
        max_size=8,
    )
)
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_search_root_stays_in_its_git_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, levels: list[tuple[bool, str | None]]
):
    monkeypatch.delenv("CHITTY_ROOT", raising=False)
    with tempfile.TemporaryDirectory(dir=tmp_path) as temp:
        current = Path(temp).resolve()
        directories = []
        for index, (configured, git_kind) in enumerate(levels):
            if index:
                current = current / "nested"
                current.mkdir()
            directories.append(current)
            if configured:
                (current / "chitty.toml").write_text("")
            if index == 0 or git_kind == "directory":
                (current / ".git").mkdir()
            elif git_kind == "file":
                (current / ".git").write_text("gitdir: elsewhere\n")

        expected = None
        for directory, (configured, git_kind) in zip(reversed(directories), reversed(levels)):
            if configured:
                expected = directory
                break
            if directory == directories[0] or git_kind is not None:
                break
        assert search_root(current) == expected


def test_walks_up(repo: RepoDirs):
    """`find_root` finds `chitty.toml` from a nested folder, so commands work from any folder."""
    nested = repo.root / "a" / "b"
    nested.mkdir(parents=True)
    assert find_root(nested) == repo.root


def test_walks_up_to_pyproject_tool_table(repo: RepoDirs):
    """`find_root` also stops at a `pyproject.toml` with `[tool.chitty]`."""
    (repo.root / "chitty.toml").unlink()
    (repo.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")
    nested = repo.root / "a" / "b"
    nested.mkdir(parents=True)

    assert find_root(nested) == repo.root


def test_ignores_pyproject_without_chitty_config(repo: RepoDirs):
    """A `pyproject.toml` without `[tool.chitty]` is not a Chitty root, and the error points to
    `chitty init`.
    """
    (repo.root / "chitty.toml").unlink()
    (repo.root / "pyproject.toml").write_text("[project]\nname = 'other'\n")

    with pytest.raises(ChittyError, match="chitty init"):
        find_root(repo.root)


def test_env_override(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """`CHITTY_ROOT` picks the root directly and must hold a Chitty config, so scripts can target a
    repo from anywhere.
    """
    monkeypatch.setenv("CHITTY_ROOT", str(repo.root))
    assert find_root(repo.tmp) == repo.root
    monkeypatch.setenv("CHITTY_ROOT", str(repo.tmp))
    with pytest.raises(ChittyError, match="has no Chitty configuration"):
        find_root(repo.root)


def test_missing(repo: RepoDirs):
    """With no config anywhere up the tree, the error points to `chitty init`."""
    with pytest.raises(ChittyError, match="chitty init"):
        find_root(repo.tmp)


def test_absent_file_is_empty(repo: RepoDirs):
    """A missing user `contexts.toml` means no user contexts, not an error."""
    assert load_user_contexts().contexts == {}


def test_user_contexts_loads(repo: RepoDirs):
    """User contexts load from `contexts.toml` in the config home, so personal repos are reachable
    from anywhere.
    """
    path = repo.config_home / "chitty" / "contexts.toml"
    path.parent.mkdir(parents=True)
    path.write_text('[contexts.notes]\nrepo = "~/notes"\n')
    assert load_user_contexts().contexts["notes"].repo == "~/notes"


def test_agent_idle_timeout_defaults_to_1800_and_requires_nonnegative_integer(repo: RepoDirs):
    assert load_repo_config(repo.root).agent_idle_timeout == 1800
    for value in ("0", "-5", '"10"'):
        (repo.root / "chitty.toml").write_text(
            CONFIG.replace(
                "autocommit = false", f"agent_idle_timeout = {value}\nautocommit = false"
            )
        )
        if value == "0":
            assert load_repo_config(repo.root).agent_idle_timeout == 0
        else:
            with pytest.raises(ChittyError, match="agent_idle_timeout"):
                load_repo_config(repo.root)
