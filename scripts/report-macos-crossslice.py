#!/usr/bin/env python3
"""Build and compare the two A7-5E flag pairs without gating a release."""

from contextlib import contextmanager, redirect_stdout
from hashlib import sha256
from io import StringIO
import argparse
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


SCRIPTS = Path(__file__).resolve().parent
DUMP_NAME = "AnamorphDspDump"
PARTS = (("def", "shipped flags", ""),
         ("noc", "-ffp-contract=off on both", "-ffp-contract=off"))
DIFFERENCE_LABELS = {
    (True, False): "Hash only",
    (False, True): "Latency only",
    (True, True): "Hash and latency",
}


def run(args, phase, stderr=subprocess.PIPE):
    try:
        result = subprocess.run(args, stdout=subprocess.PIPE, stderr=stderr, check=False)
    except OSError as error:
        raise ValueError(f"{phase} did not start: {error}") from error
    if result.returncode != 0:
        output = result.stderr or result.stdout
        tail = output.decode("utf-8", errors="replace").replace("\0", "\n").strip().splitlines()[-1:]
        detail = f" ({tail[0]})" if tail else ""
        raise ValueError(f"{phase} exited {result.returncode}{detail}")
    return result.stdout


def check_rosetta(root):
    prefix = ["arch", "-x86_64"]
    run([*prefix, "/usr/bin/true"], "Rosetta prerequisite")
    probe = root / "avx2probe.c"
    probe.write_text("#include <immintrin.h>\n"
                     "int main(void){__m256i a=_mm256_set1_epi32(1);a=_mm256_add_epi32(a,a);"
                     "return _mm256_extract_epi32(a,0)-2;}\n", encoding="ascii")
    binary = root / "avx2probe"
    run(["cc", "-arch", "x86_64", "-march=haswell", "-O0", probe, "-o", binary], "AVX2 probe build")
    run([*prefix, binary], "Rosetta AVX2 prerequisite")


def select_dump(root, arch):
    matches = run(["find", root, "-name", DUMP_NAME, "-type", "f", "-print0"], f"{arch} discovery")
    found = [Path(os.fsdecode(path)) for path in matches.split(b"\0") if path]
    binary = root / f"{DUMP_NAME}_artefacts/Release/{DUMP_NAME}"
    if found != [binary] or not os.access(binary, os.X_OK) or binary.resolve(strict=True) != binary:
        raise ValueError(f"{arch} discovery requires exactly one executable at "
                         f"{binary.relative_to(root)}, found {len(found)} candidate(s)")
    return binary


def run_dump(root, arch, flags, juce, self_check_header):
    run(["cmake", "-B", root, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
         "-DANAMORPH_BUILD_DSPDUMP=ON", "-DANAMORPH_BUILD_TESTS=OFF",
         "-DANAMORPH_BUILD_STANDALONE=OFF", f"-DCMAKE_OSX_ARCHITECTURES={arch}",
         "-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13", f"-DCMAKE_CXX_FLAGS={flags}",
         f"-DANAMORPH_JUCE_PATH={juce}"], f"{arch} configure")
    run(["cmake", "--build", root, "--target", DUMP_NAME], f"{arch} build")
    binary = select_dump(root, arch)
    slices = run(["lipo", "-archs", binary], f"{arch} slice inspection").decode("ascii").split()
    if slices != [arch]:
        raise ValueError(f"{arch} expected a thin {arch} executable, found {slices}")
    digest = sha256(binary.read_bytes()).hexdigest()
    command = [binary] if arch == "arm64" else ["arch", "-x86_64", binary]
    self_check = run([*command, "--self-check"], f"{arch} self-check").decode("utf-8").strip()
    if not self_check_header.fullmatch(self_check):
        raise ValueError(f"{arch} self-check completion marker missing or malformed")
    dump = run(command, f"{arch} dump", stderr=subprocess.STDOUT)
    if sha256(binary.read_bytes()).hexdigest() != digest:
        raise ValueError(f"{arch} executable changed during measurement")
    return dump, digest


def compare_dumps(arm, intel, parse_dump):
    pairs = []
    for arch, raw in (("arm64", arm), ("x86_64", intel)):
        try:
            if not raw.endswith(b"\n"):
                raise ValueError("incomplete final line")
            pairs.append(parse_dump(raw.decode("utf-8-sig")))
        except ValueError as error:
            raise ValueError(f"{arch} dump: {error}") from error
    left, right = pairs
    agreements = []
    differences = {kind: [] for kind in DIFFERENCE_LABELS}
    for name in sorted(left):
        arm_latency, intel_latency = left[name]["latency"], right[name]["latency"]
        kind = (left[name]["hash"] != right[name]["hash"], arm_latency != intel_latency)
        if any(kind):
            differences[kind].append((name, arm_latency, intel_latency))
        else:
            agreements.append(name)
    total = len(left)  # parse_dump has verified the complete steady matrix on both sides.
    return total, agreements, differences


