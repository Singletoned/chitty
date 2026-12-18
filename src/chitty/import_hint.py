"""Standard-library-only console entry point for editable install diagnostics."""

import json
import shlex
from importlib import metadata
from urllib.parse import urlsplit
from urllib.request import url2pathname


def import_hint(error: ImportError, direct_url: str | None) -> str | None:
    """Describe how to refresh editable dependencies, if this import warrants it."""
    name = error.name
    if not name or name == "chitty" or name.startswith("chitty.") or not direct_url:
        return None
    data = json.loads(direct_url)
    if not data.get("dir_info", {}).get("editable"):
        return None
    url_text: str = data["url"]
    url = urlsplit(url_text)
    if url.scheme != "file":
        return None
    source = url2pathname(f"//{url.netloc}{url.path}" if url.netloc else url.path)
    command = shlex.join(["uv", "pip", "install", "-e", source])
    return (
        f"Missing or outdated dependency {name}: installed dependencies are older than "
        f"the source. Reinstall: {command}"
    )


def main() -> None:
    try:
        from chitty.cli import main as cli_main
    except ImportError as error:
        direct_url = metadata.distribution("chitty").read_text("direct_url.json")
        hint = import_hint(error, direct_url)
        if hint:
            error.add_note(hint)
        raise
    cli_main()
