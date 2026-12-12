#!/usr/bin/env python3
"""Exercise launcher cleanup with an owned slow child instead of Xvfb."""

import os
from pathlib import Path
import runpy
import signal
import sys
import tempfile
from unittest.mock import patch


SLOW_CHILD = """#!/usr/bin/env python3
import os
from pathlib import Path
import signal
import sys
import time

parent = os.getppid()
witness = Path(os.environ["ANAMORPH_CLEANUP_PROCESS_WITNESS"])
witness.write_text(str(os.getpid()))

def interrupt_cleanup(_signal, _frame):
    time.sleep(0.1)
    os.kill(parent, signal.SIGTERM)

signal.signal(signal.SIGTERM, interrupt_cleanup)
display_fd = int(sys.argv[sys.argv.index("-displayfd") + 1])
os.write(display_fd, b"999\\n")
os.close(display_fd)
while True:
    signal.pause()
"""


def reap_fixture_if_needed(witness):
    if not witness.exists():
        raise AssertionError("cleanup did not start its fake child")
    pid = int(witness.read_text())
    try:
        remaining, _ = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        return False
    if remaining == 0:
        # A still-owned child cannot have its PID reused, even if it exits
        # between this check and the kill. Clean up the failing control too.
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
    return True


def main(runner):
    launch = runpy.run_path(str(runner))["main"]
    handlers = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM)}
    with tempfile.TemporaryDirectory(prefix="anamorph-cleanup-control-") as directory:
        root = Path(directory)
        server = root / "Xvfb"
        server.write_text(SLOW_CHILD)
        server.chmod(0o700)
        witness = root / "owned-child.pid"
        env = {"PATH": directory + os.pathsep + os.environ["PATH"],
               "ANAMORPH_CLEANUP_PROCESS_WITNESS": str(witness)}
        try:
            with patch.dict(os.environ, env), patch.object(
                    sys, "argv", [str(runner), sys.executable, "-c", "pass"]):
                result = launch()
            restored = all(signal.getsignal(sig) == handler for sig, handler in handlers.items())
        finally:
            for sig, handler in handlers.items():
                signal.signal(sig, handler)
            leftover = reap_fixture_if_needed(witness)
        if leftover:
            raise AssertionError("launcher left a live or unreaped fake Xvfb during SIGTERM cleanup")
        if result != 130 or not restored:
            raise AssertionError(f"expected exit 130 and restored handlers, got {result}, restored={restored}")
    print("Cleanup-process control passed: exit 130, prior handlers restored, fake Xvfb terminated and reaped")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).with_name("run-x11-key-probe.py"))
