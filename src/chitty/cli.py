"""Command-line interface. Thin: parse flags, call store/model, print."""

import json
import os
import shutil
import sys
import time
import unicodedata
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, TextIO, cast

import click
from click.shell_completion import CompletionItem

from chitty import git, ids, locks, recall, shared_state
from chitty.actor import actor, pi_session_environment_missing
from chitty.call_log import call_project, record_call
from chitty.check import check as check_repo
from chitty.check import check_paths, errors
from chitty.check import fix as fix_repo
from chitty.config import (
    CHITTY_VERSION,
    PROJECT_NAME_RE,
    agent_command_warnings,
    check_project_owner,
    config_source,
    configured_workflow,
    find_root,
    inbox_path,
    load_repo_config,
    registered_projects,
    require_runner,
    search_root,
    setup_version_warning,
    user_contexts_path,
    version_key,
)
from chitty.errors import NO_NEXT_TICKET_EXIT, ChittyError, NoNextTicket, ProvisionalOffMain
from chitty.ids import TaskId
from chitty.import_backlog import import_directory
from chitty.inbox import dismiss as dismiss_suggestions
from chitty.inbox import (
    insist as send_request,
)
from chitty.inbox import (
    list_observations,
    list_waiting,
    similar_for_repo,
    suggestion_id,
    suggestion_warning,
    withdraw,
)
from chitty.inbox import pull as pull_suggestions
from chitty.inbox import suggest as send_suggestion
from chitty.model import (
    ACCEPTANCE_CRITERIA,
    DEFAULT_LIST_STATUSES,
    DIFFICULTIES,
    FIELD_ORDER,
    HISTORY,
    QUESTIONS,
    SECTION_ORDER,
    STATUS_GLYPHS,
    STATUS_LABELS,
    STATUSES,
    SectionName,
    SectionsInput,
    format_label,
    label_summary,
    parse_label,
    parse_owner,
    parse_sections_file,
)
from chitty.mr import publish as publish_mr
from chitty.page import serve as serve_page
from chitty.planning import join_session, run_plan, validate_plan_config
from chitty.run import (
    RUN_LOOP_PAUSE_SECONDS,
    RunInterrupted,
    apply_recalls,
    cold_read,
    create_worktree,
    land_branch,
    run_loop,
    run_with_plan_fallback,
    write_idle_summary,
)
from chitty.run import run as run_next
from chitty.selection import (
    BRANCH_CHANGE_GLYPH,
    BROKEN_DEPENDENCY_GLYPH,
    CONFLICT_GLYPH,
    NEEDS_HUMAN_ORDER,
)
from chitty.store import (
    Change,
    Edit,
    ProjectIdentity,
    Repo,
    StoredTask,
    _default_project,  # pyright: ignore[reportPrivateUsage]
    blocker_reason,
    blocker_rows,
    blocking_ids_for,
    branch_worktree,
    dependency_reason,
    epic_groups,
    eventual_queue,
    guide,
    init_branch_advice,
    init_from_cli,
    init_removed_context_keys,
    list_marker,
    list_tasks,
    next_action,
    next_queue,
    ordered,
    renumbered_dict,
    repository_guide,
    require_writable,
    resolve_add_target,
    skip_reason,
    summary_sections,
)
from chitty.upgrade import check_for_upgrade

SUMMARY_HOURS = 24
SUMMARY_MAX_HOURS = 8784
RUNNER_COMMANDS = ("run", "next")


class _Command(click.Command):
    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        remaining = super().parse_args(ctx, args)
        ctx.meta["call_options"] = [
            max(param.opts + param.secondary_opts, key=len)
            for param in self.params
            if isinstance(param, click.Option)
            and ctx.get_parameter_source(param.name) == click.core.ParameterSource.COMMANDLINE
        ]
        return remaining


class RunCommand(_Command):
    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if "--" in args:
            index = args.index("--")
            filters, agent_args = args[:index], args[index + 1 :]
        else:
            filters, agent_args = args, []
        remaining = super().parse_args(ctx, filters)
        ctx.args = agent_args
        return remaining


class CriteriaOrderCommand(_Command):
    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        _, _, order = self.make_parser(ctx).parse_args(args.copy())
        ctx.meta["criteria_order"] = [param.name for param in order]
        return super().parse_args(ctx, args)


def _ordered_criteria(values: tuple[str, ...], files: tuple[TextIO, ...]) -> tuple[str, ...]:
    inline = iter(values)
    streams = iter(files)
    result: list[str] = []
    for name in click.get_current_context().meta["criteria_order"]:
        if name in ("criteria", "ac"):
            value = next(inline)
            result.append(sys.stdin.read() if value == "-" else value)
        elif name == "ac_file":
            result.append(next(streams).read())
    return tuple(result)


def _tickets_workflow() -> bool:
    """Keep runner commands visible when config is absent or cannot be read."""
    try:
        return configured_workflow(Path.cwd()) == "tickets"
    except ChittyError:
        return False


# Commands agents guess that do not exist, mapped to the one they wanted.
COMMAND_HINTS = {"update": "edit", "status": "edit ID --status STATUS"}


class _NestedGroup(click.Group):
    command_class = _Command

    def resolve_command(
        self, ctx: click.Context, args: list[str]
    ) -> tuple[str | None, click.Command | None, list[str]]:
        if args[0] not in self.commands:
            ctx.meta["call_command"] = None
            ctx.meta["call_unknown"] = True
        name, command, rest = super().resolve_command(ctx, args)
        if name is not None:
            ctx.meta["call_command"] = f"{ctx.meta['call_command']} {name}"
        return name, command, rest


class _Group(click.Group):
    command_class = _Command
    group_class = _NestedGroup

    def resolve_command(
        self, ctx: click.Context, args: list[str]
    ) -> tuple[str | None, click.Command | None, list[str]]:
        if args[0] in self.commands or args[0] in COMMAND_HINTS:
            ctx.meta["call_command"] = args[0]
        else:
            ctx.meta["call_unknown"] = True
        if not ctx.resilient_parsing:
            try:
                require_writable(args[0])
            except ChittyError as error:
                raise click.ClickException(str(error)) from error
        return super().resolve_command(ctx, args)

    def list_commands(self, ctx: click.Context) -> list[str]:
        names = super().list_commands(ctx)
        return (
            [name for name in names if name not in RUNNER_COMMANDS]
            if _tickets_workflow()
            else names
        )

    def get_command(self, ctx: click.Context, cmd_name: str) -> click.Command | None:
        if cmd_name in COMMAND_HINTS:
            raise click.UsageError(
                f"no command '{cmd_name}'; use `chitty {COMMAND_HINTS[cmd_name]}`", ctx
            )
        if cmd_name in RUNNER_COMMANDS and _tickets_workflow():
            root = find_root(Path.cwd())
            try:
                require_runner(load_repo_config(root), cmd_name)
            except ChittyError as error:
                raise click.ClickException(str(error)) from error
        return super().get_command(ctx, cmd_name)

    def invoke(self, ctx: click.Context) -> Any:
        started = datetime.now(UTC)
        project = call_project()
        clock = time.monotonic()
        exit_code = 0
        error_name = None
        try:
            if user_contexts_path().exists():
                click.echo("warning: contexts.toml is ignored; use chitty suggest", err=True)
            try:
                return super().invoke(ctx)
            except NoNextTicket as error:
                if ctx.invoked_subcommand == "run":
                    write_idle_summary(_repo(warn_setup_version=False).root, str(error))
                click.echo(str(error), err=True)
                ctx.exit(NO_NEXT_TICKET_EXIT)
            except ChittyError as error:
                raise click.ClickException(str(error)) from error
        except BaseException as error:
            original = error
            if isinstance(error, click.exceptions.Exit) and isinstance(
                error.__context__, NoNextTicket
            ):
                original = error.__context__
            elif isinstance(error, click.ClickException) and isinstance(
                error.__cause__, ChittyError
            ):
                original = error.__cause__
            if isinstance(error, click.exceptions.Exit):
                exit_code = error.exit_code
            elif isinstance(error, SystemExit):
                exit_code = (
                    error.code if isinstance(error.code, int) else (0 if error.code is None else 1)
                )
            elif isinstance(error, click.ClickException):
                exit_code = error.exit_code
            else:
                exit_code = 1
            if exit_code:
                error_name = (
                    "NoSuchCommand"
                    if ctx.meta.get("call_unknown") and isinstance(error, click.UsageError)
                    else type(original).__name__
                )
            raise
        finally:
            record_call(
                project=project,
                front_end="cli",
                command=ctx.meta.get("call_command"),
                options=ctx.meta.get("call_options", []),
                exit_code=exit_code,
                error=error_name,
                started=started,
                seconds=time.monotonic() - clock,
            )


@click.group(cls=_Group)
@click.version_option(version=CHITTY_VERSION, prog_name="chitty")
def cli() -> None:
    """Markdown-native task tracker for humans and coding agents.

    Tasks are markdown files under chitty/<context>/. IDs are PREFIX-N
    (e.g. TASK-13); a bare number means the default context.

    Coding agents: run `chitty guide` for how to work with chitty.
    """


@cli.command()
@click.argument("branch", required=False)
@click.option("--clear", is_flag=True, help="Return to the configured main branch.")
def target(branch: str | None, clear: bool) -> None:
    """Show or set the working base branch in the main checkout."""
    if branch is not None and clear:
        raise click.UsageError("BRANCH and --clear cannot be combined")
    repo = _repo()
    if branch is None and not clear:
        click.echo(git.local_target(repo.root) or "none")
        return
    created = repo.set_target(branch)
    if created:
        click.echo(f"created branch {branch} from {repo.config.main_branch}", err=True)


