"""Machine-local cross-project records."""

import fcntl
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
from collections.abc import Generator
from contextlib import contextmanager
from typing import TypedDict

from chitty.config import PROJECT_NAME_RE, chitty_data_path, inbox_path
from chitty.errors import ChittyError


class TrackedTicket(TypedDict):
    id: str
    status: str
    summary: str | None


RequestStatus = TypedDict(
    "RequestStatus",
    {"id": str, "from": str, "to": str, "title": str, "state": str, "ticket": TrackedTicket | None},
)


class Request(TypedDict):
    id: str
    to: str
    sender: str
    title: str
    description: str
    ticket: str | None


_request_mutex = threading.RLock()
_request_lock_depth = threading.local()


@contextmanager
def request_lock() -> Generator[None]:
    with _request_mutex:
        depth = getattr(_request_lock_depth, "value", 0)
        if depth:
            _request_lock_depth.value = depth + 1
            try:
                yield
            finally:
                _request_lock_depth.value = depth
            return
        directory = chitty_data_path() / "shared"
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "requests.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            _request_lock_depth.value = 1
            try:
                yield
            finally:
                _request_lock_depth.value = 0


def waiting_requests(project: str) -> list[Request]:
    directory = chitty_data_path() / "shared" / "requests"
    requests: list[Request] = []
    for path in directory.glob("REQ-*.json"):
        record: Request = json.loads(path.read_text())
        if record["to"] == project and record["ticket"] is None:
            requests.append(record)
    return sorted(requests, key=lambda item: int(item["id"][4:]))


def claimed_requests(project: str) -> list[Request]:
    directory = chitty_data_path() / "shared" / "requests"
    records: list[Request] = [
        json.loads(path.read_text()) for path in directory.glob("REQ-*.claim")
    ]
    return sorted((r for r in records if r["to"] == project), key=lambda r: int(r["id"][4:]))


def claim_requests(project: str, ids: list[str]) -> list[Request]:
    directory = chitty_data_path() / "shared" / "requests"
    with request_lock():
        waiting = {item["id"]: item for item in waiting_requests(project)}
        claimed: list[Request] = []
        try:
            for ident in dict.fromkeys(ids):
                if ident in waiting:
                    (directory / f"{ident}.json").rename(directory / f"{ident}.claim")
                    claimed.append(waiting[ident])
        except BaseException:
            release_requests([item["id"] for item in claimed])
            raise
        return claimed


def release_requests(ids: list[str]) -> None:
    directory = chitty_data_path() / "shared" / "requests"
    with request_lock():
        for ident in ids:
            (directory / f"{ident}.claim").rename(directory / f"{ident}.json")


def mark_request_pulled(ident: str, ticket: str) -> None:
    directory = chitty_data_path() / "shared" / "requests"
    path = directory / f"{ident}.claim"
    record = json.loads(path.read_text())
    record["ticket"] = ticket
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as stream:
            name = stream.name
            json.dump(record, stream)
        os.replace(name, path)
        path.rename(directory / f"{ident}.json")
    finally:
        if name is not None and os.path.exists(name):
            os.unlink(name)


def request_status(ident: str) -> RequestStatus:
    if not re.fullmatch(r"REQ-[1-9][0-9]*", ident):
        raise ChittyError(f"no request {ident}")
    path = chitty_data_path() / "shared" / "requests" / f"{ident}.json"
    if not path.is_file():
        path = path.with_suffix(".claim")
        if not path.is_file():
            raise ChittyError(f"no request {ident}")
    record = json.loads(path.read_text())
    ticket = record.get("tracked_ticket")
    state = (
        "tracked"
        if ticket
        else "claimed"
        if path.suffix == ".claim"
        else "pulled"
        if record["ticket"]
        else "waiting"
    )
    return {
        "id": ident,
        "from": record["sender"],
        "to": record["to"],
        "title": record["title"],
        "state": state,
        "ticket": ticket,
    }


