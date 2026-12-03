import ast
import asyncio
import re
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli as command
from chitty.config import load_repo_config
from chitty.errors import ChittyError
from chitty.mcp import create_server
from chitty.store import GUIDE_BEGIN, GUIDE_END, managed_guide, repository_guide
from tests.conftest import CliRepo

# Keep a literal snapshot of the expected installed runner guide.
RUNNER_TEXT = (Path(__file__).parent / "fixtures/guide-runner-expected.md").read_text()

RUNNER_ONLY_SENTENCE = "When starting an agent by hand, run the matching focused guide:"
TICKETS_TEXT_END = (
    "worktree as `plan/<name>` or `hotfix/<name>`, run the checks, then fast-forward\n"
    "`main` (`chitty land` does this for a `plan/` branch).\n"
)
TICKETS_TEXT = RUNNER_TEXT[: RUNNER_TEXT.index(TICKETS_TEXT_END) + len(TICKETS_TEXT_END)]
SRC = Path(__file__).resolve().parent.parent / "src" / "chitty"


def flat(text: str) -> str:
    return " ".join(text.split())


def expected_text(workflow: str) -> str:
    # Literal texts, not managed_guide(), so a broken managed_guide cannot match itself.
    return {"tickets": TICKETS_TEXT, "runner": RUNNER_TEXT}[workflow]


def managed_block(workflow: str) -> str:
    text = expected_text(workflow).rstrip("\n")
    return f"{GUIDE_BEGIN}\n\n{text}\n\n{GUIDE_END}\n"


def set_workflow(root: Path, workflow: str) -> None:
    config = root / "chitty.toml"
    text = re.sub(r"(?m)^workflow = .*\n", "", config.read_text())
    config.write_text(
        text.replace("autocommit = false", f'workflow = "{workflow}"\nautocommit = false')
    )


def run_git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=True, text=True
    ).stdout


def legacy_repo(root: Path) -> None:
    legacy = root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    (root / "AGENTS.md").write_text("## Backlog.md Workflow\n\nOld instructions.\n")
    run_git(root, "init", "--quiet", "-b", "main")
    run_git(root, "config", "user.email", "test@example.com")
    run_git(root, "config", "user.name", "Test")
    run_git(root, "add", "--all")
    run_git(root, "commit", "--quiet", "-m", "legacy backlog")


def test_runner_block_matches_the_expected_guide():
    """The runner guide equals the saved snapshot, so a guide edit cannot slip into
    every repo's `AGENTS.md` unreviewed.
    """
    assert managed_guide("runner") == RUNNER_TEXT


def test_tickets_block_is_the_first_paragraph():
    """The tickets guide is exactly the runner guide's leading part, so the two
    workflows share one set of ticket rules.
    """
    assert managed_guide("tickets") == TICKETS_TEXT


def test_unknown_workflow_is_an_error():
    """`managed_guide` raises on an unknown workflow, so a bad setting fails loudly."""
    with pytest.raises(ChittyError):
        managed_guide("other")


def test_repository_guide_follows_the_config_workflow(cli: CliRepo):
    """`repository_guide` returns the guide for the workflow set in `chitty.toml`."""
    set_workflow(cli.root, "tickets")
    assert repository_guide(cli.root) == TICKETS_TEXT
    set_workflow(cli.root, "runner")
    assert repository_guide(cli.root) == RUNNER_TEXT


def test_repository_guide_outside_a_repository_is_runner(cli: CliRepo):
    """Outside a repo `repository_guide` returns the full runner guide, since there is
    no config to narrow it.
    """
    outside = cli.tmp / "outside"
    outside.mkdir()
    assert repository_guide(outside) == RUNNER_TEXT


def test_init_writes_the_tickets_block(cli: CliRepo):
    """`chitty init` writes the tickets block into `AGENTS.md` for a `tickets` repo."""
    set_workflow(cli.root, "tickets")
    cli.run("init")
    assert managed_block("tickets") in (cli.root / "AGENTS.md").read_text()


def test_init_writes_the_runner_block(cli: CliRepo):
    """`chitty init` writes the runner block into `AGENTS.md` for a `runner` repo."""
    set_workflow(cli.root, "runner")
    cli.run("init")
    assert managed_block("runner") in (cli.root / "AGENTS.md").read_text()


def test_fresh_init_writes_the_block_its_new_config_selects(cli: CliRepo):
    """A fresh `chitty init` writes the block for the workflow its new config sets,
    so the guide and config agree from the start.
    """
    cli.run("init")
    workflow = load_repo_config(cli.root).workflow
    assert managed_block(workflow) in (cli.root / "AGENTS.md").read_text()


def test_guide_command_prints_the_repository_workflow(cli: CliRepo):
    """`chitty guide` prints the guide for the repo's configured workflow."""
    set_workflow(cli.root, "tickets")
    assert cli.run("guide").stdout == TICKETS_TEXT
    set_workflow(cli.root, "runner")
    assert cli.run("guide").stdout == RUNNER_TEXT


