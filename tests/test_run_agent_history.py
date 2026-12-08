from hypothesis import given
from hypothesis import strategies as st

from chitty import model
from tests.test_run_model_defaults import RunModelDefaultsRepo

pytest_plugins = ["tests.test_run_model_defaults"]


def capture_at_start(case: RunModelDefaultsRepo) -> None:
    fake = case.root / "bin/fake-agent"
    fake.write_text(
        fake.read_text().replace(
            "text = path.read_text().replace",
            "Path('ticket-at-start').write_text(path.read_text())\ntext = path.read_text().replace",
        )
    )
    config = case.root / "chitty.toml"
    config.write_text(config.read_text().replace("chosen = ", "writer = "))
    case.git("add", "bin/fake-agent", "chitty.toml")
    case.git("commit", "--quiet", "-m", "capture ticket at start")


def ticket_copy(case: RunModelDefaultsRepo, number: int) -> str:
    return (case.root / f".worktrees/task-{number}/ticket-at-start").read_text()


def test_run_records_agent(models: RunModelDefaultsRepo):
    capture_at_start(models)
    models.run_ticket(agent="writer")
    models.run_ticket()
    assert "ran work with agent_commands.writer" in ticket_copy(models, 1)
    assert "ran work with agent_command" in ticket_copy(models, 2)


def test_review_records_agent(models: RunModelDefaultsRepo):
    capture_at_start(models)
    models.run_ticket(status="review")
    assert "ran review with agent_command" in ticket_copy(models, 1)
    assert "ran review with agent_command" in models.git(
        "show", "task-1:chitty/tasks/TASK-1--model-ticket.md"
    )


@given(
    st.lists(
        st.tuples(
            st.sampled_from(["work", "review", "other", "transition"]),
            st.sampled_from(["agent_command", "agent_commands.writer"]),
        )
    ),
    st.sampled_from(["work", "review"]),
)
def test_last_agent_history(events, mode):
    lines = []
    expected = None
    for kind, agent in events:
        if kind == "transition":
            lines.append("- 2026-01-01T00:00:00Z actor todo → doing")
        else:
            action = f"ran {kind} with {agent}" if kind != "other" else "changed title"
            lines.append(f"- 2026-01-01T00:00:00Z actor: {action}")
            if kind == mode:
                expected = agent
    task = model.parse(
        "---\ntitle: Test\nstatus: todo\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nTest.\n\n## History\n\n"
        + "\n".join(lines or ["- 2026-01-01T00:00:00Z actor: changed title"])
        + "\n"
    )
    assert model.last_agent(task, mode) == expected
