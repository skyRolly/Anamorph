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
# Cleanup must leave this symlink's outside target alone as well.
(presets / 'outside-directory').symlink_to(Path(sys.argv[1]).parent, target_is_directory=True)
for target in (protected, redirect):
    try:
        target.write_text('unexpected write')
    except OSError as error:
        assert error.errno == errno.EROFS, error
    else:
        raise AssertionError('read-only input admitted a direct or symlinked write')
print('Disposable home writable. Direct and redirected outside writes denied.')
"""

OBSERVE_CLEANUP = """
import os
from pathlib import Path
import runpy
import select
import shutil
import signal
import sys
import time

launcher, phase, signum, marker = sys.argv[1:5]
sys.argv = [launcher, *sys.argv[5:]]
owned_init = None
pidfd_open = os.pidfd_open
rmtree = shutil.rmtree

def capture_init(pid):
    global owned_init
    fd = pidfd_open(pid)
    if pid != os.getpid():
        # Use an independent descriptor in the deletion observer.
        owned_init = pidfd_open(pid)
        if phase == 'setup':
            number = int(signum)
            original_handler = signal.getsignal(number)
            received = False

            def observe_signal(sig, frame):
                nonlocal received
                original_handler(sig, frame)
                received = True

            signal.signal(number, observe_signal)
            try:
                Path(marker).touch()
                deadline = time.monotonic() + 10
                while not received:
                    assert time.monotonic() < deadline, 'setup was never interrupted'
                    time.sleep(0.01)
            finally:
                signal.signal(number, original_handler)
    return fd

def exit_witness():
    waiter = select.poll()
    waiter.register(owned_init, select.POLLIN)
    return waiter

def observed_rmtree(path, *args, **kwargs):
    assert owned_init is not None, 'no namespace identity at the cleanup boundary'
    assert exit_witness().poll(0), 'cleanup started before namespace init exited'
    started = (Path(path) / 'command-started').exists()
    assert started == (phase != 'setup'), 'unexpected command execution state at cleanup'
    print('Namespace init exited before directory removal.')
    return rmtree(path, *args, **kwargs)

observed_rmtree.avoids_symlink_attacks = rmtree.avoids_symlink_attacks
os.pidfd_open = capture_init
shutil.rmtree = observed_rmtree
try:
    runpy.run_path(launcher, run_name='__main__')
finally:
    if owned_init is not None:
        # Contain the disposable negative control if an unsafe launcher
        # reaches cleanup with its namespace still alive.
        if not exit_witness().poll(0):
            try:
                signal.pidfd_send_signal(owned_init, signal.SIGKILL)
            except ProcessLookupError:
                pass
            assert exit_witness().poll(5000), 'test namespace did not close'
        os.close(owned_init)
"""


def run(scratch, *arguments, caller_path=None):
    environment = dict(os.environ, XDG_CONFIG_HOME=str(scratch / "caller-config"))
    if caller_path is not None:
        environment["PATH"] = str(caller_path)
    return subprocess.run([sys.executable, str(LAUNCHER), "--scratch-parent", str(scratch), *arguments],
                          env=environment,
                          capture_output=True, text=True, timeout=30, check=False)


def check_cleanup(scratch, phase, sig=None):
    # A helper detached from stdout exercises namespace lifetime independently
    # of the command's result and the subprocess output pipes.
    payload = ("import subprocess, time; from pathlib import Path; "
               "subprocess.Popen(['/usr/bin/sleep', '30'], "
               "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
               "Path('/test/command-started').touch(); ")
    payload += "raise SystemExit(23)" if sig is None else "time.sleep(30)"
    setup_marker = scratch.parent / "setup-held"
    command = [sys.executable, "-c", OBSERVE_CLEANUP, str(LAUNCHER), phase,
               str(0 if sig is None else int(sig)), str(setup_marker), "--scratch-parent", str(scratch),
               "--", "/usr/bin/python3", "-c", payload]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as launcher:
        try:
            if sig is not None:
                deadline = time.monotonic() + 10
                while not (setup_marker.exists() if phase == "setup" else list(scratch.glob("*/command-started"))):
                    if launcher.poll() is not None:
                        raise AssertionError(f"Sandbox exited before reaching {phase}: {launcher.communicate(timeout=10)}")
                    assert time.monotonic() < deadline, f"sandbox did not reach {phase}"
                    time.sleep(0.01)
                launcher.send_signal(sig)
            stdout, stderr = launcher.communicate(timeout=10)
            assert launcher.returncode == (23 if sig is None else 128 + sig), (launcher.returncode, stdout, stderr)
            assert "Namespace init exited before directory removal." in stdout, (stdout, stderr)
        finally:
            if launcher.poll() is None:
                launcher.terminate()
                try:
                    launcher.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    launcher.kill()
                    launcher.communicate(timeout=10)
            if setup_marker.exists():
                setup_marker.unlink()


def test(scratch_parent):
    with tempfile.TemporaryDirectory(prefix="native-isolation-test-", dir=scratch_parent) as directory:
        root = Path(directory)
        scratch = root / "scratch"
        scratch.mkdir()
        outside = root / "outside"
        outside.mkdir()
        protected = outside / "outside.anamorph"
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

        check_cleanup(scratch, "exit")
        assert list(scratch.iterdir()) == [retained]
        print("Pass. Command status preserved and namespace joined before cleanup")

        for phase in ("setup", "running"):
            for sig in (signal.SIGINT, signal.SIGTERM):
                check_cleanup(scratch, phase, sig)
                assert list(scratch.iterdir()) == [retained]
                assert protected.read_text() == "outside preset"
        print("Pass. SIGINT and SIGTERM during setup and after startup join before cleanup")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    if not __debug__:
        parser.error("run this preflight with Python assertions enabled")
    parser.add_argument("--scratch-parent", type=Path, required=True)
    test(parser.parse_args().scratch_parent)
