"""Replay constructed AppKit events through a test-owned Anamorph editor peer."""

import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--comparison", action="store_true", help="verify an unpatched Darwin build")
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("actual AppKit peer execution requires macOS")
    try:
        binary = args.executable.resolve(strict=True)
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        option = "--editor-darwin-return-key-comparison" if args.comparison else "--editor-darwin-return-key-probe"
        print(f"AppKit peer replay {datetime.now(timezone.utc).isoformat()}", flush=True)
        print(f"source={revision} executable={binary} sha256={digest}", flush=True)
        print(f"os={platform.platform()} cpu={platform.machine()} mode={option}", flush=True)
        print("Test-owned window, constructed NSEvent replay, 48000 Hz, buffer 128, no audio device", flush=True)
        with tempfile.TemporaryDirectory(prefix="anamorph-darwin-key-replay-") as directory:
            env = dict(os.environ, TMPDIR=directory)
            return subprocess.run([binary, option], env=env, timeout=120, check=False).returncode
    except (OSError, subprocess.SubprocessError) as error:
        print(f"AppKit replay unavailable or failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
