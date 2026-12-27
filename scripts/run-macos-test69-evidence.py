#!/usr/bin/env python3
"""Retain the actual macOS DSP binary and Test 69 evidence for the normal suites."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile


INPUT_BYTES = 2314240
OUTPUT_WORDS = 48128
PUBLICATION_WORDS = 94
CAPTURE_BYTES = (OUTPUT_WORDS + PUBLICATION_WORDS) * 8
ISOLATION = ("State filesystem isolation: path witnesses, protected snapshot, A-B-C-B/omitted return, "
             "override bypass, overlap, concurrent roots, fail-closed setup, disconnected release, "
             "replacement and interruption controls passed\n")
RESULT_LINE = re.compile(r"^\s*[+-]?\d+\s+checks\s*,|checks\s*,\s*\d+\s+failure|State filesystem isolation:")
COMPLETION_ERROR = "Expected a single passing DSP summary, State summary and isolation result in order"


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def command(args, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=True).stdout


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="ascii")


def require_default_build(source, build):
    expected = (source / "build").resolve(strict=True)
    selected = build.resolve(strict=True)
    if selected != expected:
        raise ValueError("The evidence runner only supports the build directory used by scripts/run-tests.sh")
    return selected


def checked_dsp_binary(source, receipt_binary):
    build = source / "build"
    expected = (build / "AnamorphTests_artefacts/Release/AnamorphTests").resolve(strict=True)
    if not receipt_binary.is_absolute() or receipt_binary.resolve(strict=True) != expected:
        raise ValueError("The receipt does not identify the default build's DSP executable")
    found = subprocess.run(["find", str(build), "-maxdepth", "8", "-name", "AnamorphTests",
                            "-type", "f", "-print0"], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, check=True).stdout.split(b"\0")
    found = [Path(os.fsdecode(item)).resolve(strict=True) for item in found if item]
    if found != [expected]:
        raise ValueError("DSP executable discovery does not uniquely select the receipted binary")
    return expected


def prepare(root, build):
    source = Path.cwd().resolve()
    build = require_default_build(source, build)
    binary = checked_dsp_binary(source, build / "AnamorphTests_artefacts/Release/AnamorphTests")
    root.mkdir(parents=True, exist_ok=False)
    head = command(["git", "rev-parse", "HEAD"]).strip()
    if head != os.environ.get("GITHUB_SHA"):
        raise ValueError("Checkout differs from the workflow source revision")
    if command(["git", "status", "--porcelain=v1", "--untracked-files=no"]).strip():
        raise ValueError("Tracked source is modified")
    tree = command(["git", "rev-parse", "HEAD^{tree}"]).strip()
    architectures = command(["lipo", "-archs", str(binary)]).split()
    if set(architectures) != {"arm64", "x86_64"}:
        raise ValueError(f"Expected universal DSP executable, got {architectures}")
    retained = root / "AnamorphTests-universal"
    sliced = root / "AnamorphTests-x86_64"
    shutil.copy2(binary, retained)
    command(["lipo", str(retained), "-thin", "x86_64", "-output", str(sliced)])
    if digest(binary) != digest(retained):
        raise ValueError("Retained executable differs from the executable to run")
    receipts = list(build.glob("juce-darwin-*/juce-src/anamorph-effective-juce.txt"))
    if len(receipts) != 1:
        raise ValueError("Expected exactly one prepared Darwin JUCE receipt")
    dependency = receipts[0].read_text(encoding="ascii").splitlines()
    pin = "ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a"
    patch = source / "cmake/patches/juce-9.0.7-darwin-ordered-confirmation.patch"
    if len(dependency) != 3 or dependency[:2] != [pin, digest(patch)] or not re.fullmatch(r"[0-9a-f]{64}", dependency[2]):
        raise ValueError("Prepared JUCE identity is incomplete or mismatched")
    (root / "effective-juce.txt").write_text("\n".join(dependency) + "\n", encoding="ascii")
    shutil.copyfile(build / "CMakeCache.txt", root / "CMakeCache.txt")
    (root / "dsp-commands.txt").write_text(command(["ninja", "-C", str(build), "-t", "commands", "AnamorphTests"]), encoding="utf-8")
    metadata_commands = {
        "mach-o-uuid": ["dwarfdump", "--uuid", str(retained)],
        "linked-libraries": ["otool", "-L", str(retained)],
        "clang": ["xcrun", "clang++", "--version"],
        "sdk": ["xcrun", "--sdk", "macosx", "--show-sdk-version"],
        "xcode": ["xcodebuild", "-version"],
        "os": ["sw_vers"],
        "kernel": ["uname", "-a"],
        "cpu": ["sysctl", "hw.model", "hw.machine", "hw.physicalcpu", "hw.logicalcpu"],
    }
    for name, args in metadata_commands.items():
        (root / f"{name}.txt").write_text(command(args), encoding="utf-8")
    ccache = shutil.which("ccache")
    if ccache:
        (root / "ccache-stats.txt").write_text(command([ccache, "--show-stats", "--verbose"]), encoding="utf-8")
    receipt = {
        "utc": utc(), "source_commit": head, "source_tree": tree,
        "run_id": os.environ.get("GITHUB_RUN_ID"), "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "run_number": os.environ.get("GITHUB_RUN_NUMBER"), "runner_image": os.environ.get("ImageOS"),
        "runner_image_version": os.environ.get("ImageVersion"),
        "cache_hit": os.environ.get("ANAMORPH_CCACHE_HIT"), "cache_tool": ccache,
        "executed_path": str(binary), "retained_path": str(retained),
        "universal_sha256": digest(retained), "x86_64_sha256": digest(sliced),
        "effective_juce": dependency,
    }
    write_json(root / "binary-receipt.json", receipt)
    print(f"Retained universal DSP binary {receipt['universal_sha256']}, x86_64 {receipt['x86_64_sha256']}")


def scan_capture(path, input_path, text):
    if not path.is_file() or path.stat().st_size != CAPTURE_BYTES:
        raise ValueError("Test 69 output capture is absent or has the wrong size")
    if not input_path.is_file() or input_path.stat().st_size != INPUT_BYTES:
        raise ValueError("Test 69 input capture is absent or has the wrong size")
    samples = path.read_bytes()
    pairs = list(struct.iter_unpack("<II", samples))
    audio = [i for i, (a, b) in enumerate(pairs[:OUTPUT_WORDS]) if a != b]
    published = [i for i, (a, b) in enumerate(pairs[OUTPUT_WORDS:]) if a != b]
    header = list(re.finditer(r"(?m)^  Test 69 \(1k\) .* gain at prepare: live=0x([0-9a-f]{8}) restore=0x([0-9a-f]{8})$", text))
    if len(header) != 1:
        raise ValueError("Test 69 (1k) gain observations are missing or ambiguous")
    start = text.rfind("  Test 69 FP before ScopedNoDenormals:", 0, header[0].start())
    end = text.find("  Test 69 capture:", header[0].end())
    if start < 0 or end < 0:
        raise ValueError("Test 69 (1k) observation block is incomplete")
    section = text[start:end]
    for stage in ("before ScopedNoDenormals", "inside ScopedNoDenormals", "live before prepare",
                  "live after prepare", "restore before prepare", "restore after prepare", "after comparison"):
        if f"Test 69 FP {stage}:" not in section:
            raise ValueError(f"Test 69 floating-point observation is missing: {stage}")
    for label, length, differences in (("output", OUTPUT_WORDS, audio),
                                       ("published", PUBLICATION_WORDS, published)):
        expected = rf"Test 69 {label}: (\d+)/{length} differing words"
        found = re.findall(expected, section)
        if len(found) != 1 or int(found[0]) != len(differences):
            raise ValueError(f"Test 69 {label} scan does not match the retained bytes")
    first = None
    if audio:
        index = audio[0]
        first = {"interleaved_index": index, "block": 1035 + index // 512,
                 "frame": (index // 2) % 256, "channel": index % 2,
                 "live_bits": f"0x{pairs[index][0]:08x}", "restore_bits": f"0x{pairs[index][1]:08x}"}
    return {
        "capture_sha256": digest(path), "input_sha256": digest(input_path),
        "capture_bytes": CAPTURE_BYTES, "input_bytes": INPUT_BYTES,
        "audio_mismatch_count": len(audio), "publication_mismatch_count": len(published),
        "gain_at_prepare_bits": {"live": "0x" + header[0][1], "restore": "0x" + header[0][2]},
        "first_audio_mismatch": first,
    }


def success_errors(text, capture):
    errors = []
    if capture is not None and (capture["audio_mismatch_count"] or capture["publication_mismatch_count"]):
        errors.append("Successful suite reported a Test 69 bit mismatch")

    # run-tests.sh runs DSP first. The State driver prints its own success
    # only after checking the full suite and all filesystem controls. Ignore
    # diagnostics such as the State integrity controls' "N checks, M failed".
    results = [line for line in text.splitlines(keepends=True) if RESULT_LINE.search(line)]
    failure = "[FAIL]" in text or "TESTS FAILED" in text or "full State suite failed or did not run" in text
    if (failure or len(results) != 3
            or not re.fullmatch(r"[1-9][0-9]* checks, 0 failures\n", results[0])
            or not re.fullmatch(r"[1-9][0-9]* checks, 0 failure\(s\)\n", results[1])
            or results[2] != ISOLATION):
        errors.append(COMPLETION_ERROR)
    return errors


def finalize(root):
    errors = []
    try:
        receipt = json.loads((root / "binary-receipt.json").read_text(encoding="ascii"))
        if digest(root / "AnamorphTests-universal") != receipt["universal_sha256"]:
            errors.append("Universal binary does not match its receipt")
        if digest(root / "AnamorphTests-x86_64") != receipt["x86_64_sha256"]:
            errors.append("x86_64 slice does not match its receipt")
        for architecture in ("arm64", "x86_64"):
            run = root / architecture
            result = json.loads((run / "result.json").read_text(encoding="ascii"))
            if result["architecture"] != architecture or result["evidence_errors"] or result["capture"] is None:
                errors.append(f"{architecture} execution evidence is incomplete")
                continue
            if digest(run / "full-suite.log") != result["full_suite_log_sha256"]:
                errors.append(f"{architecture} log differs from its receipt")
            text = (run / "full-suite.log").read_text(encoding="utf-8", errors="replace")
            capture = scan_capture(run / "test69.bin", run / "test69.bin.input", text)
            if capture != result["capture"]:
                errors.append(f"{architecture} capture differs from its receipt")
            if result["process_exit"] == 0:
                errors.extend(f"{architecture} {error}" for error in success_errors(text, capture))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        errors.append(f"Incomplete execution evidence: {exc}")
    write_json(root / "evidence-status.json", {"utc": utc(), "errors": errors})
    files = sorted(path for path in root.rglob("*") if path.is_file() and path.name != "SHA256SUMS")
    if any(path.is_symlink() for path in files):
        raise ValueError("Evidence contains a symbolic link")
    (root / "SHA256SUMS").write_text("".join(f"{digest(path)}  {path.relative_to(root).as_posix()}\n"
                                               for path in files), encoding="ascii")
    if errors:
        raise ValueError("; ".join(errors))
    print(f"Test 69 evidence manifest verified ({len(files)} files)")


def suite_status(returncode, timed_out, errors):
    if timed_out:
        return 124
    if returncode:
        return returncode if returncode > 0 else 128 - returncode
    return 1 if errors else 0


def test_suite_completion(root, binary, markers):
    from contextlib import redirect_stdout
    from io import StringIO

    dsp = "47 checks, 0 failures\n"
    state = "83 checks, 0 failure(s)\n"
    noise = ("ALL TESTS PASSED\nState test 8: preset save\n12 checks still pending\n"
             "  gate (b) manifest edited: 2 checks, 1 failed, dependent checks did not run\n")
    good = dsp + noise + state + ISOLATION
    cases = (
        ("valid", good, 0, 0),
        ("zero DSP", good.replace("47 checks", "0 checks"), 0, 1),
        ("duplicate DSP", dsp + good, 0, 1),
        ("conflicting DSP", "47 checks, 1 failures\n" + good, 0, 1),
        ("partial DSP", good + "partial47 checks, 1 failures\n", 0, 1),
        ("failed check", "  [FAIL] fixture\n" + good, 0, 1),
        ("prefixed failure", good + "suite: [FAIL] fixture\n", 0, 1),
        ("failed DSP banner", good.replace("ALL TESTS PASSED", "TESTS FAILED"), 0, 1),
        ("missing DSP", good.replace(dsp, ""), 0, 1),
        ("zero State", good.replace("83 checks", "0 checks"), 0, 1),
        ("missing State", good.replace(state, ""), 0, 1),
        ("duplicate State", good.replace(state, state * 2), 0, 1),
        ("conflicting State", good.replace(state, "83 checks, 1 failure(s)\n" + state), 0, 1),
        ("failed State driver", good + "AssertionError: full State suite failed or did not run\n", 0, 1),
        ("wrong order", state + dsp + ISOLATION, 0, 1),
        ("missing isolation", dsp + state, 0, 1),
        ("bad isolation", dsp + state + "State filesystem isolation: failed\n", 0, 1),
        ("truncated isolation", good[:-1], 0, 1),
        ("duplicate isolation", good + ISOLATION, 0, 1),
        ("failed suite", "  [FAIL] fixture\n47 checks, 1 failures\nTESTS FAILED\n", 1, 1),
        ("killed suite", "partial log", -9, 137),
    )
    previous = Path.cwd()
    try:
        os.chdir(root)
        for name, suffix, child, expected in cases:
            # Reuse the validated (1k) captures on both labels. This inert
            # script stands in for the native suites.
            invalid = child == 0 and expected != 0
            expected_errors = [COMPLETION_ERROR] if invalid else []
            (root / "suite.log").write_text(markers + suffix, encoding="ascii")
            (root / "scripts/run-tests.sh").write_text(
                'set -e\nln output.bin "$ANAMORPH_MATCH_REPREPARE_DUMP"\n'
                'ln input.bin "$ANAMORPH_MATCH_REPREPARE_DUMP.input"\ncat suite.log\n'
                + ("kill -KILL $$\n" if child == -9 else f"exit {child}\n"), encoding="ascii")
            with tempfile.TemporaryDirectory(dir=root) as directory, redirect_stdout(StringIO()):
                evidence = Path(directory)
                for retained in ("AnamorphTests-universal", "AnamorphTests-x86_64"):
                    shutil.copyfile(binary, evidence / retained)
                write_json(evidence / "binary-receipt.json", {
                    "executed_path": str(binary), "universal_sha256": digest(binary), "x86_64_sha256": digest(binary),
                })
                for architecture in ("arm64", "x86_64"):
                    status = run_suite(evidence, architecture)
                    path = evidence / architecture / "result.json"
                    result = json.loads(path.read_text(encoding="ascii"))
                    if (status != expected or result["process_exit"] != child or result["timed_out"]
                            or result["capture"] is None or result["evidence_errors"] != expected_errors):
                        raise AssertionError(f"Incorrect {architecture} result for {name}: {status}, {result}")
                    if invalid:
                        # A prior launcher might have accepted this exact log.
                        # Require finalization to check the bytes independently.
                        result["evidence_errors"] = []
                        write_json(path, result)
                try:
                    finalize(evidence)
                except ValueError as error:
                    if not invalid or any(f"{arch} {COMPLETION_ERROR}" not in str(error) for arch in ("arm64", "x86_64")):
                        raise
                else:
                    if invalid:
                        raise AssertionError(f"Finalization accepted {name}")
    finally:
        os.chdir(previous)


def self_test():
    def require(condition, message):
        if not condition:
            raise AssertionError(message)

    require(suite_status(0, False, []) == 0, "clean suite status")
    require(suite_status(0, False, ["missing capture"]) == 1, "evidence failure status")
    require(suite_status(42, False, ["missing capture"]) == 42, "original suite status")
    require(suite_status(-9, False, []) == 137, "signal status")
    require(suite_status(-9, True, []) == 124, "timeout status")
    with tempfile.TemporaryDirectory(prefix="anamorph-test69-evidence-") as tmp:
        root = Path(tmp)
        build = root / "build"
        alternate = root / "build-alt"
        binary = build / "AnamorphTests_artefacts/Release/AnamorphTests"
        other = alternate / "AnamorphTests_artefacts/Release/AnamorphTests"
        binary.parent.mkdir(parents=True)
        other.parent.mkdir(parents=True)
        binary.write_bytes(b"default")
        other.write_bytes(b"alternate")
        require(require_default_build(root, build) == build.resolve(), "default build selection")
        require(checked_dsp_binary(root, binary) == binary.resolve(), "default DSP discovery")
        alias = root / "build-link"
        alias.symlink_to(build, target_is_directory=True)
        require(require_default_build(root, alias) == build.resolve(), "equivalent build alias")
        for check in (lambda: require_default_build(root, alternate),
                      lambda: checked_dsp_binary(root, other)):
            try:
                check()
            except ValueError:
                pass
            else:
                raise AssertionError("An alternate build or executable was accepted")
        duplicate = build / "stale/AnamorphTests"
        duplicate.parent.mkdir()
        duplicate.write_bytes(b"stale")
        try:
            checked_dsp_binary(root, binary)
        except ValueError:
            pass
        else:
            raise AssertionError("Ambiguous DSP executable discovery was accepted")
        duplicate.unlink()
        actual = build / "actual/AnamorphTests"
        actual.parent.mkdir()
        binary.rename(actual)
        binary.symlink_to(actual)
        require(checked_dsp_binary(root, binary) == actual.resolve(), "discovered executable symlink target")
        binary.unlink()
        binary.symlink_to(other)
        try:
            checked_dsp_binary(root, binary)
        except ValueError:
            pass
        else:
            raise AssertionError("An undiscovered executable symlink target was accepted")
        binary.unlink()
        actual.rename(binary)
        bad_root = root / "wrong-receipt"
        bad_root.mkdir()
        (bad_root / "AnamorphTests-universal").write_bytes(other.read_bytes())
        (bad_root / "AnamorphTests-x86_64").write_bytes(other.read_bytes())
        write_json(bad_root / "binary-receipt.json", {
            "executed_path": str(other), "universal_sha256": digest(other),
            "x86_64_sha256": digest(other),
        })
        (root / "scripts").mkdir()
        (root / "scripts/run-tests.sh").write_text("touch launched\n", encoding="ascii")
        previous = Path.cwd()
        try:
            os.chdir(root)
            for check in (lambda: prepare(root / "wrong-preparation", alternate),
                          lambda: run_suite(bad_root, "arm64")):
                try:
                    check()
                except ValueError:
                    pass
                else:
                    raise AssertionError("A mismatched build reached preparation or execution")
            require(not (root / "wrong-preparation").exists(), "alternate preparation side effect")
            require(not (root / "launched").exists(), "wrong binary reached the suite")
        finally:
            os.chdir(previous)
        output = root / "output.bin"
        stimulus = root / "input.bin"
        output.write_bytes(bytes(CAPTURE_BYTES))
        stimulus.write_bytes(bytes(INPUT_BYTES))
        markers = ("  Test 69 FP before ScopedNoDenormals:\n"
                   "  Test 69 FP inside ScopedNoDenormals:\n"
                   "  Test 69 FP live before prepare:\n  Test 69 FP live after prepare:\n"
                   "  Test 69 FP restore before prepare:\n  Test 69 FP restore after prepare:\n"
                   "  Test 69 FP after comparison:\n"
                   "  Test 69 (1k) fixture gain at prepare: live=0x00000000 restore=0x00000000\n"
                   "  Test 69 output: 0/48128 differing words\n"
                   "  Test 69 published: 0/94 differing words\n  Test 69 capture:\n")
        require(scan_capture(output, stimulus, markers)["audio_mismatch_count"] == 0, "equal capture")
        test_suite_completion(root, binary, markers)
        payload = bytearray(output.read_bytes())
        struct.pack_into("<I", payload, 0, 0x3f800001)
        output.write_bytes(payload)
        one = markers.replace("output: 0/", "output: 1/")
        changed = scan_capture(output, stimulus, one)
        require(changed["audio_mismatch_count"] == 1, "one-word mismatch")
        require(changed["first_audio_mismatch"] == {"interleaved_index": 0, "block": 1035,
            "frame": 0, "channel": 0, "live_bits": "0x3f800001", "restore_bits": "0x00000000"},
            "mismatch location and bits")
        other_leg = ("  Test 69 (1j) other gain at prepare: live=0x00000000 restore=0x00000000\n"
                     "  Test 69 output: 2/48128 differing words\n")
        require(scan_capture(output, stimulus, other_leg + one)["audio_mismatch_count"] == 1,
                "a separate leg must not alter the (1k) scan")
        for text in (markers, one.replace("Test 69 FP restore after prepare:", "missing")):
            try:
                scan_capture(output, stimulus, text)
            except ValueError:
                pass
            else:
                raise AssertionError("A bad capture or missing observation was accepted")
        output.write_bytes(b"truncated")
        try:
            scan_capture(output, stimulus, markers)
        except ValueError:
            pass
        else:
            raise AssertionError("Truncated capture was accepted")
    print("Test 69 evidence self-test passed (identity, status, completion, capture, mismatch and truncation)")


def run_suite(root, architecture):
    receipt = json.loads((root / "binary-receipt.json").read_text(encoding="ascii"))
    source = Path.cwd().resolve()
    require_default_build(source, source / "build")
    binary = checked_dsp_binary(source, Path(receipt["executed_path"]))
    if digest(binary) != receipt["universal_sha256"] or digest(root / "AnamorphTests-universal") != receipt["universal_sha256"]:
        raise ValueError("Executable changed after its receipt")
    if digest(root / "AnamorphTests-x86_64") != receipt["x86_64_sha256"]:
        raise ValueError("Retained x86_64 slice changed after its receipt")
    run = root / architecture
    run.mkdir(exist_ok=False)
    capture = run / "test69.bin"
    log = run / "full-suite.log"
    environment = os.environ.copy()
    environment.pop("ANAMORPH_TESTS_NO_FTZ", None)
    environment["ANAMORPH_MATCH_REPREPARE_DUMP"] = str(capture)
    if architecture == "x86_64":
        environment["ANAMORPH_TEST_RUNNER"] = "arch -x86_64"
        environment["ROSETTA_ADVERTISE_AVX"] = "1"
    else:
        environment.pop("ANAMORPH_TEST_RUNNER", None)
        environment.pop("ROSETTA_ADVERTISE_AVX", None)
    started = utc()
    timed_out = False
    with log.open("wb") as output:
        process = subprocess.Popen(["bash", "scripts/run-tests.sh"], stdout=output,
                                   stderr=subprocess.STDOUT, env=environment, start_new_session=True)
        try:
            process.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
    text = log.read_text(encoding="utf-8", errors="replace")
    sys.stdout.write(text)
    sys.stdout.flush()
    errors = []
    capture_receipt = None
    try:
        capture_receipt = scan_capture(capture, Path(str(capture) + ".input"), text)
    except (ValueError, OSError) as exc:
        errors.append(str(exc))
    try:
        if digest(binary) != receipt["universal_sha256"]:
            errors.append("Executable changed during the full suite")
    except OSError as exc:
        errors.append(f"Executable is unavailable after the full suite: {exc}")
    if process.returncode == 0:
        errors.extend(success_errors(text, capture_receipt))
    result = {
        "architecture": architecture, "started_utc": started, "completed_utc": utc(),
        "command": ["bash", "scripts/run-tests.sh"], "executed_dsp_path": str(binary),
        "environment": {key: environment.get(key) for key in ("ANAMORPH_MATCH_REPREPARE_DUMP", "ANAMORPH_TEST_RUNNER", "ROSETTA_ADVERTISE_AVX")},
        "process_exit": process.returncode, "timed_out": timed_out, "evidence_errors": errors,
        "full_suite_log_sha256": digest(log), "capture": capture_receipt,
    }
    write_json(run / "result.json", result)
    print(f"Test 69 {architecture}: process exit {process.returncode}, timeout {timed_out}, evidence errors {errors}")
    return suite_status(process.returncode, timed_out, errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("self-test", "prepare", "finalize", "arm64", "x86_64"))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--build", type=Path, default=Path("build"))
    args = parser.parse_args()
    try:
        if args.mode != "prepare" and args.build != Path("build"):
            raise ValueError("--build may only be selected for preparation")
        if args.mode == "self-test":
            self_test()
            return 0
        if args.root is None:
            parser.error("--root is required outside self-test")
        if args.mode == "prepare":
            prepare(args.root, args.build)
            return 0
        if args.mode == "finalize":
            finalize(args.root)
            return 0
        return run_suite(args.root, args.mode)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Test 69 evidence failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