def self_test(parse_dump):
    data = (SCRIPTS / "fixtures/dsp-dump/valid.txt").read_bytes()
    rows = data.splitlines(keepends=True)
    header = rows[:4]
    records = rows[4:]
    reordered = b"".join(header + list(reversed(records)))
    changed_hash = data.replace(b"0000000000000001", b"ffffffffffffffff", 1)
    changed_latency = data.replace(records[0], b"haas-os1-lr 0000000000000001 42\n")
    changed_both = changed_latency.replace(b"0000000000000001", b"ffffffffffffffff", 1)
    mixed = changed_hash.replace(records[1], b"haas-os1-ms 0000000000000002 42\n")
    mixed = mixed.replace(records[2], b"haas-os2-lr fffffffffffffffe 0\n")
    mixed_reordered = b"".join(header + list(reversed(mixed.splitlines(keepends=True)[4:])))
    expected_mixed = {
        (True, False): [("haas-os1-lr", 0, 0)],
        (False, True): [("haas-os1-ms", 1, 42)],
        (True, True): [("haas-os2-lr", 2, 0)],
    }
    cases = ((reordered, 32, {}),
             (changed_hash, 31, {(True, False): [("haas-os1-lr", 0, 0)]}),
             (changed_latency, 31, {(False, True): [("haas-os1-lr", 0, 42)]}),
             (changed_both, 31, {(True, True): [("haas-os1-lr", 0, 42)]}),
             (mixed, 29, expected_mixed), (mixed_reordered, 29, expected_mixed))
    for right, expected_agree, expected_differences in cases:
        total, agreements, differences = compare_dumps(data, right, parse_dump)
        actual = {kind: records for kind, records in differences.items() if records}
        if ((total, len(agreements)) != (32, expected_agree) or actual != expected_differences
                or len(agreements) + sum(map(len, differences.values())) != total):
            raise ValueError("A7-5E self-test partitioned a valid comparison incorrectly")
    for invalid in (b"".join(rows[:-1]), b"".join(rows[:-1]) + records[0], data[:-1], b"",
                    data.replace(records[0], b"haas-os1-lr 0000000000000001 NaN\n")):
        try:
            compare_dumps(invalid, invalid, parse_dump)
        except ValueError:
            pass
        else:
            raise ValueError("A7-5E self-test accepted invalid or incomplete records")
    with tempfile.TemporaryDirectory(prefix="anamorph-dump-discovery-") as directory:
        root = Path(directory).resolve(strict=True)
        binary = root / f"{DUMP_NAME}_artefacts/Release/{DUMP_NAME}"
        binary.parent.mkdir(parents=True)
        binary.touch(mode=0o700)  # Inert: the selection check neither inspects nor runs it.
        if select_dump(root, "arm64") != binary:
            raise ValueError("A7-5E self-test chose the wrong unique executable")
        (root / DUMP_NAME).touch(mode=0o700)
        try:
            select_dump(root, "arm64")
        except ValueError as error:
            if "found 2 candidate(s)" not in str(error):
                raise
        else:
            raise ValueError("A7-5E self-test accepted multiple executables")
        check_pair_reporting(root / "summary.md", compare_dumps(data, data, parse_dump),
                             compare_dumps(data, mixed, parse_dump))
    print("A7-5E self-test passed: executable discovery, complete records, partitioned differences, "
          "invalid evidence and immediate pair reports")


def measure(root, tag, flags, dump_tools):
    juce = Path.cwd() / "build-juce/_deps/juce-src"
    arm, arm_digest = run_dump(root / f"arm64-{tag}", "arm64", flags, juce, dump_tools["HEADERS"][0])
    intel, intel_digest = run_dump(root / f"x86_64-{tag}", "x86_64", flags, juce, dump_tools["HEADERS"][0])
    comparison = compare_dumps(arm, intel, dump_tools["parse_dump"])
    for arch, payload, binary in (("arm64", arm, arm_digest), ("x86_64", intel, intel_digest)):
        print(f"A7-5E {tag} {arch} {DUMP_NAME}_artefacts/Release/{DUMP_NAME}: "
              f"binary SHA-256 {binary}, dump SHA-256 {sha256(payload).hexdigest()}")
    return comparison


