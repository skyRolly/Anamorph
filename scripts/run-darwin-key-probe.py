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
import subprocess
import sys
import tempfile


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


def capture_probe(command, env, log, timeout):
    # Keep raw bytes available as the test writes them, including on timeout.
    with log.open("xb") as output, subprocess.Popen(command, env=env, stdout=output,
                                                     stderr=subprocess.STDOUT) as process:
        started = utc()
        try:
            # A live trace read could block past the deadline and let a
            # late zero exit win. Inspect optional evidence only after reap.
            return started, process.wait(timeout=timeout), False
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
        started, code, timed_out = capture_probe(command, probe_env, log, timeout)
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


def self_test():
    # Run real fixture children with platform-neutral output; no native replay is launched.
    from contextlib import nullcontext, redirect_stderr, redirect_stdout
    from types import SimpleNamespace
    from unittest.mock import patch

    binary = Path(sys.executable).resolve(strict=True)
    content_hash = sha256(binary)
    success = "123 checks, 0 failure(s) in test-owned AppKit peer replay"

    # A live trace read used to keep the launcher out of wait() until after
    # a late child had exited zero. Stall that read past both the two-second
    # budget and the child's success marker. The watchdog must win.
    def stall_trace_read(*_):
        import time
        time.sleep(4)
        return b""

    cases = (
        ("late-success", "import os, pathlib, time; "
         "pathlib.Path(os.environ['ANAMORPH_APPKIT_PUMP_TRACE']).write_bytes(b'partial pump evidence'); "
         f"print('partial output', flush=True); time.sleep(3); print({success!r})", 2, -9, True, False),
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
        with open(os.devnull, "w") as quiet, redirect_stdout(quiet), redirect_stderr(quiet), \
                patch(__name__ + ".build_receipt", return_value={"source_commit": "fixture"}):
            for name, code, status, exit_code, timed_out, errors in cases:
                case = root / name
                command = [str(binary), "-c", code]
                stall = patch.object(os, "pread", stall_trace_read, create=True)
                with stall if name == "late-success" else nullcontext():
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
                if name in ("trace-timeout", "late-success"):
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
    print("AppKit evidence controls passed (capture, failure, timeout, late success, missing or truncated output, and unexecuted probe)")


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