def sent_requests(project: str) -> list[RequestStatus]:
    directory = chitty_data_path() / "shared" / "requests"
    records = [
        request_status(path.stem)
        for path in directory.glob("REQ-*")
        if path.suffix in (".json", ".claim")
    ]
    return sorted(
        (r for r in records if r["from"] == project), key=lambda r: int(r["id"][4:]), reverse=True
    )


def record_request_ticket(
    request_id: str, ticket_id: str, status: str, summary: str | None
) -> None:
    with request_lock():
        request_status(request_id)
        directory = chitty_data_path() / "shared" / "requests"
        path = directory / f"{request_id}.json"
        record = json.loads(path.read_text())
        record["tracked_ticket"] = {"id": ticket_id, "status": status, "summary": summary}
        name = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as stream:
                name = stream.name
                json.dump(record, stream)
            os.replace(name, path)
        finally:
            if name is not None and os.path.exists(name):
                os.unlink(name)


def send_request(to: str, sender: str, title: str, description: str) -> str:
    """Allocate and persist a request without accessing either checkout."""
    directory = chitty_data_path() / "shared"
    directory.mkdir(parents=True, exist_ok=True)
    requests = directory / "requests"
    requests.mkdir(exist_ok=True)
    with request_lock():
        number = (
            max(
                (
                    int(path.stem[4:])
                    for path in requests.glob("REQ-*")
                    if path.suffix in (".json", ".claim")
                ),
                default=0,
            )
            + 1
        )
        ident = f"REQ-{number}"
        path = requests / f"{ident}.json"
        name = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=requests, delete=False) as stream:
                name = stream.name
                json.dump(
                    {
                        "id": ident,
                        "to": to,
                        "sender": sender,
                        "title": title,
                        "description": description,
                        "ticket": None,
                    },
                    stream,
                )
            os.replace(name, path)
        finally:
            if name is not None and os.path.exists(name):
                os.unlink(name)
        return ident


def forget_project(slug: str) -> list[str]:
    """Remove a registration only when its inbox has no waiting feedback."""
    if not PROJECT_NAME_RE.fullmatch(slug):
        raise ChittyError(f"invalid project slug: {slug!r}")
    directory = inbox_path(slug)
    key = hashlib.sha256(slug.encode()).hexdigest()
    record = chitty_data_path() / "shared" / "projects" / f"{key}.json"
    if not record.is_file() and not directory.is_dir():
        names = {name for names in project_prefixes().values() for name in names}
        base = directory.parent
        if base.is_dir():
            names.update(path.name for path in base.iterdir() if path.is_dir())
        raise ChittyError(
            f"unknown project {slug!r}; known projects: {', '.join(sorted(names)) or 'none'}"
        )
    waiting = list(directory.glob("suggestion-*.md")) + list(directory.glob("observation-*.md"))
    if waiting:
        raise ChittyError(
            f"project {slug!r} has {len(waiting)} waiting suggestions or observations"
        )
    removed: list[str] = []
    if record.is_file():
        record.unlink()
        removed.append(f"shared record {record}")
    if directory.is_dir():
        shutil.rmtree(directory)
        removed.append(f"inbox {directory}")
    return removed


def record_project(slug: str, prefix: str) -> None:
    if not PROJECT_NAME_RE.fullmatch(slug):
        raise ChittyError(f"invalid project slug: {slug!r}")
    if not re.fullmatch(r"[A-Z]+", prefix):
        raise ChittyError(f"invalid project prefix: {prefix!r}")
    directory = chitty_data_path() / "shared" / "projects"
    directory.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as stream:
            name = stream.name
            json.dump({"slug": slug, "prefix": prefix}, stream)
        key = hashlib.sha256(slug.encode()).hexdigest()
        os.replace(name, directory / f"{key}.json")
    finally:
        if name is not None and os.path.exists(name):
            os.unlink(name)


def project_prefixes() -> dict[str, list[str]]:
    directory = chitty_data_path() / "shared" / "projects"
    prefixes: dict[str, list[str]] = {}
    if directory.exists():
        for path in directory.glob("*.json"):
            record = json.loads(path.read_text())
            prefixes.setdefault(record["prefix"], []).append(record["slug"])
    for slugs in prefixes.values():
        slugs.sort()
    return prefixes