def report(summary, tag, label, result=None, error=None):
    title = f"### A7-5E {label}"
    details = []
    if error is not None:
        line = f"NO VERDICT - {error}"
        level = "warning"
        lines = [title, f"- **{line}**"]
    else:
        total, agreements, differences = result
        agree = len(agreements)
        differ = total - agree
        line = f"{differ} of {total} scenario(s) differ, {agree} agree"
        level = "notice"
        lines = [title, f"- **{'DIFFERENT' if differ else 'IDENTICAL'}** - {line}"]
        if agreements:
            lines += ["", "Scenarios that agree:", *(f"- {name}" for name in agreements)]
        for kind, description in DIFFERENCE_LABELS.items():
            records = differences[kind]
            details.append(f"- {description} ({len(records)})")
            for name, arm_latency, intel_latency in records:
                latencies = f" (arm64={arm_latency}, x86_64={intel_latency} samples)" if kind[1] else ""
                details.append(f"  - {name}{latencies}")
        lines += ["", *details]
    if summary:
        try:
            with Path(summary).open("a", encoding="utf-8") as output:
                output.write("\n" + "\n".join(lines) + "\n")
        except OSError as exc:
            print(annotation("warning", f"A7-5E {tag}: summary unavailable ({exc})"))
    if details:
        print(f"A7-5E {tag} difference kinds\n" + "\n".join(details))
    print(annotation(level, f"A7-5E {tag}: {line}"), flush=True)


def annotation(level, text):
    escaped = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return f"::{level}::{escaped}"


@contextmanager
def measurement_session(dump_tools):
    with tempfile.TemporaryDirectory(prefix="anamorph-crossslice-", dir=os.environ.get("RUNNER_TEMP")) as tmp:
        root = Path(tmp).resolve(strict=True)
        check_rosetta(root)
        yield lambda tag, flags: measure(root, tag, flags, dump_tools)


def report_pairs(summary, session):
    completed = 0
    try:
        with session as compare:
            for tag, label, flags in PARTS:
                try:
                    result = compare(tag, flags)
                except (OSError, ValueError) as error:
                    report(summary, tag, label, error=error)
                else:
                    report(summary, tag, label, result)
                completed += 1
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        # A later setup or teardown error cannot invalidate a completed comparison.
        if completed == len(PARTS):
            print(annotation("warning", f"A7-5E cleanup failed: {error}"), flush=True)
        for tag, label, _ in PARTS[completed:]:
            report(summary, tag, label, error=error)


def check_pair_reporting(summary, identical, different):
    class Log(StringIO):
        flushed = ""

        def flush(self):
            self.flushed = self.getvalue()

    details = ("- Hash only (1)\n  - haas-os1-lr\n"
               "- Latency only (1)\n  - haas-os1-ms (arm64=1, x86_64=42 samples)\n"
               "- Hash and latency (1)\n  - haas-os2-lr (arm64=2, x86_64=0 samples)")
    cases = (("setup", (0, 0, 2)),
             ("second comparison", (1, 0, 1)),
             ("cleanup", (1, 1, 0)))
    for phase, expected in cases:
        summary.unlink(missing_ok=True)
        log = Log()
        error_text = f"fixture {phase} error"

        def compare(tag, flags):
            if tag == "def":
                return different
            saved = summary.read_text(encoding="utf-8")
            if ("::notice::A7-5E def: 3 of 32 scenario(s) differ, 29 agree" not in log.flushed
                    or "**DIFFERENT**" not in saved or details not in saved or details not in log.flushed):
                raise ValueError("first verdict missing when the second measurement started")
            if phase == "second comparison":
                raise OSError(error_text)
            return identical

        @contextmanager
        def session():
            if phase == "setup":
                raise OSError(error_text)
            yield compare
            if phase == "cleanup":
                raise OSError(error_text)

        with redirect_stdout(log):
            report_pairs(summary, session())
        text = summary.read_text(encoding="utf-8")
        counts = tuple(text.count(status) for status in ("**DIFFERENT**", "**IDENTICAL**", "NO VERDICT"))
        if (counts != expected or error_text not in log.flushed
                or text.count(details) != expected[0]
                or log.flushed.count("::notice::") != expected[0] + expected[1]
                or (phase == "cleanup" and "cleanup failed: fixture cleanup error" not in log.flushed)):
            raise ValueError("A7-5E self-test lost or replaced a completed verdict")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    try:
        dump_tools = runpy.run_path(str(SCRIPTS / "check-dsp-dump.py"))
        self_test(dump_tools["parse_dump"])
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        if args.self_test:
            print(annotation("error", f"A7-5E self-test failed: {error}"))
            return 1
        for tag, label, _ in PARTS:
            report(summary, tag, label, error=error)
    else:
        if not args.self_test:
            report_pairs(summary, measurement_session(dump_tools))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
