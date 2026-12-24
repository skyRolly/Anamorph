"""Replay constructed AppKit events through a test-owned Anamorph editor peer."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time


TIMEOUT = 120
SUCCESS = re.compile(rb"[1-9][0-9]* checks, 0 failure\(s\) in test-owned AppKit peer replay\n")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def query(*args):
    return subprocess.check_output(args, text=True).strip()


def build_receipt(binary, revision):
    if revision != os.environ.get("GITHUB_SHA"):
        raise ValueError("AppKit replay checkout differs from the CI revision")
    run_id, attempt = os.environ.get("GITHUB_RUN_ID", ""), os.environ.get("GITHUB_RUN_ATTEMPT", "")
    if not run_id.isdecimal() or not attempt.isdecimal():
        raise ValueError("AppKit replay is missing its CI run and attempt identity")
    # The job chmods the shell scripts before the self-tests. Verify tracked contents.
    if query("git", "-c", "core.filemode=false", "status", "--porcelain=v1", "--untracked-files=no"):
        raise ValueError("Tracked source contents changed before the AppKit replay")
    build = Path("build")
    if binary != (build / "AnamorphStateTests_artefacts/Release/AnamorphStateTests").resolve(strict=True):
        raise ValueError("AppKit replay is not using the CI Release State executable")

    keys = {"ANAMORPH_BUILD_NUMBER", "ANAMORPH_JUCE_TAG", "ANAMORPH_JUCE_VERSION",
            "CMAKE_BUILD_TYPE", "CMAKE_CXX_COMPILER", "CMAKE_OSX_ARCHITECTURES", "CMAKE_OSX_DEPLOYMENT_TARGET"}
    config = {}
    for line in (build / "CMakeCache.txt").read_text(encoding="utf-8").splitlines():
        name, _, entry = line.partition(":")
        if name in keys and "=" in entry:
            config[name] = entry.partition("=")[2]
    if (config.keys() != keys or any(not value for value in config.values())
            or config["CMAKE_BUILD_TYPE"] != "Release" or config["CMAKE_OSX_ARCHITECTURES"] != "x86_64"):
        raise ValueError("Incomplete or unexpected native Intel Release build configuration")

    pin, version = config["ANAMORPH_JUCE_TAG"], config["ANAMORPH_JUCE_VERSION"]
    if not re.fullmatch(r"[a-f0-9]{40}", pin) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("JUCE revision or version is missing or malformed")
    patch_hash = sha256(Path(f"cmake/patches/juce-{version}-darwin-ordered-confirmation.patch"))
    receipt = build / f"juce-darwin-{pin}-{patch_hash}/juce-src/anamorph-effective-juce.txt"
    dependency = receipt.read_text(encoding="ascii").splitlines()
    if (len(dependency) != 3 or dependency[:2] != [pin, patch_hash]
            or not re.fullmatch(r"[a-f0-9]{64}", dependency[2])):
        raise ValueError("AppKit replay JUCE receipt differs from the configured pin or overlay")

    architecture = query("lipo", "-archs", str(binary))
    uuid = query("dwarfdump", "--uuid", str(binary))
    if architecture != "x86_64" or not re.match(r"UUID: [a-fA-F0-9-]{36} \(x86_64\) ", uuid):
        raise ValueError("AppKit replay is missing the thin Intel Mach-O executable or UUID")
    return {
        "source_commit": revision, "source_tree": query("git", "rev-parse", "HEAD^{tree}"),
        "run_id": run_id, "run_attempt": attempt,
        "runner_image": os.environ.get("ImageOS"), "runner_image_version": os.environ.get("ImageVersion"),
        "build_configuration": config, "effective_juce": dependency,
        "mach_o_uuid": uuid, "architecture": architecture, "os": query("sw_vers"),
        "cpu": query("sysctl", "-n", "machdep.cpu.brand_string"),
        "compiler": query(config["CMAKE_CXX_COMPILER"], "--version"),
        "sdk": query("xcrun", "--sdk", "macosx", "--show-sdk-version"),
    }


# Native Intel evidence only. Read the existing committed prefix without
# changing the child's recording protocol. The final trace is authoritative.
HEADER = struct.Struct("<8sIIIIQ")
EVENT = struct.Struct("<QQQII")
THREAD_INFO = struct.Struct("<QQ8i64x")  # XNU proc_threadinfo, no thread name
SAMPLE_PERIOD = 0.1


def first_wait(path, seen=5):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb", buffering=0):
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("non-regular pump trace")
        data = os.pread(fd, HEADER.size + 5 * EVENT.size, 0)
        if len(data) < HEADER.size or not any(data[:HEADER.size]):
            return None  # the child may still be preparing the mapped file
        magic, version, capacity, count, dropped, reserved = HEADER.unpack_from(data)
        if ((magic, version, capacity, reserved) != (b"AKTPUMP3", 3, 32768, 0)
                or count > capacity or dropped):
            raise ValueError("unavailable pump prefix")
        if count < 5:
            return None
        start = list(EVENT.iter_unpack(data[HEADER.size:]))
        if ([r[3] for r in start] != [2, 1, 3, 4, 5] or any(r[4] != 1 for r in start)
                or not start[2][2] or start[2][2] != start[4][2] or start[3][2] != 1):
            raise ValueError("unbound first text wait")
        # Do not restart sampling if a delayed callback appends after waitResult.
        if count < seen:
            raise ValueError("pump prefix regressed")
        length = (count - seen) * EVENT.size
        tail = os.pread(fd, length, HEADER.size + seen * EVENT.size)
        if len(tail) != length:
            raise ValueError("short pump prefix")
        for _, _, _, point, case in EVENT.iter_unpack(tail):
            if case != 1 or point == 19:
                return False
            if not 6 <= point <= 20:
                raise ValueError("invalid pump activity")
        return start[4][2], count


def thread_query():
    # Darwin libproc is version-sensitive. Only query our unreaped child
    # using the kernel thread ID, never a pthread handle or a guessed PID.
    import ctypes
    query = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True).proc_pidinfo
    query.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    query.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(THREAD_INFO.size)

    def sample(pid, tid):
        ctypes.set_errno(0)
        before = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
        size = query(pid, 15, tid, buffer, THREAD_INFO.size)  # PROC_PIDTHREADID64INFO
        after = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
        if size != THREAD_INFO.size or after < before:
            raise ValueError(f"thread query size={size}, errno={ctypes.get_errno()}")
        user, system, _, _, state, *_ = THREAD_INFO.unpack(buffer.raw)
        return before, after, state, user + system
    return sample


def wait_observed(process, timeout, path, evidence):
    deadline = time.monotonic() + timeout
    samples = evidence["samples"] = []
    query = None
    seen = 5
    # One absolute watchdog budget. Leave the final interval to wait().
    def room():
        return deadline - time.monotonic() > 2 * SAMPLE_PERIOD

    while room() and len(samples) < 1200:
        try:
            return process.wait(timeout=SAMPLE_PERIOD)
        except subprocess.TimeoutExpired:
            pass
        try:
            if not room():
                break
            current = first_wait(path, seen)
            if current is False:
                evidence["stop"] = "past first wait"
                break
            if current is None:
                continue
            tid, seen = current
            if query is None:
                query = thread_query()
            if not room():
                break
            before, after, state, cpu = query(process.pid, tid)
            samples.append(dict(tid=tid, prefix=seen, before_ns=before, after_ns=after,
                                run_state=state, cpu_ns=cpu))
        except Exception as exc:
            # Failure of optional, read-only evidence cannot mask the process status.
            evidence["unavailable"] = str(exc)
            break
    return process.wait(timeout=max(0.0, deadline - time.monotonic()))


def capture_probe(command, env, log, timeout, samples):
    # Keep raw bytes available as the test writes them, including on timeout.
    with log.open("xb") as output, subprocess.Popen(command, env=env, stdout=output,
                                                     stderr=subprocess.STDOUT) as process:
        started = utc()
        try:
            status = wait_observed(process, timeout, Path(env["ANAMORPH_APPKIT_PUMP_TRACE"]), samples)
            return started, status, False
        except subprocess.TimeoutExpired:
            process.kill()
            return started, process.wait(), True


def run_with_evidence(command, env, root, revision, binary_hash, timeout=TIMEOUT):
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    binary = Path(command[0])
    retained = root / "AnamorphStateTests"
    log = root / "appkit.log"
    receipt = root / "binary-receipt.json"
    pump_trace = root / "appkit-pump.bin"
    result = {"command": command, "timeout_seconds": timeout, "process_started_utc": None,
              "process_exit": None, "timed_out": False, "evidence_errors": []}
    errors = result["evidence_errors"]
    try:
        identity = build_receipt(binary, revision)
        shutil.copy2(binary, retained)
        if sha256(retained) != binary_hash or sha256(binary) != binary_hash:
            raise ValueError("Retained AppKit replay executable differs from the execution target")
        identity.update(executed_path=str(binary), retained_path=retained.name, sha256=binary_hash)
        receipt.write_text(json.dumps(identity, indent=2) + "\n", encoding="ascii")
        probe_env = dict(env, ANAMORPH_APPKIT_PUMP_TRACE=str(pump_trace.resolve()))
        result["first_wait"] = {}
        started, code, timed_out = capture_probe(command, probe_env, log, timeout, result["first_wait"])
        result.update(process_started_utc=started, process_exit=code, timed_out=timed_out)
        result["process_completed_utc"] = utc()
        if sha256(retained) != binary_hash or sha256(binary) != binary_hash:
            errors.append("AppKit replay executable changed during execution")
        output = log.read_bytes()
        result["log_sha256"] = hashlib.sha256(output).hexdigest()
        if not output:
            errors.append("AppKit replay output is empty")
        if code == 0 and not timed_out and sum(bool(SUCCESS.fullmatch(line)) for line in output.splitlines(keepends=True)) != 1:
            errors.append("AppKit replay success marker is missing or ambiguous")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        errors.append(str(error))

    try:
        if log.exists():
            with log.open("rb") as stream:
                shutil.copyfileobj(stream, sys.stdout.buffer)
            sys.stdout.buffer.flush()
    except OSError as error:
        errors.append(f"Could not read back the AppKit replay output: {error}")

    try:
        payloads = (retained, receipt, log)
        manifest = {path.name: sha256(path) for path in payloads if path.is_file()}
        if result["process_exit"] == 0 and len(manifest) != len(payloads):
            errors.append("AppKit replay evidence payload is missing")
        if receipt.name in manifest and manifest.get(retained.name) != binary_hash:
            errors.append("Retained AppKit replay executable differs from its original SHA-256")
        if "log_sha256" in result and result["log_sha256"] != manifest.get(log.name):
            errors.append("AppKit replay log changed before manifest generation")
        try:
            if pump_trace.is_file() and not pump_trace.is_symlink():
                manifest[pump_trace.name] = sha256(pump_trace)
        except OSError as error:
            # Optional instrumentation cannot promote a pass to failure or
            # override a failed child's exit/timeout.
            result["pump_observation_error"] = str(error)
        record = root / "result.json"
        record.write_text(json.dumps(result, indent=2) + "\n", encoding="ascii")
        manifest[record.name] = sha256(record)
        (root / "SHA256SUMS").write_text("".join(f"{digest}  {name}\n" for name, digest in manifest.items()),
                                         encoding="ascii")
    except OSError as error:
        errors.append(f"Could not complete the AppKit replay manifest: {error}")

    if errors:
        print(f"AppKit replay evidence failed: {'; '.join(errors)}", file=sys.stderr, flush=True)
    if result["timed_out"]:
        print(f"AppKit replay unavailable or failed: timed out after {timeout} seconds", file=sys.stderr, flush=True)
        return 2  # Same timeout status as the original launcher.
    if result["process_exit"]:
        return result["process_exit"]
    return 2 if errors or result["process_exit"] is None else 0


def observation_controls(root):
    # No AppKit or scheduler privileges required. This fixture exercises
    # binding, a split query, unavailable observations and the single deadline.
    from types import SimpleNamespace
    from unittest.mock import Mock, patch
    import ctypes

    path = root / "prefix"
    prefix = HEADER.pack(b"AKTPUMP3", 3, 32768, 6, 0, 0)
    for point, value in [(2, 36), (1, 1), (3, 711), (4, 1), (5, 711), (6, 1)]:
        prefix += EVENT.pack(10, 0, value, point, 1)
    path.write_bytes(prefix)
    if first_wait(path) != (711, 6):
        raise AssertionError("first text wait was not identified")
    path.write_bytes(prefix[:-32] + EVENT.pack(20, 0, 0, 19, 1))
    if first_wait(path) is not False:
        raise AssertionError("sampled beyond waitResult")
    path.write_bytes(HEADER.pack(b"AKTPUMP3", 3, 32768, 8, 0, 0) + prefix[HEADER.size:]
                     + EVENT.pack(20, 0, 0, 19, 1) + EVENT.pack(25, 0, 0, 12, 1))
    if first_wait(path, 6) is not False:
        raise AssertionError("late callback reopened sampling")
    path.write_bytes(prefix.replace(struct.pack("<Q", 711), struct.pack("<Q", 712), 1))
    try:
        first_wait(path)
    except ValueError:
        pass
    else:
        raise AssertionError("sampled an unrelated thread")
    path.write_bytes(prefix)

    def query(pid, flavor, tid, buffer, size):
        if (pid, flavor, tid, size) != (123, 15, 711, 112):
            raise AssertionError("wrong native observation target")
        struct.pack_into("<QQ8xi", buffer, 0, 2000, 3000, 3)
        return size

    api = SimpleNamespace(proc_pidinfo=Mock(side_effect=query))
    expired = subprocess.TimeoutExpired(["fixture"], SAMPLE_PERIOD)
    process = SimpleNamespace(pid=123, wait=Mock(side_effect=[expired, expired, 17]))
    with patch.object(ctypes, "CDLL", return_value=api), \
            patch.object(time, "CLOCK_MONOTONIC_RAW", 4, create=True), \
            patch.object(time, "clock_gettime_ns", side_effect=[100, 105, 115, 120]), \
            patch.object(time, "monotonic", side_effect=[10, 10, 10.1, 10.1, 10.25, 10.35, 10.35, 10.875, 10.875]):
        evidence = {}
        status = wait_observed(process, 1, path, evidence)
    if (status != 17 or process.wait.call_args.kwargs["timeout"] != 0.125
            or evidence["samples"] != [dict(tid=711, prefix=6, before_ns=a, after_ns=b,
                                            run_state=3, cpu_ns=5000) for a, b in [(100, 105), (115, 120)]]):
        raise AssertionError("original exit, watchdog or sample changed")

    process.wait = Mock(side_effect=[expired, 23])
    with patch.object(time, "monotonic", side_effect=[10, 10, 11.1, 11.1]):
        evidence = {}
        status = wait_observed(process, 1, path, evidence)
    if status != 23 or process.wait.call_args.kwargs["timeout"] != 0 or evidence != {"samples": []}:
        raise AssertionError("observation after budget or renewed deadline")

    process.wait = Mock(side_effect=[expired, 23])
    api.proc_pidinfo = Mock(return_value=111)
    with patch.object(ctypes, "CDLL", return_value=api), \
            patch.object(time, "CLOCK_MONOTONIC_RAW", 4, create=True), \
            patch.object(time, "clock_gettime_ns", side_effect=[100, 105]):
        evidence = {}
        status = wait_observed(process, 1, path, evidence)
    if status != 23 or evidence["samples"] or "size=111" not in evidence.get("unavailable", ""):
        raise AssertionError("short query produced evidence or masked a failure")


def self_test():
    # Run real fixture children with platform-neutral output; no native replay is launched.
    from contextlib import redirect_stderr, redirect_stdout
    from types import SimpleNamespace
    from unittest.mock import patch

    binary = Path(sys.executable).resolve(strict=True)
    content_hash = sha256(binary)
    success = "123 checks, 0 failure(s) in test-owned AppKit peer replay"
    cases = (
        ("pass", f"print({success!r})", 0, 0, False, False),
        ("failure", "print('fixture failure'); raise SystemExit(17)", 17, 17, False, False),
        ("failure-no-output", "raise SystemExit(17)", 17, 17, False, True),
        ("no-output", "pass", 2, 0, False, True),
        ("truncated", f"print({success!r}, end='')", 2, 0, False, True),
        ("timeout", "import time; print('partial output', flush=True); time.sleep(20)", 2, -9, True, False),
        ("trace-timeout", "import os, pathlib, time; "
         "pathlib.Path(os.environ['ANAMORPH_APPKIT_PUMP_TRACE']).write_bytes(b'partial pump evidence'); "
         "print('partial output', flush=True); time.sleep(20)", 2, -9, True, False),
    )
    with tempfile.TemporaryDirectory(prefix="anamorph-appkit-evidence-control-") as directory:
        root = Path(directory)
        observation_controls(root)
        with open(os.devnull, "w") as quiet, redirect_stdout(quiet), redirect_stderr(quiet), \
                patch(__name__ + ".build_receipt", return_value={"source_commit": "fixture"}):
            for name, code, status, exit_code, timed_out, errors in cases:
                case = root / name
                command = [str(binary), "-c", code]
                outcome = run_with_evidence(command, os.environ, case, "fixture", content_hash,
                                            timeout=2 if timed_out else TIMEOUT)
                result = json.loads((case / "result.json").read_text(encoding="ascii"))
                captured = (case / "appkit.log").read_bytes()
                if (outcome != status or not result["process_started_utc"] or not result["process_completed_utc"]
                        or result["process_exit"] != exit_code or result["timed_out"] != timed_out
                        or bool(result["evidence_errors"]) != errors or result["log_sha256"] != sha256(case / "appkit.log")
                        or (timed_out and captured != b"partial output\n") or sha256(case / "AnamorphStateTests") != content_hash):
                    raise AssertionError(f"Incorrect AppKit evidence outcome for {name}")
                fields = (line.split("  ", 1) for line in (case / "SHA256SUMS").read_text(encoding="ascii").splitlines())
                rows = {file: digest for digest, file in fields}
                expected_names = {"AnamorphStateTests", "appkit.log", "binary-receipt.json", "result.json"}
                if name == "trace-timeout":
                    expected_names.add("appkit-pump.bin")
                    if (case / "appkit-pump.bin").read_bytes() != b"partial pump evidence":
                        raise AssertionError("AppKit pump evidence was lost after watchdog timeout")
                if rows.keys() != expected_names:
                    raise AssertionError(f"Incomplete AppKit evidence manifest for {name}")
                for file, digest in rows.items():
                    if sha256(case / file) != digest:
                        raise AssertionError(f"Incorrect AppKit evidence manifest for {name}/{file}")

            case = root / "trace-read-failure"
            command = [str(binary), "-c", "import os, pathlib; "
                       "pathlib.Path(os.environ['ANAMORPH_APPKIT_PUMP_TRACE']).write_bytes(b'owned trace'); "
                       f"print({success!r})"]
            original_sha256 = sha256

            def interrupt_optional_trace_hash(path):
                if path.name == "appkit-pump.bin":
                    raise OSError("fixture trace read failure")
                return original_sha256(path)

            with patch(__name__ + ".sha256", side_effect=interrupt_optional_trace_hash):
                outcome = run_with_evidence(command, os.environ, case, "fixture", content_hash)
            result = json.loads((case / "result.json").read_text(encoding="ascii"))
            if (outcome != 0 or result["process_exit"] != 0 or result["evidence_errors"]
                    or result.get("pump_observation_error") != "fixture trace read failure"
                    or "appkit-pump.bin" in (case / "SHA256SUMS").read_text(encoding="ascii")):
                raise AssertionError("An optional AppKit pump read error changed the replay gate")

            case = root / "wrong-binary"
            command = [str(binary), "-c", f"print({success!r})"]
            outcome = run_with_evidence(command, os.environ, case, "fixture", "0" * 64)
            result = json.loads((case / "result.json").read_text(encoding="ascii"))
            if (outcome != 2 or result["process_started_utc"] is not None or result["process_exit"] is not None
                    or not result["evidence_errors"] or (case / "appkit.log").exists()):
                raise AssertionError("An unverified binary was allowed to run")
            try:
                run_with_evidence(command, os.environ, case, "fixture", content_hash)
            except FileExistsError:
                pass
            else:
                raise AssertionError("An existing AppKit evidence directory was overwritten")

            case = root / "readback-failure"

            def fail_readback(_):
                (case / "AnamorphStateTests").write_bytes(b"changed after execution")
                raise BrokenPipeError("fixture console failure")

            command = [str(binary), "-c", "print('fixture failure'); raise SystemExit(17)"]
            with redirect_stdout(SimpleNamespace(buffer=SimpleNamespace(write=fail_readback))):
                outcome = run_with_evidence(command, os.environ, case, "fixture", content_hash)
            result = json.loads((case / "result.json").read_text(encoding="ascii"))
            if (outcome != 17 or result["process_exit"] != 17
                    or not any("fixture console failure" in error for error in result["evidence_errors"])
                    or not any("original SHA-256" in error for error in result["evidence_errors"])):
                raise AssertionError("Final evidence checks lost a readback error or the original process exit")
    print("AppKit evidence controls passed (capture, failure, timeout, missing or truncated output, and unexecuted probe)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", nargs="?", type=Path)
    parser.add_argument("--comparison", action="store_true", help="verify an unpatched Darwin build")
    parser.add_argument("--evidence-dir", type=Path, help="retain native Intel CI replay identity, output and result")
    parser.add_argument("--self-test", action="store_true", help="exercise evidence capture with portable fixture processes")
    args = parser.parse_args()
    if args.self_test:
        if args.executable or args.comparison or args.evidence_dir:
            parser.error("--self-test takes no replay arguments")
        self_test()
        return 0
    if args.executable is None:
        parser.error("the replay executable is required")
    if args.comparison and args.evidence_dir:
        parser.error("native Intel CI evidence requires the prepared Darwin build")
    if sys.platform != "darwin":
        parser.error("actual AppKit peer execution requires macOS")
    try:
        binary = args.executable.resolve(strict=True)
        digest = sha256(binary)
        revision = query("git", "rev-parse", "HEAD")
        option = "--editor-darwin-return-key-comparison" if args.comparison else "--editor-darwin-return-key-probe"
        print(f"AppKit peer replay {utc()}", flush=True)
        print(f"source={revision} executable={binary} sha256={digest}", flush=True)
        print(f"os={platform.platform()} cpu={platform.machine()} mode={option}", flush=True)
        print("Test-owned window, constructed NSEvent replay, 48000 Hz, buffer 128, no audio device", flush=True)
        with tempfile.TemporaryDirectory(prefix="anamorph-darwin-key-replay-") as directory:
            env = dict(os.environ, TMPDIR=directory)
            command = [str(binary), option]
            if args.evidence_dir:
                return run_with_evidence(command, env, args.evidence_dir, revision, digest)
            return subprocess.run(command, env=env, timeout=TIMEOUT, check=False).returncode
    except (OSError, subprocess.SubprocessError) as error:
        print(f"AppKit replay unavailable or failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
