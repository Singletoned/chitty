"""Claim new Sump errors for `chitty run` triage (`error_source` in `chitty.toml`).

Prints nothing when there are no errors, so the runner starts no triage.
Otherwise prints the claimed groups and how to acknowledge them.
"""

import json
import subprocess
import sys

PROJECT = "chitty"


def main() -> None:
    output = subprocess.run(
        ["sump", "claim", PROJECT], check=True, capture_output=True, text=True
    ).stdout
    claim = json.loads(output)
    if not claim["groups"]:
        return
    json.dump(claim["groups"], sys.stdout, indent=2)
    print(
        "\n\nOnce the tickets are saved, mark these errors handled with "
        f"`sump acknowledge {PROJECT} {claim['claim_id']}`."
    )


if __name__ == "__main__":
    main()
