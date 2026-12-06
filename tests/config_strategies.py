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
        "agent_idle_timeout": "0",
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
    selected = draw(st.sampled_from(("tasks", "human")))
    fields = {"format": "1", "default_context": f'"{selected}"', "autocommit": "false"}
    if draw(st.booleans()):
        fields["prefix"] = '"NEW"'
        if draw(st.booleans()):
            fields["old_prefixes"] = '["PREVIOUS"]'
    fields.update({key: value for key, value in optional.items() if draw(st.booleans())})
    contexts = {"tasks": 'prefix = "TASK"', "human": 'prefix = "HUMAN"'}
    if draw(st.booleans()):
        contexts[selected] += ', old_prefixes = ["OLD"]'
    if draw(st.booleans()):
        contexts["backlog"] = 'prefix = "BACKLOG"'
    inline = draw(st.booleans())
    if inline:
        fields["contexts"] = (
            "{ " + ", ".join(f"{name} = {{ {value} }}" for name, value in contexts.items()) + " }"
        )
    keys = draw(st.permutations(tuple(fields)))
    lines = [
        f"{draw(st.sampled_from(['', '  ']))}{key} = {fields[key]}"
        f"{draw(st.sampled_from(['', ' # comment']))}"
        for key in keys
    ]
    prefix = "tool.chitty." if pyproject else ""
    sections = (
        []
        if inline
        else [
            f"[{prefix}contexts.{name}]\n" + value.replace(", old_prefixes", "\nold_prefixes")
            for name, value in contexts.items()
        ]
    )
    if draw(st.booleans()):
        sections.append(f'[{prefix}agent_commands]\ncustom = "agent {{prompt}}"')
    if pyproject:
        comment = draw(st.sampled_from(["", "# comment", " # comment", "\t# comment"]))
        text = f'[other]\nvalue = "before"\n\n[tool.chitty]{comment}\n' + "\n".join(lines)
        text += "\n\n" + "\n\n".join(sections) + '\n\n[after]\nvalue = "after"'
    else:
        text = "\n".join(lines) + "\n\n" + "\n\n".join(sections)
    return text + ("\n" if draw(st.booleans()) else ""), pyproject
