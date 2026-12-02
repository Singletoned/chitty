"""Valid configuration texts for upgrade properties."""

from hypothesis import strategies as st

from chitty.config import CHITTY_VERSION


@st.composite
def valid_configs(draw):
    pyproject = draw(st.booleans())
    optional = {
        "project": '"example"',
        "main_branch": '"main"',
        "chitty_version": draw(st.sampled_from(['"0.4.2"', f'"{CHITTY_VERSION}"'])),
        "workflow": draw(st.sampled_from(['"tickets"', '"runner"'])),
        "review": "false",
        "autoformat": '"format"',
        "setup": '"setup"',
        "check": '"check"',
        "landing_check": '"check"',
        "agent_command": '"agent {prompt}"',
        "cold_read_command": '"agent {prompt}"',
        "error_reporter": '"report"',
        "error_source": '"errors"',
        "agent_timeout": "0",
        "command_timeout": "1",
        "work_model": '"model"',
        "review_model": '"model"',
        "rebase_model": '"model"',
        "triage_model": '"model"',
        "archive": '"delete"',
        "job_order": '["todo"]',
        "priorities": '["high", ""]',
        "protected_paths": '["src/file"]',
        "list_width": "80",
    }
    fields = {"format": "1", "default_context": '"tasks"', "autocommit": "false"}
    fields.update({key: value for key, value in optional.items() if draw(st.booleans())})
    keys = draw(st.permutations(tuple(fields)))
    lines = [
        f"{draw(st.sampled_from(['', '  ']))}{key} = {fields[key]}"
        f"{draw(st.sampled_from(['', ' # comment']))}"
        for key in keys
    ]
    prefix = "tool.chitty." if pyproject else ""
    sections = [f'[{prefix}contexts.tasks]\nprefix = "TASK"']
    if draw(st.booleans()):
        sections.append(f'[{prefix}contexts.human]\nprefix = "HUMAN"')
    if draw(st.booleans()):
        sections.append(f'[{prefix}contexts.backlog]\nprefix = "BACKLOG"')
    if draw(st.booleans()):
        sections.append(f'[{prefix}agent_commands]\ncustom = "agent {{prompt}}"')
    if pyproject:
        comment = draw(st.sampled_from(["", "# comment", " # comment", "\t# comment"]))
        text = f'[other]\nvalue = "before"\n\n[tool.chitty]{comment}\n' + "\n".join(lines)
        text += "\n\n" + "\n\n".join(sections) + '\n\n[after]\nvalue = "after"'
    else:
        text = "\n".join(lines) + "\n\n" + "\n\n".join(sections)
    return text + ("\n" if draw(st.booleans()) else ""), pyproject
