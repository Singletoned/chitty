import http.client
import subprocess
import sys
from contextlib import contextmanager
from urllib.parse import urlencode

import pytest


def seed(runner, number, title, status, owner="human"):
    slug = title.lower().replace(" ", "-")
    path = runner.root / f"chitty/tasks/TASK-{number}--{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    owner_line = f"owner: {owner}\n" if owner else ""
    path.write_text(
        f"---\ntitle: {title}\nstatus: {status}\ncreated: 2026-01-01\n"
        f"{owner_line}---\n\n## Description\n\nDescription here.\n"
        "\n## Acceptance Criteria\n\n- [ ] Check it.\n"
    )


@contextmanager
def server(runner):
    process = subprocess.Popen(
        [sys.executable, "-c", "from chitty.page import serve; serve()"],
        cwd=runner.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        port = int(process.stdout.readline().strip().rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            yield connection
        finally:
            connection.close()
    finally:
        process.terminate()
        process.wait(timeout=5)
        if process.stdout is not None:
            process.stdout.close()


def test_review_page_lists_human_owned_review(runner):
    seed(runner, 1, "Review me", "doing", "")
    runner.git("add", "chitty")
    runner.git("commit", "-m", "seed work ticket")
    runner.run("edit", "TASK-1", "-s", "review", "--owner", "human")
    seed(runner, 2, "Unowned", "review", "")
    path = runner.root / "chitty/tasks/TASK-2--unowned.md"
    path.write_text(
        path.read_text().replace("status: review\n", "status: review\nlabels: [untestable]\n")
    )
    seed(runner, 3, "Not ready", "todo")
    runner.git("add", "chitty")
    runner.git("commit", "-m", "seed tickets")
    runner.git("switch", "-c", "task-1")
    (runner.root / "changed.txt").write_text("hello\n")
    runner.git("add", "changed.txt")
    runner.git("commit", "-m", "change file")
    runner.git("switch", "main")
    with server(runner) as conn:
        conn.request("GET", "/review")
        response = conn.getresponse()
        page = response.read().decode()
        assert response.status == 200
        assert "Review me" in page and "changed.txt" in page
        assert "Unowned" not in page and "Not ready" not in page
        assert "Description here" in page and "Check it" in page
        assert "chitty join TASK-1" in page


def test_review_page_missing_branch(runner):
    seed(runner, 1, "Labelled", "review")
    with server(runner) as conn:
        conn.request("GET", "/review")
        response = conn.getresponse()
        page = response.read().decode()
        assert response.status == 200
        assert "Labelled" in page and "No branch task-1" in page


def test_approve_sets_done(runner):
    seed(runner, 1, "Review me", "review")
    runner.git("add", "chitty")
    runner.git("commit", "-m", "seed ticket")
    with server(runner) as conn:
        conn.request("POST", "/review/TASK-1/approve")
        response = conn.getresponse()
        assert response.status == 303, response.read().decode()
        assert response.getheader("Location") == "/review"
        response.read()
    ticket = runner.json("show", "TASK-1")
    assert ticket["status"] == "done" and ticket["owner"] is None
    assert "Reviewed: approved by the person" in ticket["notes"]


def test_approve_ticket_on_worktree(runner):
    seed(runner, 1, "Review me", "review")
    runner.git("add", "chitty")
    runner.git("commit", "-m", "seed ticket")
    worktree = runner.tmp / "task-1"
    runner.git("worktree", "add", "-b", "task-1", str(worktree))
    ticket_path = worktree / "chitty/tasks/TASK-1--review-me.md"
    ticket_path.write_text(ticket_path.read_text() + "\n## Notes\n\nBranch note.\n")
    subprocess.run(["git", "-C", str(worktree), "add", "chitty"], check=True)
    subprocess.run(["git", "-C", str(worktree), "commit", "-m", "work"], check=True)
    with server(runner) as conn:
        conn.request("GET", "/review")
        response = conn.getresponse()
        assert "Branch note" in response.read().decode()
        conn.request("POST", "/review/TASK-1/approve")
        response = conn.getresponse()
        assert response.status == 303, response.read().decode()
        response.read()
    assert "status: done" in ticket_path.read_text()
    assert "Reviewed:" in ticket_path.read_text()


@pytest.mark.parametrize("configured", [False, True])
def test_suggest_changes_clears_owner(runner, configured):
    seed(runner, 1, "Review me", "review")
    path = runner.root / "chitty/tasks/TASK-1--review-me.md"
    path.write_text(
        path.read_text().replace("status: review\n", "status: review\nlabels: [untestable]\n")
    )
    if configured:
        config = runner.root / "chitty.toml"
        config.write_text(
            config.read_text() + '\n[agent_commands]\nwriter = "fake"\n'
            '\n[label_owners.untestable]\nwork = "writer"\n'
        )
    runner.git("add", "chitty")
    runner.git("commit", "-m", "seed ticket")
    with server(runner) as conn:
        conn.request("POST", "/review/TASK-1/changes", urlencode({"feedback": "  "}))
        response = conn.getresponse()
        assert response.status == 400
        response.read()
        conn.request("POST", "/review/TASK-1/changes", urlencode({"feedback": "Fix this"}))
        response = conn.getresponse()
        assert response.status == 303, response.read().decode()
        response.read()
    ticket = runner.json("show", "TASK-1")
    assert ticket["status"] == "doing"
    assert ticket["owner"] == ("writer" if configured else None)
    assert "Review failed (person): Fix this" in ticket["notes"]
