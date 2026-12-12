"""Run the native Windows Save Preset custody cases in owned processes."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import platform
import re
import subprocess
import sys

ROUTES = ("wndproc", "hook-focus", "hook-same", "hook-filter", "hook-other",
          "wnd-overlap", "hook-overlap", "hook-filter-flags")


def execute(binary, route, key, log):
    command = [str(binary), "--editor-windows-custody-probe", route, key]
    timed_out = False
    with log.open("wb") as output:
        try:
            result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, timeout=120, check=False)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = None
            timed_out = True
    contents = log.read_bytes()
    print(f"{route}/{key} process exit {code}, timed out {timed_out}", flush=True)
    sys.stdout.buffer.write(contents)
    sys.stdout.buffer.flush()
    return code, contents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--build-receipt", type=Path, help="same-build JSON source SHA and executable SHA-256")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("the native Windows editor is required")
    binary = args.executable.resolve(strict=True)
    args.evidence.mkdir(parents=True, exist_ok=False)
    checkout = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, check=False, text=True)
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    identity = {
        "invocation_checkout": checkout.stdout.strip() if checkout.returncode == 0 else None,
        "sha256": digest, "platform": platform.platform(), "architecture": platform.machine(),
        "configuration": "State, 48000 Hz, 128 frames, owned windows, no audio device",
        "utc": datetime.now(timezone.utc).isoformat(),
    }
    if args.build_receipt is not None:
        receipt = json.loads(args.build_receipt.read_text(encoding="utf-8"))
        source = receipt.get("source") if isinstance(receipt, dict) else None
        if not isinstance(source, str) or not re.fullmatch(r"[0-9a-f]{40}", source) or receipt.get("sha256") != digest:
            parser.error("The build receipt does not identify the executable and its source")
        identity["built_revision"] = source
    (args.evidence / "identity.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="ascii")
    print(json.dumps(identity), flush=True)
    cases = {}
    for route in ROUTES:
        for key in ("main", "keypad"):
            tag = f"{route}-{key}"
            code, log = execute(binary, route, key, args.evidence / f"{tag}.log")
            marker = f"Windows custody trace complete: route={route} key={key}".encode("ascii")
            cleanup_unknown = (code not in (0, 1, 2, 77) or b"Windows custody cleanup blocked:" in log)
            cases[tag] = {"exit": code, "cleanup_unknown": cleanup_unknown,
                          "completed": code == 0 and not cleanup_unknown and log.splitlines().count(marker) == 1}
            (args.evidence / "outcomes.json").write_text(json.dumps(cases, indent=2) + "\n", encoding="ascii")
            if cleanup_unknown:
                print(f"Stopped native replay after {tag} because input cleanup is unproved.", file=sys.stderr)
                return 1
    return 0 if all(case["completed"] for case in cases.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