def test_guide_command_outside_a_repository_is_runner(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """`chitty guide` outside a repo prints the full runner guide."""
    outside = cli.tmp / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    result = CliRunner().invoke(command, ["guide"], catch_exceptions=False)
    assert result.stdout == RUNNER_TEXT


def test_server_instructions_and_resource_follow_the_workflow(
    cli: CliRepo, subtests: pytest.Subtests
):
    """The MCP server's instructions and `chitty://guide` resource follow the workflow,
    so MCP and CLI agents get the same guide.
    """
    for workflow, text in (("tickets", TICKETS_TEXT), ("runner", RUNNER_TEXT)):
        with subtests.test(workflow=workflow):
            set_workflow(cli.root, workflow)
            server = create_server(cli.root)
            assert server.instructions == text
            contents = list(asyncio.run(server.read_resource("chitty://guide")))
            assert [c.content for c in contents] == [text]  # type: ignore[union-attr]


def test_server_outside_a_repository_is_runner(cli: CliRepo):
    """An MCP server started outside a repo uses the full runner guide."""
    outside = cli.tmp / "outside"
    outside.mkdir()
    assert create_server(outside).instructions == RUNNER_TEXT


def test_import_writes_the_tickets_block(cli: CliRepo):
    """`chitty import backlog-md` writes the tickets block without runner text
    for a `tickets` repo.
    """
    set_workflow(cli.root, "tickets")
    legacy_repo(cli.root)
    cli.run("import", "backlog-md")
    agents = (cli.root / "AGENTS.md").read_text()
    assert TICKETS_TEXT.rstrip("\n") in agents
    assert RUNNER_ONLY_SENTENCE not in agents


def test_import_writes_the_runner_block(cli: CliRepo):
    """`chitty import backlog-md` writes the full runner block for a `runner` repo."""
    set_workflow(cli.root, "runner")
    legacy_repo(cli.root)
    cli.run("import", "backlog-md")
    agents = (cli.root / "AGENTS.md").read_text()
    assert RUNNER_TEXT.rstrip("\n") in agents
    assert RUNNER_ONLY_SENTENCE in agents


def test_check_warns_until_reinitialised(cli: CliRepo):
    """`chitty check` warns while `AGENTS.md` holds the block for another workflow,
    and stops once `chitty init` is re-run, so a stale guide gets noticed.
    """
    set_workflow(cli.root, "runner")
    cli.run("init")
    set_workflow(cli.root, "tickets")
    warning = 'the Chitty guide block does not match workflow = "tickets"; re-run chitty init'
    assert warning in cli.run("check").output
    cli.run("init")
    assert warning not in cli.run("check").output


def test_missing_or_unmanaged_agents_has_no_warning(cli: CliRepo, subtests: pytest.Subtests):
    """`chitty check` does not warn about a missing `AGENTS.md` or one without
    a Chitty block, since those repos chose not to carry the guide.
    """
    agents = cli.root / "AGENTS.md"
    for text in (None, "# Other instructions\n"):
        with subtests.test(text=text):
            if text is None:
                agents.unlink(missing_ok=True)
            else:
                agents.write_text(text)
            assert "Chitty guide" not in cli.run("check").output


def test_invalid_markers_are_a_warning(cli: CliRepo):
    """`chitty check` warns about damaged guide markers in `AGENTS.md`,
    so a broken block is reported rather than silently rewritten.
    """
    agents = cli.root / "AGENTS.md"
    agents.write_text(f"{GUIDE_END}\n")
    result = cli.run("check")
    assert f"{agents} has invalid Chitty guide markers" in result.output
    assert "warning:" in result.output


def test_path_limited_check_does_not_warn(cli: CliRepo):
    """`chitty check <file>` skips the guide-block warning, so checking one ticket
    reports only on that ticket.
    """
    set_workflow(cli.root, "runner")
    cli.run("init")
    set_workflow(cli.root, "tickets")
    cli.run("add", "A task", "--status", "backlog")
    task = next((cli.root / "chitty/tasks").glob("*.md"))
    assert "Chitty guide" not in cli.run("check", str(task)).output


def test_switching_workflow_replaces_only_the_block(cli: CliRepo):
    """Re-running `chitty init` after a workflow change swaps only the managed block,
    so the person's own text in `AGENTS.md` survives.
    """
    agents = cli.root / "AGENTS.md"
    set_workflow(cli.root, "runner")
    cli.run("init")
    agents.write_text(
        "# Before\n\nKeep this.\n\n" + agents.read_text() + "\n## After\n\nKeep too.\n"
    )
    set_workflow(cli.root, "tickets")
    cli.run("init")
    switched = agents.read_text()
    assert managed_block("tickets") in switched
    assert managed_block("runner") not in switched
    assert switched.startswith("# Before\n\nKeep this.\n\n")
    assert switched.endswith("\n## After\n\nKeep too.\n")

    set_workflow(cli.root, "runner")
    cli.run("init")
    restored = agents.read_text()
    assert managed_block("runner") in restored
    assert managed_block("tickets") not in restored
    assert restored.startswith("# Before\n\nKeep this.\n\n")
    assert restored.endswith("\n## After\n\nKeep too.\n")


def test_damaged_markers_write_no_file(cli: CliRepo):
    """`chitty init` refuses damaged markers in `AGENTS.md` before writing anything,
    so a failed init leaves no half-made config behind.
    """
    agents = cli.root / "AGENTS.md"
    (cli.root / "chitty.toml").unlink()
    damaged = f"{GUIDE_END}\n"
    agents.write_text(damaged)
    result = cli.run("init", exit_code=1)
    assert "AGENTS.md" in result.stderr
    assert agents.read_text() == damaged
    assert not (cli.root / "chitty.toml").exists()


def test_mcp_module_uses_no_underscore_names_from_the_library():
    """`mcp.py` uses only public names, so an MCP library upgrade cannot
    quietly break the server through private internals.
    """
    tree = ast.parse((SRC / "mcp.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("mcp"):
            for alias in node.names:
                assert not alias.name.startswith("_"), alias.name
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            assert not node.attr.startswith("_"), node.attr


def test_no_sentence_of_the_tickets_block_is_repeated_in_runner():
    """`guide-runner.md` repeats no sentence of the tickets guide, so the runner
    guide never tells agents the same thing twice.
    """
    body = TICKETS_TEXT.split("\n", 1)[1]
    runner_file = flat((SRC / "guide-runner.md").read_text())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat(body)) if s.strip()]
    assert sentences
    for sentence in sentences:
        assert sentence not in runner_file
