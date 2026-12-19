#!/usr/bin/env python3
"""Launch a Linux native test in a disposable bubblewrap filesystem."""

import argparse
import os
from pathlib import Path
import pwd
import shutil
import signal
import stat
import subprocess
import tempfile


def canonical_path(path):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError(f"Use an absolute path without symlinks: {path}")
    return path


def overlaps(left, right):
    return left.is_relative_to(right) or right.is_relative_to(left)


def run_isolated(argv, interrupted):
    if interrupted():
        return 0
    with subprocess.Popen(argv, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                          start_new_session=True) as sandbox:
        while not interrupted():
            try:
                status = sandbox.wait(timeout=0.1)
                return status if status >= 0 else 128 - status
            except subprocess.TimeoutExpired:
                pass
        sandbox.terminate()
        try:
            sandbox.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sandbox.kill()
            sandbox.wait()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    parser.add_argument("--input", type=Path, action="append", default=[],
                        help="Read-only input, exposed as /inputs/<index>/<basename>")
    parser.add_argument("--retain", action="store_true", help="Retain the test directory for evidence")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command[1:] if options.command[:1] == ["--"] else options.command
    if not command:
        parser.error("a test command is required")

    try:
        bubblewrap = canonical_path(Path("/usr/bin/bwrap"))
        if not bubblewrap.is_file() or not os.access(bubblewrap, os.X_OK):
            raise ValueError("The native test requires an executable /usr/bin/bwrap")
        for path in (bubblewrap, *bubblewrap.parents):
            metadata = path.stat()
            if metadata.st_uid != 0 or metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                raise ValueError(f"Bubblewrap must come from the protected system installation: {path}")
        uid = os.getuid()
        account_home = canonical_path(Path(pwd.getpwuid(uid).pw_dir))
        reserved = [Path(p) for p in ("/usr", "/etc", "/dev", "/proc", "/tmp", "/test", "/inputs")]
        if uid == 0 or Path.home() != account_home or any(overlaps(account_home, p) for p in reserved):
            raise ValueError("Use a non-root account with a canonical home outside sandbox mounts")
        scratch_parent = canonical_path(options.scratch_parent)
        if not scratch_parent.is_dir() or overlaps(scratch_parent, account_home):
            raise ValueError("Choose a scratch directory outside the account home")
        inputs = [canonical_path(p) for p in options.input]
        if any(not (p.is_dir() or p.is_file()) or overlaps(p, account_home) for p in inputs):
            raise ValueError("Read-only inputs must be regular files or directories outside the account home")
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))

    interruption = None

    def request_stop(number, _frame):
        nonlocal interruption
        interruption = number

    old_handlers = {number: signal.signal(number, request_stop)
                    for number in (signal.SIGINT, signal.SIGTERM)}
    try:
        # Keep the caller's scratch parent open for descriptor-relative cleanup.
        parent_fd = os.open(scratch_parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            test_root = Path(tempfile.mkdtemp(prefix="anamorph-native-", dir=scratch_parent))
            identity = os.stat(test_root.name, dir_fd=parent_fd, follow_symlinks=False)
            try:
                test_home = test_root / "home"
                test_home.mkdir(mode=0o700)
                argv = [str(bubblewrap), "--unshare-user", "--unshare-all", "--disable-userns",
                        "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--clearenv",
                        "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
                        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
                        "--bind", str(test_root), "/test", "--bind", str(test_home), str(account_home),
                        "--setenv", "PATH", "/usr/local/bin:/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8",
                        "--setenv", "TMPDIR", "/tmp", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
                        "--chdir", "/test"]
                for path in ("/bin", "/sbin", "/lib", "/lib64"):
                    if Path(path).is_symlink():
                        argv += ["--symlink", os.readlink(path), path]
                    elif Path(path).is_dir():
                        argv += ["--ro-bind", path, path]
                for index, path in enumerate(inputs):
                    argv += ["--ro-bind", str(path), f"/inputs/{index}/{path.name}"]
                print(f"ANAMORPH_NATIVE_TEST_ROOT={test_root}", flush=True)
                status = run_isolated(argv + ["--"] + command, lambda: interruption is not None)
            finally:
                if not options.retain:
                    current = os.stat(test_root.name, dir_fd=parent_fd, follow_symlinks=False)
                    if not os.path.samestat(identity, current):
                        raise RuntimeError("The test directory identity changed during execution")
                    shutil.rmtree(test_root.name, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        for number, handler in old_handlers.items():
            signal.signal(number, handler)
    return 128 + interruption if interruption is not None else status


if __name__ == "__main__":
    raise SystemExit(main())
