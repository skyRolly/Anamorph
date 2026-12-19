#!/usr/bin/env python3
"""Bind a readback to the original Phase IV Apple Silicon artifact catalog."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = "skyRolly/Anamorph"
SOURCE = "cb7c24aca8acbaaed65b0245ec39930877eb88a6"
RUN = 50503933488
ATTEMPT = 1
ARTIFACT = f"phase4-arm64-diagnostic-{RUN}-attempt-{ATTEMPT}"


def api(route):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{route}"], timeout=30))


def verify(expected, run, catalog):
    if (run["id"], run["head_sha"], run["run_attempt"], run["status"]) != (RUN, SOURCE, ATTEMPT, "completed"):
        raise ValueError("Artifact source is not the terminal ARM64 observation attempt")
    digest = expected["digest"]
    ident = expected["id"]
    size = expected["size_in_bytes"]
    if (not re.fullmatch(r"sha256:[0-9a-f]{64}", digest) or type(ident) is not int or ident <= 0
            or type(size) is not int or size <= 0):
        raise ValueError("Invalid trusted artifact identity")
    found = [a for a in catalog["artifacts"] if a["id"] == ident and a["name"] == ARTIFACT]
    if len(found) != 1:
        raise ValueError("Original artifact was absent from the exact source run")
    a = found[0]
    if a["expired"] or (a["digest"], a["size_in_bytes"]) != (digest, size):
        raise ValueError("Original artifact expired or differs from its preserved catalog identity")
    return a


def main():
    expected = json.loads(Path(sys.argv[1]).read_text())
    run = api(f"actions/runs/{RUN}")
    catalog = api(f"actions/runs/{RUN}/artifacts?name={ARTIFACT}")
    actual = verify(expected, run, catalog)
    print(json.dumps({
        "source": SOURCE, "run": RUN, "attempt": ATTEMPT, "original_conclusion": run["conclusion"],
        "artifact": {key: actual[key] for key in ("id", "name", "size_in_bytes", "digest", "expires_at")},
    }, sort_keys=True), flush=True)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="ascii") as stream:
        stream.write(f"artifact_id={actual['id']}\n")


if __name__ == "__main__":
    main()