@cli.command()
def mr() -> None:
    """Push the target and open or update its pull request.

    Run only when the person or a ticket explicitly says to.
    """
    repo = _repo()
    click.echo(publish_mr(repo.root, repo.config.main_branch, repo.config.mr_check_command))


@cli.command()
def serve() -> None:
    """Serve the local planning page."""
    serve_page()


@cli.command()
@click.argument("task_id")
def join(task_id: str) -> None:
    """Join a planning session with the terminal attached."""
    raise SystemExit(join_session(_repo(), task_id))


@cli.command()
@click.option("--hours", type=click.IntRange(1, SUMMARY_MAX_HOURS), default=SUMMARY_HOURS)
def summary(hours: int) -> None:
    """Show which tickets changed status in the last N hours, by status."""
    sections = summary_sections(_repo().all_tasks(), datetime.now(UTC), hours)
    if not sections:
        click.echo(f"nothing changed in the last {hours} hours")
        return
    blocks: list[str] = []
    for status, lines in sections:
        rows = [
            f"  {line.id}  {line.title}{' (new)' if line.new else ''}  "
            f"{line.when:%H:%M} {line.actor}"
            for line in lines
        ]
        blocks.append("\n".join([f"{status} ({len(lines)})", *rows]))
    click.echo("\n\n".join(blocks))


def main() -> None:
    try:
        os.getcwd()
    except FileNotFoundError:
        click.echo(
            "Error: the current directory no longer exists; "
            "change to another directory and run the command again",
            err=True,
        )
        raise SystemExit(1) from None
    try:
        cli()
    finally:
        if "_CHITTY_COMPLETE" not in os.environ:
            check_for_upgrade()


json_option = click.option("--json", "as_json", is_flag=True, help="Print JSON.")
mode_option = click.option(
    "--mode",
    "modes",
    type=click.Choice(["work", "review"]),
    multiple=True,
    help="Choose only tickets to work (doing, todo) or review. Repeat to allow both.",
)


def _complete_project(
    ctx: click.Context, parameter: click.Parameter, incomplete: str
) -> list[CompletionItem]:
    return [CompletionItem(name) for name in registered_projects() if name.startswith(incomplete)]


def _complete_task_id(
    _ctx: click.Context | None, _param: click.Parameter | None, incomplete: str
) -> list[CompletionItem]:
    try:
        tasks = _repo().all_tasks()
    except ChittyError:
        return []
    return [
        CompletionItem(str(task.id))
        for task in sorted(tasks, key=lambda task: (task.archived, str(task.id)))
        if str(task.id).lower().startswith(incomplete.lower())
    ]


def _repo(*, warn_setup_version: bool = True) -> Repo:
    repo = Repo.open(find_root(Path.cwd()))
    if warn_setup_version:
        recorded = repo.config.chitty_version
        warning = setup_version_warning(recorded, CHITTY_VERSION)
        if warning and git.is_linked_worktree(repo.root):
            try:
                stale = recorded is None or version_key(recorded) < version_key(CHITTY_VERSION)
            except ChittyError:
                stale = False
            if stale:
                warning = None
        if warning:
            click.echo(f"warning: {warning}", err=True)
    return repo


def _print_json(data: Any) -> None:
    click.echo(json.dumps(data, indent=2, ensure_ascii=False))


def _report(change: Change, as_json: bool, verb: str) -> None:
    """Print the result of a write."""
    if as_json:
        _print_json(change.task.as_dict())
    elif change.paths:
        actor_name = f" actor {change.actor}" if change.actor else ""
        click.echo(f"{verb} {change.task.id} {change.task.path}{actor_name}")
    else:
        click.echo(f"unchanged {change.task.id}")


def _text(value: str | None, file: TextIO | None, name: str) -> str | None:
    if value is not None and file is not None:
        raise click.UsageError(f"give --{name} or --{name}-file, not both")
    return file.read() if file is not None else value


def _stdin_text(
    value: str | None, file: TextIO | None, name: str
) -> tuple[str | None, TextIO | None]:
    if value == "-":
        if file is not None:
            raise click.UsageError(f"give --{name} or --{name}-file, not both")
        return None, sys.stdin
    return value, file


