"""Machine-local cross-project records."""

import fcntl
import hashlib
import json
import os
import re
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from typing import TypedDict

from chitty.config import PROJECT_NAME_RE, chitty_data_path
from chitty.errors import ChittyError


class Request(TypedDict):
    id: str
    to: str
    sender: str
    title: str
    description: str
    ticket: str | None


@contextmanager
def request_lock() -> Generator[None]:
    directory = chitty_data_path() / "shared"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "requests.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def waiting_requests(project: str) -> list[Request]:
    directory = chitty_data_path() / "shared" / "requests"
    requests: list[Request] = []
    for path in directory.glob("REQ-*.json"):
        record: Request = json.loads(path.read_text())
        if record["to"] == project and record["ticket"] is None:
            requests.append(record)
    return sorted(requests, key=lambda item: int(item["id"][4:]))


def mark_request_pulled(ident: str, ticket: str) -> None:
    directory = chitty_data_path() / "shared" / "requests"
    path = directory / f"{ident}.json"
    record = json.loads(path.read_text())
    record["ticket"] = ticket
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
        number = max((int(path.stem[4:]) for path in requests.glob("REQ-*.json")), default=0) + 1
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
