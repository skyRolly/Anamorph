#!/usr/bin/env python3
"""Launch a Linux native test in a disposable bubblewrap filesystem."""

import argparse
from contextlib import suppress
import json
import os
from pathlib import Path
import pwd
import select
import shutil
import signal
import socket
import stat
import subprocess
import tempfile


def canonical_path(path):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError(f"Use an absolute path without symlinks: {path}")
    return path


def overlaps(left, right):
    return left.is_relative_to(right) or right.is_relative_to(left)


def namespace_pidfd(report, monitor_pid):
    pid = json.loads(report)["child-pid"]
    if type(pid) is not int or pid <= 1:
        raise RuntimeError("Bubblewrap did not report a valid namespace init PID")
    try:
        pidfd = os.pidfd_open(pid)
    except ProcessLookupError:
        return None
    try:
        fields = dict(line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines())
        namespace_pids = fields["NSpid"].split()
        # Setup may have failed and the reported numeric PID may have been reused.
        if int(fields["PPid"]) != monitor_pid or len(namespace_pids) < 2 or namespace_pids[-1] != "1":
            raise RuntimeError("Bubblewrap's reported PID does not name its namespace init")
    except BaseException:
        os.close(pidfd)
        raise
    return pidfd


def wait_for_namespace_exit(pidfd):
    # A monitor can report the command's status before PID 1 and its
    # descendants are gone. A pidfd becomes readable after namespace teardown.
    with suppress(ProcessLookupError):
        signal.pidfd_send_signal(pidfd, signal.SIGKILL)
    waiter = select.poll()
    waiter.register(pidfd, select.POLLIN)
    if not waiter.poll()[0][1] & select.POLLIN:
        raise RuntimeError("Could not verify that the sandbox namespace exited")


def run_isolated(argv, interrupted):
    if interrupted():
        return 0
    # A datagram socket keeps startup blocked if the controller closes its end.
    # A pipe would treat EOF as permission to start through --block-fd.
    start, blocked = socket.socketpair(type=socket.SOCK_DGRAM)
    with start, blocked:
        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd, encoding="ascii") as info, os.fdopen(write_fd, "wb") as reporter:
            command = [argv[0], "--info-fd", str(write_fd), "--block-fd", str(blocked.fileno()), *argv[1:]]
            with subprocess.Popen(command, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                                  pass_fds=(write_fd, blocked.fileno()), start_new_session=True) as monitor:
                reporter.close()
                blocked.close()
                try:
                    # Bubblewrap reports the clone before releasing it to
                    # set up mounts. Cancellation still waits for its identity.
                    report = info.read()
                    pidfd = namespace_pidfd(report, monitor.pid) if report else None
                    if pidfd is None:
                        # Without a report, setup has not reached the mounts.
                        # A reported PID that vanished also could not start.
                        status = monitor.wait()
                        if status == 0:
                            raise RuntimeError("Bubblewrap exited without a verified namespace")
                    else:
                        status = 0
                        try:
                            if not interrupted():
                                start.send(b"1")
                            while not interrupted():
                                try:
                                    status = monitor.wait(timeout=0.1)
                                    break
                                except subprocess.TimeoutExpired:
                                    pass
                        finally:
                            try:
                                wait_for_namespace_exit(pidfd)
                            finally:
                                os.close(pidfd)
                    return status if status >= 0 else 128 - status
                except BaseException:
                    # Keep the command blocked if identification failed.
                    monitor.kill()
                    raise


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
        if not shutil.rmtree.avoids_symlink_attacks:
            raise ValueError("The native test requires descriptor-safe Python directory removal")
        # Check kernel pidfd support before allocating a test directory.
        self_pidfd = os.pidfd_open(os.getpid())
        try:
            signal.pidfd_send_signal(self_pidfd, 0)
        finally:
            os.close(self_pidfd)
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
    except (AttributeError, KeyError, OSError, ValueError) as error:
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
            safe_to_remove = True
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
                safe_to_remove = False
                status = run_isolated(argv + ["--"] + command, lambda: interruption is not None)
                safe_to_remove = True
            finally:
                if not options.retain and safe_to_remove:
                    current = os.stat(test_root.name, dir_fd=parent_fd, follow_symlinks=False)
                    if not os.path.samestat(identity, current):
                        raise RuntimeError("The test directory identity changed during execution")
                    # Python 3.10 lacks rmtree's dir_fd argument. Use the
                    # already-open parent and rmtree's fd-safe traversal.
                    shutil.rmtree(f"/proc/self/fd/{parent_fd}/{test_root.name}")
        finally:
            os.close(parent_fd)
    finally:
        for number, handler in old_handlers.items():
            signal.signal(number, handler)
    return 128 + interruption if interruption is not None else status


if __name__ == "__main__":
    raise SystemExit(main())
