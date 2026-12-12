#!/usr/bin/env python3
"""Run an input-injecting test on a launcher-owned, authenticated Xvfb."""

import argparse
import os
from pathlib import Path
import re
import secrets
import select
import signal
import struct
import subprocess
import sys
import tempfile
import time


def run_probe(command, env, cancelled):
    with subprocess.Popen(command, env=env) as probe:
        deadline = time.monotonic() + 120
        try:
            while not cancelled():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(command, 120)
                try:
                    return probe.wait(timeout=min(remaining, 0.1))
                except subprocess.TimeoutExpired:
                    pass
            return 130
        finally:
            if probe.poll() is None:
                probe.kill()


def run(command, cancelled):
    with tempfile.TemporaryDirectory(prefix="anamorph-x11-probe-") as directory:
        auth = Path(directory) / "Xauthority"
        fields = (b"", b"", b"MIT-MAGIC-COOKIE-1", secrets.token_bytes(16))
        auth.write_bytes(struct.pack(">H", 65535) + b"".join(
            struct.pack(">H", len(field)) + field for field in fields
        ))
        auth.chmod(0o600)
        with tempfile.TemporaryFile(mode="w+t") as server_errors:
            read_fd, write_fd = os.pipe()
            try:
                server = subprocess.Popen(
                    ["Xvfb", "-displayfd", str(write_fd), "-nolisten", "tcp",
                     "-auth", str(auth), "-screen", "0", "1900x1200x24"],
                    pass_fds=(write_fd,), stderr=server_errors,
                )
            except BaseException:
                os.close(read_fd)
                raise
            finally:
                os.close(write_fd)
            try:
                with os.fdopen(read_fd, "rb") as display_pipe:
                    deadline = time.monotonic() + 10
                    while True:
                        if cancelled():
                            return 130
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise RuntimeError("Private Xvfb did not start")
                        if select.select([display_pipe], [], [], min(remaining, 0.1))[0]:
                            display = display_pipe.readline(64)
                            break
                if not re.fullmatch(rb"[0-9]+\n", display) or server.poll() is not None:
                    server_errors.seek(0)
                    raise RuntimeError(f"Private Xvfb did not allocate a display: {server_errors.read()}")
                env = dict(os.environ, DISPLAY=":" + display.decode("ascii").strip(),
                           XAUTHORITY=str(auth), TMPDIR=directory, XDG_DATA_HOME=directory,
                           XDG_CONFIG_HOME=directory,
                           ANAMORPH_TEST_XVFB_PID=str(server.pid))
                return 130 if cancelled() else run_probe(command, env, cancelled)
            finally:
                if server.poll() is None:
                    server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command:
        parser.error("a test executable is required")

    interrupted = False

    def stop(_signal, _frame):
        nonlocal interrupted
        # A signal can arrive during terminate, wait, or the kill fallback.
        # Record it without unwinding past the owned child's reap.
        interrupted = True

    previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        result = run(args.command, lambda: interrupted)
    except KeyboardInterrupt:
        result = 130
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        result = 2
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return 130 if interrupted else result


if __name__ == "__main__":
    sys.exit(main())
