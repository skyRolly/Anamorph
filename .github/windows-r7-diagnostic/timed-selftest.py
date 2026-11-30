import datetime
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

checker = Path(sys.argv[1]).resolve()
original_run = subprocess.run
measurements = []

def timed_run(args, *positional, **keywords):
    target = isinstance(args, (tuple, list)) and any(
        os.fsdecode(arg).endswith("test-citation-integrity.py") for arg in args)
    if not target:
        return original_run(args, *positional, **keywords)
    started = time.monotonic()
    try:
        return original_run(args, *positional, **keywords)
    finally:
        elapsed = time.monotonic() - started
        measurements.append(elapsed)
        bound = 900 if os.name == "nt" else 300
        print(f"INTEGRITY_DRIVER_SECONDS={elapsed:.3f} TIMEOUT_SECONDS={bound}", flush=True)

subprocess.run = timed_run
sys.argv = [str(checker), "--self-test"]
started = time.monotonic()
print("UTC_START=" + datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"), flush=True)
try:
    runpy.run_path(str(checker), run_name="__main__")
finally:
    print(f"COMPLETE_SELFTEST_SECONDS={time.monotonic() - started:.3f}", flush=True)
    print(f"INTEGRITY_DRIVER_INVOCATIONS={len(measurements)}", flush=True)