def reads_stdin(name: str) -> bool:
    return name in {"<stdin>", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"}


def _check_stdin_files(
    *,
    note_stdin_count: int = 0,
    ac_stdin_count: int = 0,
    ac_files: tuple[TextIO, ...] = (),
    set_ac_files: tuple[TextIO, ...] = (),
    question_files: tuple[TextIO, ...] = (),
    answer_files: tuple[TextIO, ...] = (),
    **files: TextIO | None,
) -> None:
    names = [
        f"--{name.replace('_', '-')}"
        for name, file in files.items()
        if file is not None and reads_stdin(file.name)
    ]
    names.extend(["--note-file"] * note_stdin_count)
    names.extend(["--ac-file"] * (ac_stdin_count + sum(reads_stdin(f.name) for f in ac_files)))
    names.extend("--set-ac-file" for f in set_ac_files if reads_stdin(f.name))
    names.extend("--question-file" for f in question_files if reads_stdin(f.name))
    names.extend("--answer-file" for f in answer_files if reads_stdin(f.name))
    if len(names) > 1:
        raise click.UsageError(
            f"only one file option can read stdin: {', '.join(names)}; "
            "put the other texts in files, or use `--sections-file -`"
        )


def _sections(file: TextIO | None, options: dict[str, tuple[str, str, bool]]) -> SectionsInput:
    sections = parse_sections_file(file.read()) if file is not None else SectionsInput()
    for field, (name, option, conflict) in options.items():
        if getattr(sections, field) and conflict:
            raise click.UsageError(f"## {name} in --sections-file conflicts with {option}")
    return sections


def _interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def _prompt_identity(directory: Path) -> ProjectIdentity | None:
    source = config_source(directory)
    config = load_repo_config(directory) if source is not None else None
    if config is not None and config.title is not None:
        return None
    if not _interactive():
        click.echo("run chitty init in a terminal to set the project title and ticket prefix")
        return None
    existing = config.project if config else None
    default = existing or _default_project(directory.name)
    while True:
        project = click.prompt("Project slug", default=default)
        if existing and project != existing:
            click.echo("renaming a project is not supported")
        elif not PROJECT_NAME_RE.fullmatch(project):
            click.echo(
                "project must use lowercase letters, digits, '.', '_' or '-' "
                "and start/end alphanumeric"
            )
        else:
            try:
                check_project_owner(project, directory)
            except ChittyError as error:
                click.echo(str(error))
            else:
                break
    while True:
        title = click.prompt(
            "Project title", default=project.replace("-", " ").replace("_", " ").title()
        )
        if title.strip():
            break
        click.echo("title must not be blank")
    context = config.contexts[config.default_context] if config else None
    current = context.prefix if context else "TASK"
    old = list(context.old_prefixes) if context else []
    taken = frozenset(
        {"TASK", "REQ", *old}
        | {
            prefix
            for prefix, projects in shared_state.project_prefixes().items()
            if any(name != project for name in projects)
        }
    )
    group = frozenset(
        path.name for path in directory.parent.iterdir() if path != directory and path.is_dir()
    )
    if current not in taken:
        prefix_default = current
    else:
        try:
            prefix_default = ids.suggest_prefix(title, taken, group)
        except ChittyError:
            prefix_default = None
    while True:
        prefix = click.prompt("Ticket prefix", default=prefix_default)
        if not ids.PREFIX_RE.fullmatch(prefix):
            click.echo("prefix must be upper-case letters only")
        elif prefix != current and prefix in taken:
            click.echo("prefix is reserved or already taken")
        else:
            break
    if prefix != current:
        old.append(current)
    return ProjectIdentity(project, title, prefix, old)


@cli.command()
@click.option(
    "--autocommit",
    "enable_autocommit",
    is_flag=True,
    help="Enable autocommit and commit this clean setup change.",
)
@click.option("--workflow", type=click.Choice(["tickets", "runner"]))
@click.option("--no-push-tickets", is_flag=True, help="Do not push Chitty ticket files.")
def init(enable_autocommit: bool, workflow: str | None, no_push_tickets: bool) -> None:
    """Create or upgrade Chitty configuration and agent instructions."""
    removed = init_removed_context_keys(Path.cwd())
    identity = _prompt_identity(Path.cwd())
    paths = init_from_cli(
        Path.cwd(),
        enable_autocommit,
        workflow=workflow,
        no_push_tickets=no_push_tickets,
        identity=identity,
    )
    config = load_repo_config(Path.cwd())
    if workflow == "runner" and not config.review:
        click.echo(f"reviews stay off until review = true is set in {config_source(Path.cwd())}")
    for warning in agent_command_warnings(config.agent_command, config.agent_commands):
        click.echo(f"warning: {warning}", err=True)
    if not paths:
        click.echo("already up to date")
    for path in paths:
        if config.project and path == inbox_path(config.project):
            click.echo(
                f"project {config.project} registered on this machine; "
                f"chitty forget {config.project} removes it"
            )
        else:
            click.echo(f"updated {path}")
    for key in removed:
        click.echo(f"removed {key} (ignored since contexts were removed)")
    if advice := init_branch_advice(Path.cwd()):
        click.echo(advice, err=True)


@cli.command()
@click.argument("project")
def forget(project: str) -> None:
    """Remove a project's machine-local registration.

    A subsequent main-checkout init or whole-repository check records it again.
    """
    from chitty.shared_state import forget_project

    for removed in forget_project(project):
        click.echo(f"removed {removed}")


@cli.command()
def land() -> None:
    """Land a plan or task branch."""
    click.echo(f"landed {land_branch(_repo())}")


@cli.command()
def pull() -> None:
    """Explain the replacement for the former inbox-import command."""
    raise click.UsageError(
        "run `chitty inbox --pull`, then re-run `chitty init` to refresh the guide"
    )


def _print_similar(items: list[dict[str, str]]) -> None:
    for item in items:
        click.echo(f"  similar: {item['id']} ({item['status']}) {item['title']}")


@cli.command()
@click.argument("project", required=False, shell_complete=_complete_project)
@click.option("--pull", "import_suggestions", is_flag=True, help="Import waiting suggestions.")
@click.option("--id", "ids", multiple=True, help="Select this inbox ID (repeatable).")
@click.option("--dismiss", help="Dismiss selected suggestions with this reason.")
@click.option("--observations", is_flag=True, help="List observations instead of suggestions.")
@json_option
def inbox(
    project: str | None,
    import_suggestions: bool,
    ids: tuple[str, ...],
    dismiss: str | None,
    observations: bool,
    as_json: bool,
) -> None:
    """List waiting suggestions, or import them with --pull."""
    if ids and not import_suggestions and dismiss is None:
        raise click.UsageError("--id requires --pull or --dismiss")
    if dismiss is not None:
        if not ids or import_suggestions:
            raise click.UsageError("--dismiss requires --id and cannot be combined with --pull")
        repo = _repo()
        click.echo(f"actor {actor()}")
        for ident in dismiss_suggestions(
            repo, ids, dismiss, observations=observations, project=project
        ):
            click.echo(f"dismissed {ident}")
        return
    if import_suggestions and observations:
        raise click.UsageError(
            "observations never become tickets; file one with chitty add if needed, then run "
            "chitty inbox --observations --id ID --dismiss REASON"
        )
    if import_suggestions:
        repo = _repo()
        click.echo(f"actor {actor()}")
        result = pull_suggestions(repo, ids, project=project)
        task_ids = result.task_ids
        if task_ids:
            for task_id in task_ids:
                click.echo(f"pulled {task_id}")
                task = repo.find(repo.resolve(task_id)).task
                text = f"{task.frontmatter.title}\n{task.section('Description') or ''}"
                _print_similar(similar_for_repo(repo, text, task_ids))
        elif not result.skipped:
            click.echo("no suggestions waiting", err=True)
        for ident, message in result.skipped.items():
            click.echo(f"{ident}: {message}", err=True)
        if result.skipped:
            raise click.exceptions.Exit(1)
        return
    target = project if project is not None else _repo()
    items = list_observations(target) if observations else list_waiting(target)
    if as_json:
        _print_json(items)
    elif items:
        for item in items:
            if item.get("kind") in ("request", "claimed"):
                click.echo(f"{item['kind']} {item['id']} from {item['from']}  {item['title']}")
                continue
            click.echo(f"{item['id']}  {item['origin']}  {item['created']}  {item['title']}")
            if "similar" in item:
                _print_similar(cast(list[dict[str, str]], item["similar"]))
        if not observations and project is None:
            click.echo("run `chitty inbox --pull` in a plan worktree to import them", err=True)
    else:
        click.echo("no observations" if observations else "no suggestions waiting", err=True)


@cli.command()
@click.argument("ids", nargs=-1)
@click.option("--json", "as_json", is_flag=True)
def requests(ids: tuple[str, ...], as_json: bool) -> None:
    """Show the status of sent requests."""
    from chitty.shared_state import request_status, sent_requests

    repo = _repo()
    if not repo.config.project:
        raise ChittyError("this repository has no project name")
    records = (
        [request_status(ident) for ident in ids] if ids else sent_requests(repo.config.project)
    )
    if as_json:
        _print_json(records)
        return
    for record in records:
        ticket = record["ticket"]
        status = f"{ticket['id']} {ticket['status']}" if ticket else record["state"]
        click.echo(f"{record['id']} {record['to']} {status} {record['title']}")
        if ticket and ticket["summary"]:
            click.echo(f"  summary: {ticket['summary']}")


@cli.command()
@click.argument("project", shell_complete=_complete_project)
@click.argument("title")
@click.option("-d", "--description")
@click.option("--description-file", type=click.File(encoding="utf-8"))
def insist(
    project: str, title: str, description: str | None, description_file: TextIO | None
) -> None:
    """Send a request to another project.

    Summarise the need, why, and evidence (error, command, what it blocks).
    Leave planning, criteria and design to the receiver.
    """
    description, description_file = _stdin_text(description, description_file, "description")
    _check_stdin_files(description_file=description_file)
    description = _text(description, description_file, "description")
    ident = send_request(_repo(), project, title, description)
    click.echo(ident)
    click.echo(f"add it with: chitty edit <your ticket> --depends-on {ident}")


@cli.command()
@click.argument("project", shell_complete=_complete_project)
@click.argument("title", required=False)
@click.option("--withdraw", "withdraw_id", help="Withdraw a waiting suggestion by ID.")
@click.option("-d", "--description")
@click.option(
    "--description-file",
    type=click.File(encoding="utf-8"),
    help="Read description from a file ('-' for stdin).",
)
@click.option("--task", help="Task ID being worked on.")
@click.option("--create", is_flag=True, help="Create an inbox for a non-Chitty project.")
@click.option("--observation", is_flag=True, help="Record an observation instead of a suggestion.")
def suggest(
    project: str,
    title: str | None,
    description: str | None,
    description_file: TextIO | None,
    task: str | None,
    create: bool,
    observation: bool,
    withdraw_id: str | None,
) -> None:
    """Send a suggestion to a registered project or an explicit local path.

    PROJECT is a registered name unless it contains `/`, is `.`, or starts with
    `~` or `.`; paths resolve their Chitty configuration before sending.

    Summarise the need, why, and evidence (error, command, what it blocks).
    Leave planning, criteria and design to the receiver.
    """
    if withdraw_id is not None:
        if (
            any(value is not None for value in (title, description, description_file, task))
            or create
            or observation
        ):
            raise click.UsageError("--withdraw cannot be combined with suggestion options or TITLE")
        path = withdraw(project, withdraw_id)
        click.echo(f"withdrew {suggestion_id(path)} {path}")
        return
    if title is None:
        raise click.UsageError("missing TITLE")
    description, description_file = _stdin_text(description, description_file, "description")
    _check_stdin_files(description_file=description_file)
    description = _text(description, description_file, "description")
    path = send_suggestion(
        project, title, description, create, Path.cwd(), task, observation=observation
    )
    click.echo(f"{suggestion_id(path)}  {path}")
    if warning := suggestion_warning(project, path, observation):
        click.echo(warning, err=True)


@cli.group("import")
def import_() -> None:
    """Import tasks from another tracker."""


@import_.command("backlog-md")
@click.option("--keep-source", is_flag=True, help="Leave all imported source files in place.")
def import_backlog_md(keep_source: bool) -> None:
    """Convert the local backlog/ directory and remove its imported sources.

    Refuses to run unless the Git working tree is clean, untracked files
    included, so Git history can restore anything the import removes.
    """
    repo = _repo()
    selected = repo.context(repo.config.default_context)
    if repo.tasks(selected, "all"):
        raise ChittyError(f"{selected.name} already contains tasks; refusing to import")
    source = repo.root / "backlog"
    if not source.is_dir():
        raise ChittyError(f"{source} does not exist")
    for report in import_directory(source, repo, selected, repo.root / "AGENTS.md", keep_source):
        click.echo(report)


def _owner_option(ctx: click.Context, param: click.Parameter, value: str | None) -> str | None:
    return parse_owner(value) if value is not None else None


@cli.command(cls=CriteriaOrderCommand)
@click.argument("title")
@click.option("-d", "--description", help="The Description section (required except for backlog).")
@click.option(
    "--description-file",
    type=click.File(encoding="utf-8"),
    help="Read description from a file ('-' for stdin).",
)
@click.option(
    "-s",
    "--status",
    type=click.Choice(STATUSES),
    help="Default: to-plan with runner, todo with tickets.",
)
@click.option("--ac", "criteria", multiple=True, help="Acceptance criterion (repeatable).")
@click.option(
    "--ac-file",
    type=click.File(encoding="utf-8"),
    multiple=True,
    help="Read one criterion per file ('-' for stdin; repeatable).",
)
@click.option("-l", "--label", "labels", multiple=True, help="Label (repeatable).")
@click.option("-p", "--priority")
@click.option("--due", help="ISO date (YYYY-MM-DD).")
@click.option("--difficulty", type=click.Choice(DIFFICULTIES))
@click.option(
    "--owner", callback=_owner_option, help="Owner name or @name: human, a name, an agent."
)
@click.option("--depends-on", multiple=True, help="Task ID this is blocked on (repeatable).")
@click.option("--note", "notes", multiple=True, help="Append a paragraph to Notes (repeatable).")
@click.option(
    "--note-file",
    type=click.File(encoding="utf-8"),
    help="Read a note from a file ('-' for stdin).",
)
@click.option(
    "--sections-file",
    type=click.File(encoding="utf-8"),
    help="Read sections from a file ('-' for stdin).",
)
@json_option
def add(
    title: str,
    description: str | None,
    description_file: TextIO | None,
    status: str | None,
    criteria: tuple[str, ...],
    ac_file: tuple[TextIO, ...],
    labels: tuple[str, ...],
    priority: str | None,
    due: str | None,
    difficulty: str | None,
    owner: str | None,
    depends_on: tuple[str, ...],
    notes: tuple[str, ...],
    note_file: TextIO | None,
    sections_file: TextIO | None,
    as_json: bool,
) -> None:
    """Create a task in the default context (runner: to-plan; tickets: todo).

    Use `chitty suggest` to send work to another repository.
    """
    description, description_file = _stdin_text(description, description_file, "description")
    _check_stdin_files(
        description_file=description_file,
        note_file=note_file,
        note_stdin_count=notes.count("-"),
        ac_stdin_count=criteria.count("-"),
        ac_files=ac_file,
        sections_file=sections_file,
    )
    sections = _sections(
        sections_file,
        {
            "description": (
                "Description",
                "--description/--description-file",
                description is not None or description_file is not None,
            ),
            "criteria": ("Acceptance Criteria", "--ac/--ac-file", bool(criteria or ac_file)),
            "note": ("Notes", "--note/--note-file", bool(notes or note_file)),
            "plan": ("Plan", "add (edit only)", True),
            "summary": ("Summary", "add (edit only)", True),
            "questions": ("Questions", "add (edit only)", True),
        },
    )
    criteria = (*_ordered_criteria(criteria, ac_file), *sections.criteria)
    notes = tuple(sys.stdin.read() if note == "-" else note for note in notes)
    description = sections.description or _text(description, description_file, "description")
    if sections.note is not None:
        notes = (*notes, sections.note)
    root = search_root(Path.cwd())
    target = resolve_add_target(Repo.open(root) if root else None)
    if description is None and status != "backlog":
        raise click.UsageError("--description is required unless --status backlog")
    fields = {
        "status": status,
        "labels": list(dict.fromkeys(labels)),
        "priority": priority,
        "due": due,
        "difficulty": difficulty,
        "owner": owner,
        "depends_on": list(depends_on),
    }
    if note_file is not None:
        notes = (*notes, note_file.read())
    change = target.repo.add(
        target.context, title, description, criteria, fields, date.today(), notes
    )
    _report(change, as_json, "added")
    if not as_json:
        if status is None and change.task.task.frontmatter.status == "to-plan":
            click.echo(
                "In to-plan, waiting for a planner; chitty guide plan explains how to plan it now.",
                err=True,
            )
        for warning in change.warnings:
            click.echo(warning)


def _due_before_option(
    ctx: click.Context, param: click.Parameter, value: str | None
) -> date | None:
    if value is None:
        return None
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
        return parsed
    except ValueError:
        raise click.BadParameter(f"{value!r}: expected YYYY-MM-DD", ctx=ctx, param=param) from None


def classify_filter_tokens(
    tokens: tuple[str, ...], owner: str | None, labels: tuple[str, ...]
) -> tuple[str | None, tuple[str, ...]]:
    """Merge positional filters with their option equivalents."""
    owner = parse_owner(owner) if owner is not None else None
    merged = list(map(parse_label, labels))
    for token in tokens:
        if token.startswith("@"):
            candidate = parse_owner(token)
            if owner is not None and owner != candidate:
                raise click.UsageError(f"conflicting owners: {owner!r} and {candidate!r}")
            owner = candidate
        elif token.startswith(("+", "#")) or ":" in token:
            merged.append(parse_label(token))
        else:
            raise click.UsageError(
                f"invalid filter {token!r}; expected @owner, +label, #label or key:value"
            )
    return owner, tuple(dict.fromkeys(merged))


@cli.command("list")
@click.argument("tokens", nargs=-1)
@click.option(
    "-s",
    "--status",
    "statuses",
    multiple=True,
    type=click.Choice(STATUSES),
    help=(
        "Status to include (repeatable; defaults to to-plan, planning, cold-read, to-approve, "
        "todo, doing, "
        "blocked, error, and review)."
    ),
)
@click.option("-l", "--label", "labels", multiple=True, help="Only tasks with every label.")
@click.option(
    "--owner",
    callback=_owner_option,
    help="Owner name or @name; human lists tickets awaiting a person.",
)
@click.option("--search", help="Case-insensitive match on title and body, including archives.")
@click.option("--due-before", callback=_due_before_option, help="Due strictly before YYYY-MM-DD.")
@click.option("--all", "all_", is_flag=True, help="Every status (archives only with search).")
@click.option("--blockers", is_flag=True, help="Show chain ends and the tickets they hold up.")
@click.option("--by-epic", is_flag=True, help="Group tickets by epic.")
@click.option(
    "--queue",
    is_flag=True,
    help="Tickets chitty run --loop will run, in order, with no more planning or fixes.",
)
@json_option
def list_(
    tokens: tuple[str, ...],
    statuses: tuple[str, ...],
    labels: tuple[str, ...],
    owner: str | None,
    search: str | None,
    due_before: date | None,
    all_: bool,
    blockers: bool,
    by_epic: bool,
    queue: bool,
    as_json: bool,
) -> None:
    """List tasks; filter with @owner, +label, #label or key:value tokens."""
    owner, labels = classify_filter_tokens(tokens, owner, labels)
    if owner == "human" and (statuses or all_ or queue):
        raise click.UsageError("--owner human cannot be combined with --status, --all or --queue")
    if queue:
        for option, enabled in (
            ("--status", statuses),
            ("--all", all_),
            ("--blockers", blockers),
            ("--by-epic", by_epic),
        ):
            if enabled:
                raise click.UsageError(f"--queue cannot be combined with {option}")
        repo = _repo()
        tasks = eventual_queue(repo)
        if not tasks:
            click.echo("nothing queued", err=True)
        elif as_json:
            _print_json([_list_json_entry(repo, task) for task in tasks])
        else:
            today = date.today()
            for task in tasks:
                click.echo(_plain_row(task, None, None, today))
        return
    if by_epic and (as_json or blockers):
        raise click.UsageError(
            f"--by-epic cannot be combined with {'--json' if as_json else '--blockers'}"
        )
    repo = _repo()
    selected = repo.discovered_contexts()
    selected_statuses = (
        NEEDS_HUMAN_ORDER
        if owner == "human"
        else (STATUSES if all_ else statuses or DEFAULT_LIST_STATUSES)
    )
    scope = "all" if search is not None and not blockers else "active"
    candidates = [task for context in selected for task in repo.tasks(context, scope)]
    tasks = list_tasks(
        candidates, selected_statuses, labels, owner, search, due_before, repo.config.priority_names
    )
    rows = blocker_rows(repo, tasks) if blockers else []
    tasks = (
        [task for task, _ in rows]
        if blockers
        else tasks
        if owner == "human"
        else ordered(tasks, selected_statuses, priorities=repo.config.priority_names)
    )
    if not tasks:
        click.echo(
            f"no tasks: contexts={','.join(context.name for context in selected)}; "
            f"statuses={','.join(selected_statuses)}",
            err=True,
        )
    if blockers:
        if as_json:
            _print_json(
                [
                    {
                        "id": str(task.id),
                        "status": task.task.frontmatter.status,
                        "title": task.task.frontmatter.title,
                        "priority": task.task.frontmatter.priority,
                        "holds_up": held,
                    }
                    for task, held in rows
                ]
            )
        else:
            for task, held in rows:
                fm = task.task.frontmatter
                click.echo(
                    f"{task.id} [{fm.status}] {fm.title} | holds up {len(held)}: {', '.join(held)}"
                )
        return
    groups = (
        epic_groups(tasks, {str(task.id): task for task in candidates if not task.archived})
        if by_epic
        else []
    )
    display_tasks = (
        [task for _, head, members in groups for task in ([head] if head else []) + members]
        if by_epic
        else tasks
    )
    if as_json:
        _print_json([_list_json_entry(repo, task) for task in tasks])
        return
    changes = [
        [change for change in repo.branch_changes(task.id) if change.branch != task.branch]
        for task in display_tasks
    ]
    width = max((len(str(t.id)) for t in display_tasks), default=0)
    show_priority = any(t.task.frontmatter.priority is not None for t in display_tasks)
    blocking = blocking_ids_for(repo)
    reasons = [list_marker(repo, stored) for stored in display_tasks]
    blocker_markers = [blocker_reason(repo, stored, blocking) for stored in display_tasks]
    terminal = _terminal_columns()
    today = date.today()
    if terminal is None:
        if tasks:
            if by_epic:
                details = {
                    str(t.id): (r, b)
                    for t, r, b in zip(display_tasks, reasons, blocker_markers, strict=True)
                }
                sections: list[str] = []
                for value, head, members in groups:
                    name = (
                        f"{head.id} {head.task.frontmatter.title} [{head.task.frontmatter.status}]"
                        if head
                        else (f"epic:{value}" if value is not None else "no epic")
                    )
                    sections.append(f"## {name} ({len(members)})")
                    sections.extend(_plain_row(t, *details[str(t.id)], today) for t in members)
                click.echo("\n".join(sections))
            else:
                click.echo(plain_list(tasks, reasons, blocker_markers, today))
        for reason in reasons:
            if reason and reason.startswith((BROKEN_DEPENDENCY_GLYPH, CONFLICT_GLYPH)):
                click.echo(f"warning: {reason.split(' ', 1)[1]}", err=True)
        return
    show_markers = any(reasons)
    show_blockers = any(blocker_markers)

    def row(
        stored: StoredTask,
        reason: str | None,
        blocker: str | None,
        task_changes: object,
        indent: int,
    ) -> str:
        fm = stored.task.frontmatter
        line = f"{stored.id!s:<{width}}  {STATUS_GLYPHS[fm.status]} {STATUS_LABELS[fm.status]:<5}"
        if show_priority:
            line += f"  {_two_columns(repo.config.priority_glyphs.get(fm.priority or '', ''))}"
        if show_markers:
            line += f"  {_two_columns(reason.split()[0] if reason else '')}"
        if show_blockers:
            line += f"  {_two_columns(blocker or '')}"
        open_questions = bool(stored.task.open_questions)
        labels = [label for label in fm.labels if not label.startswith("owner:")]
        label_text = (
            "  " + label_summary(labels, open_questions=open_questions)
            if labels or open_questions
            else ""
        )
        due_text = f"  {_due_text(fm.due, today)}" if fm.due else ""
        branch_text = f" {BRANCH_CHANGE_GLYPH}" if task_changes else ""
        recall_text = f"  {reason.split(' ', 1)[1]}" if reason and reason.startswith("↩ ") else ""
        room = (
            _list_width(repo.config.list_width, terminal)
            - indent
            - _columns(line)
            - 2
            - _columns(label_text)
            - _columns(due_text)
            - _columns(branch_text)
            - _columns(recall_text)
        )
        return f"{line}  {_shorten(fm.title, room)}{label_text}{due_text}{branch_text}{recall_text}"

    details = {
        str(t.id): (r, b, c)
        for t, r, b, c in zip(display_tasks, reasons, blocker_markers, changes, strict=True)
    }
    if by_epic:
        for value, head, members in groups:
            click.echo(
                row(head, *details[str(head.id)], 0)
                if head
                else (f"epic:{value}" if value is not None else "no epic")
            )
            for member in members:
                click.echo("  " + row(member, *details[str(member.id)], 2))
    else:
        for task in tasks:
            click.echo(row(task, *details[str(task.id)], 0))
    for reason in reasons:
        if reason and reason.startswith((BROKEN_DEPENDENCY_GLYPH, CONFLICT_GLYPH)):
            click.echo(f"warning: {reason.split(' ', 1)[1]}", err=True)


def _list_json_entry(repo: Repo, task: StoredTask) -> dict[str, Any]:
    changes = (change for change in repo.branch_changes(task.id) if change.branch != task.branch)
    return {
        **task.as_dict(),
        "skipped": skip_reason(repo, task),
        "changed_on": [{"branch": c.branch, "status": c.status} for c in changes],
    }


def _due_text(due: date, today: date) -> str:
    return f"{'overdue' if due < today else 'due'} {due.isoformat()}"


def plain_list(
    tickets: list[StoredTask], markers: list[str | None], blockers: list[str | None], today: date
) -> str:
    lines: list[str] = []
    for status in dict.fromkeys(ticket.task.frontmatter.status for ticket in tickets):
        group = [
            (ticket, marker, blocker)
            for ticket, marker, blocker in zip(tickets, markers, blockers, strict=True)
            if ticket.task.frontmatter.status == status
        ]
        lines.append(f"## {status} ({len(group)})")
        for ticket, marker, blocker in group:
            lines.append(_plain_row(ticket, marker, blocker, today))
    return "\n".join(lines)


def _plain_row(ticket: StoredTask, marker: str | None, blocker: str | None, today: date) -> str:
    fm = ticket.task.frontmatter
    fields: list[str] = []
    if fm.priority is not None:
        fields.append(f"priority: {fm.priority}")
    if marker:
        fields.append(marker.split(" ", 1)[1])
    if blocker:
        fields.append("blocking")
    count = len(ticket.task.open_questions)
    if count:
        fields.append(f"{count} open question{'s' if count != 1 else ''}")
    if fm.labels:
        fields.append(f"labels: {' '.join(sorted(map(format_label, fm.labels)))}")
    if fm.due:
        kind, value = _due_text(fm.due, today).split(" ")
        fields.append(f"{kind}: {value}")
    return f"{ticket.id} {fm.title}" + "".join(f" | {field}" for field in fields)


def _terminal_columns() -> int | None:
    return shutil.get_terminal_size().columns if sys.stdout.isatty() else None


def _list_width(setting: int, terminal: int | None) -> int:
    return setting if terminal is None else min(setting, terminal)


def _columns(text: str) -> int:
    """Return how many terminal columns text takes, counting emoji as two."""
    total = 0
    for char in text:
        if char == "\ufe0f":
            total += 1  # turns the preceding narrow symbol into a wide emoji
        elif unicodedata.east_asian_width(char) in {"W", "F"}:
            total += 2
        elif not unicodedata.combining(char):
            total += 1
    return total


def _two_columns(glyph: str) -> str:
    """Pad a glyph, or nothing, to two terminal columns."""
    return glyph + " " * (2 - _columns(glyph))


def _shorten(title: str, room: int) -> str:
    """Cut a title to fit in room columns, ending it with an ellipsis when cut."""
    if _columns(title) <= room:
        return title
    shortened = ""
    for char in title:
        if _columns(shortened + char) > room - 1:
            break
        shortened += char
    return shortened.rstrip() + "…"


@cli.command("next")
@click.argument("tokens", nargs=-1)
@click.option("-l", "--label", "labels", multiple=True, help="Only tickets with every label.")
@click.option(
    "--owner",
    callback=_owner_option,
    help="Choose an agent's tickets (name or @name), or human for tickets waiting on the person.",
)
@click.option("--count", type=click.IntRange(min=1), help="List up to this many queued tickets.")
@mode_option
@json_option
def next_(
    tokens: tuple[str, ...],
    modes: tuple[Literal["work", "review"], ...],
    as_json: bool,
    owner: str | None,
    count: int | None,
    labels: tuple[str, ...],
) -> None:
    """Print the next ticket; filter with @owner, +label, #label or key:value."""
    owner, labels = classify_filter_tokens(tokens, owner, labels)
    if count is not None:
        queue = next_queue(_repo(), modes=modes, owner=owner, count=count, labels=labels)
        if as_json:
            _print_json([ticket.as_dict() for ticket in queue])
        else:
            for ticket in queue:
                click.echo(f"{ticket.action.mode} {ticket.action.id} {ticket.title}")
        return
    action = next_action(_repo(), modes=modes, owner=owner, labels=labels)
    if as_json:
        _print_json(action.as_dict())
    else:
        click.echo(f"{action.mode} {action.id}")


@cli.command("worktree")
@click.argument("kind", type=click.Choice(["task", "plan", "hotfix", "detached"]))
@click.argument("name", metavar="NAME", shell_complete=_complete_task_id)
@click.option(
    "--at", metavar="COMMIT", help="Starting commit for a detached worktree (default: main branch)."
)
def worktree(
    kind: Literal["task", "plan", "hotfix", "detached"], name: str, at: str | None
) -> None:
    """Create a worktree and run setup; reuse ticket and matching detached worktrees.

    Use plan for ticket edits only and hotfix for any other change.

    Review tickets are checked for uncommitted files, rebased onto main and
    checked for forbidden changes before setup, then run the configured check.
    Refusals leave the worktree. Detached worktrees are reused only at the
    requested commit, without cleaning; remove mismatches with
    git worktree remove --force PATH.
    """
    if at is not None and kind != "detached":
        raise click.UsageError("--at is only valid for detached worktrees")
    try:
        path = create_worktree(_repo(warn_setup_version=False), kind, name, at)
    except RunInterrupted as interrupted:
        click.echo(f"interrupted during {interrupted.phase}", err=True)
        raise click.exceptions.Exit(130) from None
    click.echo(path)


@cli.command("run", cls=RunCommand)
@click.argument("tokens", nargs=-1)
@click.option("-l", "--label", "labels", multiple=True, help="Only tickets with every label.")
@click.option("--ticket", metavar="ID", help="Run the next ticket, or the one named by --ticket.")
@click.option(
    "--owner", callback=_owner_option, help="Choose tickets owned by this agent (name or @name)."
)
@click.option("--agent", metavar="NAME", help="Use the named command from [agent_commands].")
@click.option("--errors", is_flag=True, help="Repair error tickets only.")
@click.option(
    "--loop",
    is_flag=True,
    help=(
        f"Run until idle; wait {RUN_LOOP_PAUSE_SECONDS} seconds between successful attempts. "
        "Stop on errors."
    ),
)
@click.option("--forever", is_flag=True, help="Loop even when idle, waiting between attempts.")
@click.option(
    "--mode",
    "modes",
    type=click.Choice(["work", "review", "plan"]),
    multiple=True,
    help="Repeat to select modes; review comes before work, then plan when idle.",
)
@click.pass_context
def run(
    ctx: click.Context,
    tokens: tuple[str, ...],
    ticket: str | None,
    owner: str | None,
    labels: tuple[str, ...],
    agent: str | None,
    errors: bool,
    loop: bool,
    forever: bool,
    modes: tuple[Literal["work", "review", "plan"], ...],
) -> None:
    """Run a ticket; filter with @owner or +label. Arguments after -- go to the agent."""
    owner, labels = classify_filter_tokens(tokens, owner, labels)
    if labels and (ticket is not None or errors or "plan" in modes):
        raise click.UsageError("--label cannot be combined with --ticket, --errors or --mode plan")
    if "plan" in modes and (owner is not None or errors or ticket is not None):
        raise click.UsageError("--mode plan cannot be combined with --owner, --errors or --ticket")
    if "plan" in modes and (agent is not None or ctx.args):
        raise click.UsageError("--mode plan cannot be combined with --agent or extra arguments")
    if errors and (ticket is not None or modes or owner is not None):
        raise click.UsageError("--errors cannot be combined with --ticket, --mode, or --owner")
    if (loop or forever) and ticket is not None:
        flag = "--forever" if forever else "--loop"
        raise click.UsageError(f"{flag} cannot be used with --ticket")
    try:
        if loop or forever:
            options: list[str] = []
            if owner is not None:
                options.extend(("--owner", owner))
            for label in labels:
                options.extend(("--label", label))
            if agent is not None:
                options.extend(("--agent", agent))
            if errors:
                options.append("--errors")
            for mode in modes:
                options.extend(("--mode", mode))
            if ctx.args:
                options.extend(("--", *ctx.args))
            raise click.exceptions.Exit(
                run_loop(_repo(warn_setup_version=False), tuple(options), forever=forever)
            )
        if "plan" in modes:
            work_modes = cast(
                tuple[Literal["work", "review"], ...],
                tuple(mode for mode in modes if mode != "plan"),
            )
            if not work_modes:
                repo = _repo(warn_setup_version=False)
                validate_plan_config(repo)
                apply_recalls(Repo.open(git.main_checkout(repo.root)))
                run_plan(repo)
                return
            result = run_with_plan_fallback(_repo(warn_setup_version=False), work_modes)
            if result is not None:
                click.echo(f"{result.action.id}: {result.old_status} → {result.new_status}")
            return
        work_modes = cast(tuple[Literal["work", "review"], ...], modes)
        result = run_next(
            _repo(warn_setup_version=False),
            ticket,
            tuple(ctx.args),
            agent=agent,
            modes=("errors",) if errors else work_modes,
            owner=owner,
            labels=labels,
        )
    except RunInterrupted as interrupted:
        click.echo(f"interrupted during {interrupted.phase}", err=True)
        raise click.exceptions.Exit(130) from None
    except KeyboardInterrupt:
        click.echo("interrupted while waiting for work", err=True)
        raise click.exceptions.Exit(130) from None
    click.echo(f"{result.action.id}: {result.old_status} → {result.new_status}")


@cli.command()
@click.argument(
    "task_ids", metavar="ID...", nargs=-1, required=True, shell_complete=_complete_task_id
)
@click.option("--history", is_flag=True, help="Show full history even when piped.")
@click.option(
    "--section",
    type=click.Choice(SECTION_ORDER, case_sensitive=False),
    help="Show one section body.",
)
@json_option
def show(
    task_ids: tuple[str, ...], as_json: bool, history: bool, section: SectionName | None
) -> None:
    """Show tasks, with acceptance criteria numbered."""
    if section is not None and as_json:
        raise click.UsageError("--section cannot be combined with --json")
    repo = _repo()
    stored_tasks = [repo.find_for_show(repo.resolve(task_id)) for task_id in task_ids]
    if section is not None:
        contents = [_format_section(stored, section) for stored in stored_tasks]
        if any(not content or not content.strip() for content in contents):
            raise click.ClickException(f"Section {section} is absent or empty")
        click.echo("\n\n".join(cast(list[str], contents)))
    else:
        results = [_show_task(repo, stored, as_json, history) for stored in stored_tasks]
        if as_json:
            _print_json(results[0] if len(results) == 1 else results)
        else:
            click.echo("\n\n".join(cast(list[str], results)))


def _show_task(
    repo: Repo, stored: StoredTask, as_json: bool, history: bool
) -> str | dict[str, Any]:
    try:
        worked_on = stored.task.review_work(actor())
    except ChittyError:
        worked_on = []
    running = locks.holder(repo.root, str(stored.id))
    dependencies = dependency_reason(repo, stored)
    mark = recall.read_mark(repo.root, str(stored.id))
    changes = [
        change for change in repo.branch_changes(stored.id) if change.branch != stored.branch
    ]
    conflict = repo.source_conflict(stored.id) if stored.conflict else None
    details = (
        {}
        if conflict is None
        else {
            "conflict_hint": conflict[0].hint,
            "conflict_changes": [{"ref": ref, "diff": diff} for ref, diff in conflict[1]],
        }
    )
    if as_json:
        return {
            **stored.as_dict(),
            **details,
            "running": running,
            "dependency_marker": dependencies,
            **({"recall": mark} if mark else {}),
            "changed_on": [{"branch": c.branch, "status": c.status} for c in changes],
        }
    else:
        lines: list[str] = []
        for change in changes:
            line = f"changed on {change.branch}: {change.status or 'deleted'}"
            if (path := branch_worktree(repo, change.branch)) is not None:
                line += f", in {path}"
            lines.append(line)
        lines.append(_format(stored, full_history=history or _terminal_columns() is not None))
        output = "\n".join(lines)
        if worked_on:
            output += "\nworked on: " + ", ".join(worked_on)
        if running is not None:
            output += "\nrunning: " + _running_line(running)
        if dependencies is not None:
            output += "\ndependencies: " + dependencies
        if mark:
            output += "\nrecalled by " + mark.splitlines()[0].split(maxsplit=2)[-1]
        if conflict is not None:
            output += f"\nconflict: {conflict[0]}"
            for ref, diff in conflict[1]:
                output += f"\nchanges on {ref}:\n{diff.rstrip()}"
        return output


def _running_line(record: dict[str, Any]) -> str:
    pid = record.get("pid", "unknown")
    if "actor" not in record:
        return f"process {pid}"
    started = datetime.fromisoformat(str(record["started"]))
    local_time = started.astimezone().strftime("%H:%M")
    mode = record.get("mode", "unknown")
    if record["you"]:
        return f"you ({record['actor']}, {mode}, process {pid}, since {local_time})"
    return f"{mode} by {record['actor']}, process {pid}, since {local_time}"


def _format(stored: StoredTask, *, full_history: bool) -> str:
    fm = stored.task.frontmatter.model_dump(mode="json", exclude_defaults=True)
    lines = [f"{stored.id}{'  (archived)' if stored.archived else ''}"]
    for key in FIELD_ORDER:
        value = fm.get(key)
        if key == "labels" and value is not None:
            lines.append(f"labels: {' '.join(sorted(map(format_label, cast(list[str], value))))}")
        elif isinstance(value, list):
            lines.append(f"{key}: {', '.join(cast(list[str], value))}")
        elif value is not None:
            rendered = "true" if key == "provisional" else value
            lines.append(f"{key}: {rendered}")
    if stored.task.frontmatter.owner is not None:
        lines.append(f"owner: {stored.task.frontmatter.owner}")
    lines.append(f"path: {stored.path}")
    if stored.branch:
        lines.append(f"branch: {stored.branch}")
    for name in SECTION_ORDER:
        content = _format_section(stored, name)
        if content:
            if name == HISTORY and not full_history:
                entries = [line[2:] for line in content.splitlines() if line.startswith("- ")]
                content = (
                    f"{len(entries)} entries; last: {entries[-1]}. "
                    f"`chitty show {stored.id} --history` prints all."
                )
            lines += ["", f"## {name}", "", content]
    return "\n".join(lines)


def _format_section(stored: StoredTask, name: SectionName) -> str | None:
    if name == ACCEPTANCE_CRITERIA:
        return "\n".join(
            f"{n}. [{'x' if c.checked else ' '}] {c.text}"
            for n, c in enumerate(stored.task.criteria, start=1)
        )
    if name == QUESTIONS:
        lines: list[str] = []
        for n, question in enumerate(stored.task.questions, start=1):
            lines.append(f"{n}. [{'x' if question.checked else ' '}] {question.text}")
            if question.answer is not None:
                lines.append(f"   {question.answer}")
        return "\n".join(lines)
    return stored.task.section(name)


@cli.command(cls=CriteriaOrderCommand)
@click.argument(
    "task_ids", nargs=-1, required=True, metavar="ID...", shell_complete=_complete_task_id
)
@click.option("-t", "--title")
@click.option("-s", "--status", type=click.Choice(STATUSES))
@click.option("--add-label", multiple=True)
@click.option("--rm-label", multiple=True)
@click.option("-p", "--priority", help="A configured priority; '' unsets.")
@click.option("--due", help="ISO date (YYYY-MM-DD); '' unsets.")
@click.option(
    "--difficulty", type=click.Choice([*DIFFICULTIES, ""]), help="low, medium, high; '' unsets."
)
@click.option("--owner", callback=_owner_option, help="Owner name or @name; '' unsets.")
@click.option("--depends-on", multiple=True, help="Add a dependency (repeatable).")
@click.option("--rm-depends-on", multiple=True, help="Remove a dependency (repeatable).")
@click.option("-d", "--description", help="Replace the Description section.")
@click.option(
    "--description-file",
    type=click.File(encoding="utf-8"),
    help="Read --description from a file ('-' for stdin).",
)
@click.option(
    "--replace-in-description",
    nargs=2,
    metavar="OLD NEW",
    multiple=True,
    help="Replace OLD with NEW in the Description (repeatable, applied in order).",
)
@click.option("--ac", multiple=True, help="Append an acceptance criterion (repeatable).")
@click.option(
    "--ac-file",
    type=click.File(encoding="utf-8"),
    multiple=True,
    help="Read one criterion per file ('-' for stdin; repeatable).",
)
@click.option("--rm-ac", type=int, multiple=True, help="Remove criterion N (repeatable).")
@click.option(
    "--set-ac", type=(int, str), nargs=2, multiple=True, help="Replace criterion N (repeatable)."
)
@click.option(
    "--set-ac-file",
    type=(int, click.File(encoding="utf-8")),
    multiple=True,
    metavar="N FILE",
    help="Read replacement criterion N from a file ('-' for stdin; repeatable).",
)
@click.option("--check", type=int, multiple=True, help="Tick criterion N (repeatable).")
@click.option("--uncheck", type=int, multiple=True, help="Untick criterion N (repeatable).")
@click.option("--question", multiple=True, help="Append a question (repeatable).")
@click.option(
    "--question-file",
    type=click.File(encoding="utf-8"),
    multiple=True,
    help="Read one question per file ('-' for stdin; repeatable).",
)
@click.option(
    "--answer",
    type=(int, str),
    multiple=True,
    metavar="N TEXT",
    help="Answer question N (repeatable).",
)
@click.option(
    "--answer-file",
    type=(int, click.File(encoding="utf-8")),
    multiple=True,
    metavar="N FILE",
    help="Read answer N from a file ('-' for stdin; repeatable).",
)
@click.option("--recall", is_flag=True, help="Take a ticket back into planning with a note.")
@click.option("--plan", help="Replace the Plan section; '' removes it.")
@click.option(
    "--plan-file",
    type=click.File(encoding="utf-8"),
    help="Read --plan from a file ('-' for stdin).",
)
@click.option(
    "--note",
    "notes",
    multiple=True,
    help=(
        "Append a paragraph to Notes (repeatable). Required in the same command "
        "for -s blocked, doing or review -> to-plan, review -> doing or done, "
        "and error -> done."
    ),
)
@click.option(
    "--note-file",
    type=click.File(encoding="utf-8"),
    help="Read a note from a file ('-' for stdin).",
)
@click.option("--rm-note", multiple=True, help="Remove a note by reference (repeatable).")
@click.option("--set-notes", help="Replace the Notes section; '' removes it.")
@click.option(
    "--set-notes-file",
    type=click.File(encoding="utf-8"),
    help="Read replacement Notes from a file ('-' for stdin).",
)
@click.option("--summary", help="Replace the Summary section; '' removes it.")
@click.option(
    "--summary-file",
    type=click.File(encoding="utf-8"),
    help="Read --summary from a file ('-' for stdin).",
)
@click.option(
    "--override-review-independence",
    is_flag=True,
    help="Allow an actor who worked on a task to review it; records the override in History.",
)
@click.option(
    "--human",
    "human_edit",
    is_flag=True,
    help="For people editing from the main checkout, for example to approve a review.",
)
@click.option(
    "--sections-file",
    type=click.File(encoding="utf-8"),
    help=(
        "Read sections from a file ('-' for stdin). Acceptance Criteria replaces the list; "
        "Notes and Questions append."
    ),
)
@json_option
def edit(
    task_ids: tuple[str, ...],
    title: str | None,
    status: str | None,
    add_label: tuple[str, ...],
    rm_label: tuple[str, ...],
    priority: str | None,
    due: str | None,
    difficulty: str | None,
    owner: str | None,
    depends_on: tuple[str, ...],
    rm_depends_on: tuple[str, ...],
    description: str | None,
    description_file: TextIO | None,
    replace_in_description: tuple[tuple[str, str], ...],
    ac: tuple[str, ...],
    ac_file: tuple[TextIO, ...],
    rm_ac: tuple[int, ...],
    set_ac: tuple[tuple[int, str], ...],
    set_ac_file: tuple[tuple[int, TextIO], ...],
    check: tuple[int, ...],
    uncheck: tuple[int, ...],
    question: tuple[str, ...],
    question_file: tuple[TextIO, ...],
    answer: tuple[tuple[int, str], ...],
    answer_file: tuple[tuple[int, TextIO], ...],
    plan: str | None,
    plan_file: TextIO | None,
    recall: bool,
    notes: tuple[str, ...],
    note_file: TextIO | None,
    rm_note: tuple[str, ...],
    set_notes: str | None,
    set_notes_file: TextIO | None,
    summary: str | None,
    summary_file: TextIO | None,
    sections_file: TextIO | None,
    override_review_independence: bool,
    human_edit: bool,
    as_json: bool,
) -> None:
    """Change tasks. Criterion and question numbers refer to the list before this edit."""
    if recall:
        ctx = click.get_current_context()
        for param in ctx.command.params:
            if (
                isinstance(param, click.Option)
                and param.name not in {"recall", "notes", "note_file"}
                and ctx.get_parameter_source(param.name) == click.core.ParameterSource.COMMANDLINE
            ):
                raise click.UsageError("--recall cannot be combined with other options")
        if len(task_ids) != 1:
            raise click.UsageError("--recall requires exactly one ticket")
        if len(notes) + (note_file is not None) != 1:
            raise click.UsageError("--recall requires exactly one note")
        reason = note_file.read() if note_file is not None else notes[0]
        if reason == "-" and note_file is None:
            reason = sys.stdin.read()
        repo = _repo()
        task_id = repo.resolve(task_ids[0])
        if repo.recall(task_id, reason):
            click.echo(f"{task_id} recalled into planning")
        else:
            click.echo(f"{task_id} recall requested; it will apply when the current work returns")
        return
    if len(task_ids) > 1:
        allowed = {
            "status",
            "priority",
            "add_label",
            "rm_label",
            "owner",
            "due",
            "difficulty",
            "summary",
            "summary_file",
            "notes",
            "note_file",
        }
        ctx = click.get_current_context()
        for param in ctx.command.params:
            if (
                isinstance(param, click.Option)
                and param.name not in allowed
                and ctx.get_parameter_source(param.name) == click.core.ParameterSource.COMMANDLINE
            ):
                raise click.UsageError(f"{param.opts[-1]} cannot be used with multiple IDs")
    description, description_file = _stdin_text(description, description_file, "description")
    plan, plan_file = _stdin_text(plan, plan_file, "plan")
    set_notes, set_notes_file = _stdin_text(set_notes, set_notes_file, "set-notes")
    summary, summary_file = _stdin_text(summary, summary_file, "summary")
    _check_stdin_files(
        note_stdin_count=notes.count("-"),
        ac_stdin_count=ac.count("-"),
        ac_files=ac_file,
        set_ac_files=tuple(file for _, file in set_ac_file),
        question_files=question_file,
        answer_files=tuple(file for _, file in answer_file),
        description_file=description_file,
        plan_file=plan_file,
        note_file=note_file,
        set_notes_file=set_notes_file,
        summary_file=summary_file,
        sections_file=sections_file,
    )
    sections = _sections(
        sections_file,
        {
            "description": (
                "Description",
                "--description/--description-file",
                description is not None or description_file is not None,
            ),
            "criteria": ("Acceptance Criteria", "--ac/--ac-file", bool(ac or ac_file)),
            "note": ("Notes", "--note/--note-file", bool(notes or note_file)),
            "questions": (
                "Questions",
                "--question/--question-file",
                bool(question or question_file),
            ),
            "plan": ("Plan", "--plan/--plan-file", plan is not None or plan_file is not None),
            "summary": (
                "Summary",
                "--summary/--summary-file",
                summary is not None or summary_file is not None,
            ),
        },
    )
    notes = tuple(sys.stdin.read() if note == "-" else note for note in notes)
    if sections.note is not None:
        notes = (*notes, sections.note)
    repo = _repo()
    prepared: TaskId | None = None
    if len(task_ids) == 1:
        prepared = repo.resolve(task_ids[0])
        if warning := repo.run_warning(prepared):
            click.echo(warning, err=True)
        if human_edit:
            repo = repo.for_human_edit(prepared)
    changes = Edit(
        title=title,
        status=status,
        add_labels=add_label,
        rm_labels=rm_label,
        priority=priority,
        due=due,
        difficulty=difficulty,
        owner=owner,
        depends_on=depends_on,
        rm_depends_on=rm_depends_on,
        description=sections.description or _text(description, description_file, "description"),
        replace_in_description=replace_in_description,
        add_criteria=_ordered_criteria(ac, ac_file),
        replace_criteria=sections.criteria or None,
        rm_criteria=rm_ac,
        set_criteria=(*set_ac, *((n, file.read()) for n, file in set_ac_file)),
        check=check,
        uncheck=uncheck,
        add_questions=(*question, *(file.read() for file in question_file), *sections.questions),
        answers=(*answer, *((n, file.read()) for n, file in answer_file)),
        plan=sections.plan or _text(plan, plan_file, "plan"),
        notes=(*notes, note_file.read()) if note_file is not None else notes,
        rm_notes=rm_note,
        set_notes=_text(set_notes, set_notes_file, "set-notes"),
        summary=sections.summary or _text(summary, summary_file, "summary"),
        override_review_independence=override_review_independence,
        human=human_edit,
    )
    for task_id in task_ids:
        _edit_one(repo, task_id, changes, human_edit, as_json, prepared)


def _edit_one(
    repo: Repo,
    task_id: str,
    changes: Edit,
    human_edit: bool,
    as_json: bool,
    prepared: TaskId | None,
) -> None:
    if prepared is None:
        resolved_id = repo.resolve(task_id)
        if warning := repo.run_warning(resolved_id):
            click.echo(warning, err=True)
    else:
        resolved_id = prepared
    if human_edit:
        change = repo.edit(resolved_id, changes)
    else:
        change = repo.edit_current(resolved_id, changes)
    escalated = (
        changes.status in {"doing", "to-plan"} and change.task.task.frontmatter.status == "blocked"
    )
    _report(change, as_json, "escalated to human review" if escalated else "updated")
    if not as_json:
        for warning in change.warnings:
            click.echo(warning)
    if (
        not as_json
        and change.previous_status != "todo"
        and change.task.task.frontmatter.status == "todo"
    ):
        for reference, stored in repo.referenced_tasks(change.task):
            if stored is None:
                click.echo(f"{reference} no such task")
            elif isinstance(stored, ChittyError):
                click.echo(f"{reference} unreadable: {stored}")
            else:
                click.echo(
                    f"{reference} {stored.task.frontmatter.status} {stored.task.frontmatter.title}"
                )


@cli.command()
@click.argument("task_id", metavar="ID", shell_complete=_complete_task_id)
@click.argument("text", required=False)
@click.option(
    "--file",
    "--note-file",
    "text_file",
    type=click.File(encoding="utf-8"),
    help="Read TEXT from a file ('-' for stdin).",
)
@json_option
def note(task_id: str, text: str | None, text_file: TextIO | None, as_json: bool) -> None:
    """Append TEXT as a paragraph to a task's Notes section. TEXT '-' reads stdin."""
    if text is not None and text_file is not None:
        raise click.UsageError("give TEXT or --file, not both")
    if text is None and text_file is None:
        raise click.UsageError("give TEXT or --file")
    if text_file is not None:
        text = text_file.read()
    elif text == "-":
        text = sys.stdin.read()
    assert text is not None
    repo = _repo()
    resolved_id = repo.resolve(task_id)
    if warning := repo.run_warning(resolved_id):
        click.echo(warning, err=True)
    change = repo.edit_current(resolved_id, Edit(note=text))
    _report(change, as_json, "updated")
    if not as_json:
        for warning in change.warnings:
            click.echo(warning)


@cli.command("check")
@click.argument("paths", nargs=-1, type=str, metavar="[ID|PATH]...")
@json_option
def check_(paths: tuple[str, ...], as_json: bool) -> None:
    """Validate task files. Exits non-zero if there are any problems.

    With IDs or paths, only those files are checked; otherwise every context.
    """
    repo = _repo()
    contexts = repo.discovered_contexts()
    problems = check_repo(repo, contexts, check_paths(repo, paths))
    if as_json:
        _print_json(
            [{"path": str(p.path), "message": p.message, "severity": p.severity} for p in problems]
        )
    else:
        for problem in problems:
            click.echo(str(problem))
    if blocking := errors(problems):
        raise click.ClickException(f"{len(blocking)} problem(s)")


@cli.command("fix")
@click.argument("paths", nargs=-1, type=click.Path(path_type=Path))
@json_option
def fix_(paths: tuple[Path, ...], as_json: bool) -> None:
    """Repair safe task-file problems; exits non-zero for unresolved problems."""
    repo = _repo()
    contexts = repo.discovered_contexts()
    fixed, problems = fix_repo(repo, contexts, paths)
    if as_json:
        _print_json(
            {
                "fixed": [
                    {"path": str(problem.path), "message": problem.message} for problem in fixed
                ],
                "problems": [
                    {
                        "path": str(problem.path),
                        "message": problem.message,
                        "severity": problem.severity,
                    }
                    for problem in problems
                ],
            }
        )
    else:
        for problem in fixed:
            click.echo(f"fixed: {problem}")
        for problem in problems:
            click.echo(str(problem))
    if blocking := errors(problems):
        raise click.ClickException(f"{len(blocking)} unresolved problem(s)")


@cli.command()
@click.argument("task_id", metavar="ID", shell_complete=_complete_task_id)
@json_option
def path(task_id: str, as_json: bool) -> None:
    """Print the task's file path."""
    repo = _repo()
    stored = repo.find_for_path(repo.resolve(task_id))
    if as_json:
        _print_json({"id": str(stored.id), "path": str(stored.path)})
    else:
        click.echo(str(stored.path))


@cli.command()
@click.argument("ticket", required=False)
@json_option
def renumber(ticket: str | None, as_json: bool) -> None:
    """Renumber shared and provisional IDs, or one TICKET (ID or path).

    TICKET identifies a ticket. A unique ID is renumbered in a sequential context
    on a branch containing main (or outside Git); its references are rewritten.
    For a shared ID,
    the new ID follows the context's allocation rules; references are not
    rewritten because they are ambiguous, and tickets naming it are listed to
    check. Both forms record moved_from.
    """
    if ticket is None:
        try:
            result, references = _repo().renumber_all()
        except ProvisionalOffMain:
            click.echo("rebase onto main first; nothing changed", err=True)
            if as_json:
                _print_json([])
            return
        for message in result.skipped:
            click.echo(f"not renumbered {message}", err=True)
        changes = result.changes
        if not changes:
            click.echo("nothing to renumber", err=True)
        if as_json:
            _print_json([change.task.as_dict() for change in changes])
            return
        for message in result.passed_over:
            click.echo(f"passed over {message}", err=True)
        for change in changes:
            click.echo(
                f"renumbered {change.task.task.frontmatter.moved_from} -> "
                f"{change.task.id} {change.task.path}"
            )
        for old, reference in references:
            click.echo(f"check reference to {old} in {reference.id} {reference.path}")
        return
    repo = _repo()
    change, references, messages = repo.renumber(repo.renumber_target(ticket))
    if as_json:
        _print_json(renumbered_dict(change, references))
        return
    for message in messages:
        click.echo(f"passed over {message}", err=True)
    _report(change, as_json, "renumbered")
    old = change.task.task.frontmatter.moved_from
    for reference in references:
        click.echo(f"check reference to {old} in {reference.id} {reference.path}")


@cli.command()
@click.argument("task_id", metavar="ID", required=False, shell_complete=_complete_task_id)
@json_option
def archive(task_id: str | None, as_json: bool) -> None:
    """Archive one task, or every done task when ID is omitted."""
    repo = _repo()
    verb = "deleted" if repo.config.archive == "delete" else "archived"
    if task_id is not None:
        change = repo.archive_current(repo.resolve(task_id))
        _report(change, as_json, verb)
        if not as_json:
            for warning in change.warnings:
                click.echo(warning)
        if not as_json and verb == "deleted":
            for path in change.paths[:-1]:
                click.echo(f"removed dependency reference in {path}")
        return
    changes = repo.archive_done()
    if as_json:
        _print_json([change.task.as_dict() for change in changes])
    elif changes:
        for change in changes:
            actor_name = f" actor {change.actor}" if change.actor else ""
            click.echo(f"{verb} {change.task.id}{actor_name}")
            if verb == "deleted":
                for path in change.paths[:-1]:
                    click.echo(f"removed dependency reference in {path}")
    else:
        click.echo(f"no done tasks to {verb[:-1]}")


TICKETS_GUIDE_HELP = """Print general or role-specific instructions for coding agents.

\b
Examples:
  chitty guide                    General agent instructions
  chitty guide plan               Write or refine tickets
  chitty guide cold-read TASK-12  Reader's guide passed by chitty cold-read
  chitty guide setup              Configure chitty run in a repository
"""


class GuideCommand(_Command):
    def format_help_text(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        if _tickets_workflow():
            with formatter.indentation():
                formatter.write_text(TICKETS_GUIDE_HELP)
        else:
            super().format_help_text(ctx, formatter)


@cli.command("cold-read")
@click.argument("task_id", metavar="ID")
@click.argument("doubts", required=False)
def cold_read_command(task_id: str, doubts: str | None) -> None:
    """Run the configured cold reader on a ticket."""
    sys.exit(cold_read(_repo(), task_id, doubts))


@cli.command("guide", cls=GuideCommand)
@click.argument("role", required=False)
@click.argument("task_id", metavar="[ID]", required=False)
def guide_(role: str | None, task_id: str | None) -> None:
    """Print general or role-specific instructions for coding agents.

    \b
    Examples:
      chitty guide                    General agent instructions
      chitty guide setup              Configure chitty run in a repository
      chitty guide work TASK-12       Work on a ticket
      chitty guide review TASK-12     Review a ticket
      chitty guide plan               Write or refine tickets
      chitty guide cold-read TASK-12  Reader's guide passed by chitty cold-read
      chitty guide rebase TASK-12   Finish a stopped rebase

    Work, review, cold-read and rebase accept an optional ticket ID. Setup and plan do not.
    """
    text = (
        repository_guide(Path.cwd())
        if role is None
        else guide(
            role,
            task_id,
            directory=Path.cwd(),
            workflow=configured_workflow(Path.cwd()) or "runner",
        )
    )
    click.echo(text, nl=False)
    if role is None and pi_session_environment_missing():
        click.echo(
            "\nPi has no session identity. Set `CHITTY_ACTOR` when starting Pi, or provide a "
            "native Pi session ID."
        )


@cli.command()
@json_option
def whoami(as_json: bool) -> None:
    """Print the stable name Chitty uses for this actor."""
    name = actor()
    _print_json({"actor": name}) if as_json else click.echo(name)


@cli.command()
def mcp() -> None:
    """Run the stdio MCP server (needs the mcp extra)."""
    # Imported here because the mcp package is an optional extra.
    try:
        from chitty.mcp import run
    except ModuleNotFoundError as error:
        if error.name is None or not error.name.startswith("mcp"):
            raise
        raise ChittyError(
            "chitty mcp needs the mcp extra: uv tool install 'chitty[mcp]'"
        ) from error
    run()
