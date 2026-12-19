#!/usr/bin/env python3
"""Exercise the native-host launcher with test-owned Linux filesystem witnesses."""

import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


LAUNCHER = Path(__file__).resolve().parents[1] / "scripts" / "run-linux-native-isolation.py"
PROBE = """
import errno
import os
from pathlib import Path
import sys

assert 'XDG_CONFIG_HOME' not in os.environ
assert not Path(sys.argv[1]).exists(), 'outside fixture path was exposed'
config = Path.home() / '.config'
assert not config.exists(), 'caller configuration remained visible'
presets = config / 'RollyTech' / 'Anamorph' / 'Presets'
presets.mkdir(parents=True)
preset = presets / 'witness.anamorph'
preset.write_text('private preset')
assert preset.read_text() == 'private preset'

protected = Path('/inputs/0') / Path(sys.argv[1]).name
assert protected.read_text() == 'outside preset'
redirect = presets / 'redirect.anamorph'
redirect.symlink_to(protected)
for target in (protected, redirect):
    try:
        target.write_text('unexpected write')
    except OSError as error:
        assert error.errno == errno.EROFS, error
    else:
        raise AssertionError('read-only input admitted a direct or symlinked write')
print('Disposable home writable. Direct and redirected outside writes denied.')
"""


def run(scratch, *arguments, caller_path=None):
    environment = dict(os.environ, XDG_CONFIG_HOME=str(scratch / "caller-config"))
    if caller_path is not None:
        environment["PATH"] = str(caller_path)
    return subprocess.run([sys.executable, str(LAUNCHER), "--scratch-parent", str(scratch), *arguments],
                          env=environment,
                          capture_output=True, text=True, timeout=30, check=False)


def check_interruption(scratch, sig):
    # The sleeping descendant inherits the stdout pipe. Requiring EOF also
    # checks that the interrupted sandbox has no remaining pipe owner.
    payload = ("import subprocess, time; from pathlib import Path; "
               "child = subprocess.Popen(['/usr/bin/sleep', '30']); "
               "Path('/test/interrupt-ready').touch(); time.sleep(30)")
    command = [sys.executable, str(LAUNCHER), "--scratch-parent", str(scratch),
               "--", "/usr/bin/python3", "-c", payload]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as launcher:
        try:
            deadline = time.monotonic() + 10
            while not list(scratch.glob("*/interrupt-ready")):
                assert launcher.poll() is None and time.monotonic() < deadline, 'sandbox never started'
                time.sleep(0.05)
            launcher.send_signal(sig)
            stdout, stderr = launcher.communicate(timeout=10)
            assert launcher.returncode == 128 + sig, (launcher.returncode, stdout, stderr)
            assert not list(scratch.glob("*/interrupt-ready")), 'interrupted test root survived'
        finally:
            if launcher.poll() is None:
                launcher.kill()
                launcher.communicate(timeout=10)


def test(scratch_parent):
    with tempfile.TemporaryDirectory(prefix="native-isolation-test-", dir=scratch_parent) as directory:
        root = Path(directory)
        scratch = root / "scratch"
        scratch.mkdir()
        protected = root / "outside.anamorph"
        protected.write_text("outside preset")
        probe = ["--input", str(protected), "--", "/usr/bin/python3", "-c", PROBE, str(protected)]

        result = run(scratch, *probe)
        assert result.returncode == 0, result.stderr
        assert "outside writes denied" in result.stdout, result.stdout
        assert not list(scratch.iterdir()), 'cleanup left its test directory'
        assert protected.read_text() == "outside preset"
        print("Pass. Private home, write boundary and cleanup")

        result = run(scratch, "--retain", *probe)
        assert result.returncode == 0, result.stderr
        retained, = scratch.iterdir()
        preset = retained / "home/.config/RollyTech/Anamorph/Presets/witness.anamorph"
        assert preset.read_text() == "private preset"
        assert protected.read_text() == "outside preset"
        print("Pass. Evidence retained beneath the generated directory")

        marker = ["--", "/usr/bin/printf", "Unexpected command execution"]
        symlink = root / "linked-output"
        symlink.symlink_to(scratch, target_is_directory=True)
        invalid = run(symlink, *marker)
        assert invalid.returncode == 2 and "without symlinks" in invalid.stderr, invalid
        symlink_input = root / "linked-input"
        symlink_input.symlink_to(protected)
        invalid = run(scratch, "--input", str(symlink_input), *marker)
        assert invalid.returncode == 2 and "without symlinks" in invalid.stderr, invalid
        invalid = run(Path.home(), *marker)
        assert invalid.returncode == 2 and "outside the account home" in invalid.stderr, invalid
        assert list(scratch.iterdir()) == [retained]
        print("Pass. Symlinked inputs, symlinked scratch and account home rejected")

        shadow = root / "untrusted-path"
        shadow.mkdir()
        fake_bwrap = shadow / "bwrap"
        fake_bwrap.write_text("#!/bin/sh\nprintf 'Unexpected PATH resolution\\n'\nexit 96\n")
        fake_bwrap.chmod(0o700)
        trapped = run(scratch, *probe, caller_path=shadow)
        assert trapped.returncode == 0 and "outside writes denied" in trapped.stdout, trapped
        assert "Unexpected PATH resolution" not in trapped.stdout, trapped
        print("Pass. Caller PATH cannot replace the system sandbox executable")

        optimized = subprocess.run([sys.executable, "-O", __file__, "--scratch-parent", str(root)],
                                   capture_output=True, text=True, timeout=10, check=False)
        assert optimized.returncode == 2 and "assertions enabled" in optimized.stderr, optimized
        print("Pass. Optimized Python cannot silently skip preflight assertions")

        # The outer sandbox disables nested user namespaces. The real inner
        # bubblewrap must fail before running its command. There is no fallback.
        denied = run(scratch, "--", "/usr/bin/bwrap", "--unshare-user",
                     "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
                     "--symlink", "usr/lib64", "/lib64", *marker)
        assert denied.returncode != 0, denied
        diagnostic = denied.stderr.strip()
        assert diagnostic in (
            "bwrap: Creating new namespace failed: Operation not permitted",
            "bwrap: Creating new namespace failed: nesting depth or /proc/sys/user/max_*_namespaces exceeded (ENOSPC)",
        ), denied
        assert "Unexpected command execution" not in denied.stdout, denied
        assert list(scratch.iterdir()) == [retained]
        print(f"Pass. Kernel namespace denial prevents command execution. {diagnostic}")

        for sig in (signal.SIGINT, signal.SIGTERM):
            check_interruption(scratch, sig)
            assert list(scratch.iterdir()) == [retained]
            assert protected.read_text() == "outside preset"
        print("Pass. SIGINT and SIGTERM stop the sandbox and reap before cleanup")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    if not __debug__:
        parser.error("run this preflight with Python assertions enabled")
    parser.add_argument("--scratch-parent", type=Path, required=True)
    test(parser.parse_args().scratch_parent)
