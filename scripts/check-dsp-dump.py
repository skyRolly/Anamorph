#!/usr/bin/env python3
"""Validate DSP dump records and compare the explicitly selected suite.

Only text is read. The DSP scenario generator remains tests/dsp_dump.cpp.
Legacy latency is warning-only metadata; NR-011 transition latency is separately
blocking in A/B. C remains informational for both suites.
Run --self-test before use in each job (TESTING_POLICY rule 4).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys


# Explicit current record contract, matching tests/dsp_dump.cpp::scenarios.
# An intentional matrix change must update this contract and its text fixtures.
EXPECTED_SCENARIOS = frozenset(
    f"{algorithm}-{factor}-{mode}"
    for algorithm in ("haas", "velvet", "chorus", "dimensional")
    for factor in ("os1", "os2", "os4", "os8")
    for mode in ("lr", "ms")
)
TRANSITION_SCENARIOS = frozenset((
    "transition-bypass-mix", "transition-algorithm-os", "transition-crossover",
    "transition-solo-bands", "transition-reset-idle",
))
HASH = re.compile(r"[0-9a-fA-F]{16}")
LATENCY = re.compile(r"[0-9]+")
# The harness emits latency with %d from a C++ int on the supported targets.
MAX_LATENCY = 2147483647
HEADERS = (
    re.compile(r"dsp-dump\s+self-check\s+passed:\s+32\s+scenarios,\s+"
               r"all\s+repeatable\s+and\s+all\s+distinct\."),
    re.compile(r"#\s+AnamorphDspDump\s+--\s+[0-9]+\s+Hz,\s+"
               r"[0-9]+-sample\s+blocks,\s+[0-9]+\s+noise\s+\+\s+"
               r"[0-9]+\s+silence\s+blocks"),
    re.compile(r"#\s+scenario\s+fnv1a-64\s+latency"),
)
TRANSITION_HEADERS = (
    re.compile(r"dsp-dump transition self-check passed: 5 scenarios, all repeatable and discriminating\."),
    re.compile(r"# AnamorphDspDump transitions -- 48000 Hz, 128-sample blocks, 256 blocks"),
    re.compile(r"# scenario fnv1a-64 latency latency-trace-fnv1a-64"),
)


class InvalidDump(ValueError):
    """An input cannot support any numerical verdict."""


def parse_dump(text: str, suite: str = "steady") -> dict[str, dict]:
    expected = TRANSITION_SCENARIOS if suite == "transitions" else EXPECTED_SCENARIOS
    headers = TRANSITION_HEADERS if suite == "transitions" else HEADERS
    fields_required = 4 if suite == "transitions" else 3
    records: dict[str, dict] = {}
    for number, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        line = raw.strip()
        if not line or any(header.fullmatch(line) for header in headers):
            continue
        fields = line.split()
        scenario = fields[0]
        location = f"line {number}, scenario {scenario!r}"
        if scenario not in expected:
            raise InvalidDump(f"{location}: unknown scenario or unsupported output: {raw!r}")
        if scenario in records:
            raise InvalidDump(f"{location}: duplicate identity (first at line "
                              f"{records[scenario]['line']}); duplicates are ambiguous")
        if len(fields) != fields_required:
            description = "scenario, 16-hex hash and latency" + (", plus 16-hex latency trace" if suite == "transitions" else "")
            raise InvalidDump(f"{location}: expected exactly {description}; "
                              f"got {len(fields)} fields (required {fields_required} for {suite}): {raw!r}")
        if not HASH.fullmatch(fields[1]):
            raise InvalidDump(f"{location}: invalid 16-hex hash {fields[1]!r}")
        token = fields[2]
        if not LATENCY.fullmatch(token):
            raise InvalidDump(f"{location}: latency must be a nonnegative decimal integer, "
                              f"got {token!r}")
        digits = token.lstrip("0") or "0"
        # Bound before int(): very long invalid integers must also fail as input,
        # including on Python versions with a decimal conversion length limit.
        if len(digits) > 10 or (len(digits) == 10 and digits > str(MAX_LATENCY)):
            raise InvalidDump(f"{location}: latency overflows the harness int (max {MAX_LATENCY})")
        records[scenario] = {"hash": fields[1].lower(), "latency": int(digits), "line": number}
        if suite == "transitions":
            if not HASH.fullmatch(fields[3]):
                raise InvalidDump(f"{location}: invalid 16-hex latency trace {fields[3]!r}")
            records[scenario]["latency_trace"] = fields[3].lower()
    missing = sorted(expected - records.keys())
    if missing:
        raise InvalidDump("missing scenarios: " + ", ".join(missing))
    return records


def read_dump(path: Path, label: str, suite: str = "steady") -> tuple[dict, str | None]:
    evidence = {"path": str(path), "sha256": None, "valid": False,
                "record_count": None, "records": None}
    try:
        raw = path.read_bytes()
        evidence["sha256"] = hashlib.sha256(raw).hexdigest()
        records = parse_dump(raw.decode("utf-8-sig"), suite)
    except (OSError, UnicodeError, InvalidDump) as error:
        return evidence, f"{label} ({path}): {error}"
    evidence.update(valid=True, record_count=len(records), records=records)
    return evidence, None


def assess(mode: str, left: Path, right: Path, suite: str = "steady") -> dict:
    expected = TRANSITION_SCENARIOS if suite == "transitions" else EXPECTED_SCENARIOS
    labels = ("A", "B") if mode == "ab" else ("B", "C")
    inputs, errors = {}, []
    for label, path in zip(labels, (left, right)):
        inputs[label], error = read_dump(path, label, suite)
        if error:
            errors.append(error)
    result = {"schema_version": 1, "mode": mode, "inputs": inputs,
              "classification": "INFRASTRUCTURE" if mode == "ab" else "INFORMATIONAL_UNAVAILABLE",
              "exit_code": 2 if mode == "ab" else 0,
              "hashes": {"status": "NOT_COMPARED", "compared_scenarios": None, "differences": []},
              "latency": {"status": "NOT_COMPARED", "compared_scenarios": None, "differences": []},
              "errors": errors if mode == "ab" else [],
              "warnings": errors if mode == "c" else []}
    fields = [("hash", "hashes"), ("latency", "latency")]
    if suite == "transitions":
        result.update(schema_version=2, suite=suite,
                      latency_trace={"status": "NOT_COMPARED", "compared_scenarios": None, "differences": []})
        fields.append(("latency_trace", "latency_trace"))
    if errors:
        return result
    for field, output in fields:
        differences = [
            {"scenario": name, labels[0]: inputs[labels[0]]["records"][name][field],
             labels[1]: inputs[labels[1]]["records"][name][field]}
            for name in sorted(expected)
            if inputs[labels[0]]["records"][name][field] != inputs[labels[1]]["records"][name][field]
        ]
        result[output] = {"status": ("DIFFERENT" if differences else
                                     "IDENTICAL" if field == "hash" else "EQUAL"),
                          "compared_scenarios": len(expected), "differences": differences}
    mismatch = bool(result["hashes"]["differences"])
    metadata_mismatch = suite == "transitions" and bool(
        result["latency"]["differences"] or result["latency_trace"]["differences"])
    result.update(classification=("NUMERICAL" if mismatch else "TRANSITION_LATENCY" if metadata_mismatch
                                  else "IDENTICAL") if mode == "ab" else "INFORMATIONAL",
                  exit_code=1 if mode == "ab" and (mismatch or metadata_mismatch) else 0)
    for row in result["latency"]["differences"]:
        if not (suite == "transitions" and mode == "ab"):
            result["warnings"].append(
                f"METADATA: {row['scenario']} reported latency {labels[0]}={row[labels[0]]}, "
                f"{labels[1]}={row[labels[1]]}; separate from ADR-0032 hash equality")
    return result


def annotation(level: str, message: str) -> str:
    # Preserve diagnostics without letting raw malformed text inject annotations.
    return f"::{level}::" + message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def messages(result: dict) -> list[str]:
    lines = [annotation("error", "INFRASTRUCTURE: " + error) for error in result["errors"]]
    prefix = "informational C: " if result["mode"] == "c" else ""
    lines += [annotation("warning", prefix + warning) for warning in result["warnings"]]
    if result["hashes"]["status"] == "NOT_COMPARED":
        return lines
    labels = ("A", "B") if result["mode"] == "ab" else ("B", "C")
    for row in result["hashes"]["differences"]:
        message = (f"{row['scenario']}: hash {labels[0]}={row[labels[0]]}, "
                   f"{labels[1]}={row[labels[1]]}")
        lines.append(annotation("error", "NUMERICAL: " + message) if result["mode"] == "ab"
                     else "informational C: " + message)
    if result.get("suite") == "transitions":
        for field in ("latency", "latency_trace"):
            if field == "latency" and result["mode"] == "c":
                continue  # Already retained/emitted as the metadata warning above.
            for row in result[field]["differences"]:
                message = (f"{row['scenario']}: {field} {labels[0]}={row[labels[0]]}, "
                           f"{labels[1]}={row[labels[1]]}")
                lines.append(annotation("error", "TRANSITION_LATENCY: " + message) if result["mode"] == "ab"
                             else annotation("warning", "informational C: " + message))
    count = result["hashes"]["compared_scenarios"]
    lines.append(f"{prefix}{'/'.join(labels)} hashes {result['hashes']['status']}: "
                 f"{len(result['hashes']['differences'])}/{count} scenario hashes differ; "
                 f"latency metadata {result['latency']['status']}: "
                 f"{len(result['latency']['differences'])}/{count} scenarios differ.")
    if result.get("suite") == "transitions":
        lines.append(f"{prefix}transition latency trace {result['latency_trace']['status']}: "
                     f"{len(result['latency_trace']['differences'])}/{count} scenarios differ.")
    return lines


def stat_if_present(path: Path) -> os.stat_result | None:
    # Path.exists() can hide permission errors as absence.
    try:
        return path.stat()
    except FileNotFoundError:
        return None


def missing_leaf_alias(output: Path, other: Path, *, other_is_input: bool = False) -> bool:
    def other_visible() -> bool:
        try:
            return stat_if_present(other) is not None
        except NotADirectoryError:
            # The reservation itself can be an ancestor of a missing dump.
            # A child of that regular file cannot name the file itself.
            if other_is_input:
                return False
            raise

    # Non-strict resolution can collapse a missing directory followed by
    # "..". Only a name that was absent before reservation can appear via it.
    if stat_if_present(output) is not None or other_visible() or not output.parent.is_dir():
        return False

    # Different parent spellings can reach the same directory. Reserve the
    # resolved output exclusively, then see whether the other name appears.
    with output.open("xb") as probe:
        try:
            return other_visible()
        finally:
            current = output.lstat()
            if not os.path.samestat(os.fstat(probe.fileno()), current) or current.st_size:
                raise ValueError(f"evidence reservation changed at {output!s}")
            probe.close()  # Windows requires a closed handle before unlink.
            output.unlink()


def case_alias(resolved_first: Path, resolved_second: Path) -> bool:
    # Some FUSE filesystems assign a different ID to each spelling. For
    # case variants, look for two actual entries at a differing component.
    if str(resolved_first).casefold() != str(resolved_second).casefold():
        return False
    parent = Path(resolved_first.anchor)
    for a, b in zip(resolved_first.parts[1:], resolved_second.parts[1:]):
        if a != b and {a, b}.issubset(os.listdir(parent)):
            return False
        parent /= a
    return True


def paths_alias(first: Path, second: Path, *, second_is_input: bool = False) -> bool:
    resolved_first, resolved_second = first.resolve(), second.resolve()
    # WindowsPath equality folds case even in a case-sensitive directory.
    if str(resolved_first) == str(resolved_second):
        return True
    output = stat_if_present(first)
    try:
        other = stat_if_present(second)
    except NotADirectoryError:
        # An invalid dump traversal cannot name an output. Let read_dump
        # record the original lookup failure. Invalid outputs still refuse.
        if second_is_input:
            return False
        raise
    except PermissionError:
        # Only a fresh output in a provably distinct directory can defer
        # this input error to read_dump. An existing file could be a hard link.
        if (second_is_input and output is None
                and not resolved_first.parent.samefile(resolved_second.parent)
                and not case_alias(resolved_first.parent, resolved_second.parent)):
            return False
        raise
    if output is None and other is None:
        return missing_leaf_alias(resolved_first, resolved_second, other_is_input=second_is_input)
    if output is None or other is None:
        return False
    return os.path.samestat(output, other) or case_alias(resolved_first, resolved_second)


def check_evidence_paths(left: Path, right: Path, report: Path, summary: Path | None) -> None:
    """Refuse output aliases to inputs or each other before writing evidence."""
    for option, output in (("--report", report), ("--summary", summary)):
        if output is None:
            continue
        for source_option, source in (("--left", left), ("--right", right)):
            if paths_alias(output, source, second_is_input=True):
                raise ValueError(f"{option} {str(output)!r} refers to {source_option} raw dump "
                                 f"{str(source)!r}; refusing all evidence writes")
    if summary is not None and paths_alias(report, summary):
        raise ValueError(f"--report {str(report)!r} refers to --summary {str(summary)!r}; "
                         "refusing all evidence writes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    commands = parser.add_subparsers(dest="mode")
    for mode in ("ab", "c"):
        command = commands.add_parser(mode)
        command.add_argument("--left", type=Path, required=True)
        command.add_argument("--right", type=Path, required=True)
        command.add_argument("--report", type=Path, required=True)
        command.add_argument("--summary", type=Path)
        command.add_argument("--suite", choices=("steady", "transitions"), default="steady")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.mode is None:
        parser.error("choose ab or c, or --self-test")
    try:
        check_evidence_paths(args.left, args.right, args.report, args.summary)
    except (OSError, RuntimeError, ValueError) as error:
        # Neither output is safe to write until BOTH have been checked. In
        # particular, do not enter the evidence writer's report-retry path.
        level = "error" if args.mode == "ab" else "warning"
        prefix = "INFRASTRUCTURE" if args.mode == "ab" else "informational C"
        print(annotation(level, f"{prefix}: unsafe evidence paths: {error}"))
        return 2 if args.mode == "ab" else 0
    result = assess(args.mode, args.left, args.right, args.suite)
    lines = messages(result)
    try:
        args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        if args.summary:
            with args.summary.open("a", encoding="utf-8") as summary:
                summary.write("\n" + "\n".join(lines) + "\n")
    except OSError as error:
        # C's evidence writer is optional too; never undo the completed A/B gate.
        level = "error" if args.mode == "ab" else "warning"
        prefix = "INFRASTRUCTURE" if args.mode == "ab" else "informational C"
        message = f"cannot retain comparison evidence: {error}"
        result.update(classification="INFRASTRUCTURE" if args.mode == "ab" else "INFORMATIONAL_UNAVAILABLE",
                      exit_code=2 if args.mode == "ab" else 0)
        result["errors" if args.mode == "ab" else "warnings"].append(message)
        # A summary write may fail after the JSON write. Keep any writable JSON
        # consistent with the returned disposition; an unwritable report is
        # diagnosed on stdout without claiming a completed comparison.
        try:
            args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        except OSError:
            pass
        print(annotation(level, f"{prefix}: {message}"))
        return result["exit_code"]
    print("\n".join(lines))
    return result["exit_code"]


def self_test() -> int:
    """Inert fixtures through the same CLI Windows calls; no binaries/builds/network."""
    if not __debug__:
        print("DSP dump parser self-test requires Python assertions. "
              "Run without -O and unset PYTHONOPTIMIZE.", file=sys.stderr)
        return 2

    from contextlib import redirect_stdout
    from io import StringIO
    import subprocess
    import tempfile
    from unittest.mock import patch

    helper = Path(__file__).resolve()
    # A seeded omission of the entry guard must never recurse into this probe.
    if __debug__:
        optimized = subprocess.run([sys.executable, "-O", str(helper), "--self-test"],
                                   capture_output=True, text=True, timeout=15)
        assert (optimized.returncode == 2 and not optimized.stdout
                and "requires Python assertions" in optimized.stderr), optimized

    fixture = helper.parent / "fixtures" / "dsp-dump" / "valid.txt"
    valid = fixture.read_text(encoding="utf-8")
    transient = fixture.with_name("transitions.txt").read_text(encoding="utf-8")
    rows = [line for line in valid.splitlines() if line.startswith(
        ("haas-", "velvet-", "chorus-", "dimensional-"))]
    first = rows[0]
    changed = valid.replace("0000000000000001", "ffffffffffffffff", 1)
    overwrite = changed + first + "\n"
    cases = 0
    with tempfile.TemporaryDirectory(prefix="anamorph-dump-fixtures-") as directory:
        root = Path(directory)

        def run(left: str | bytes, right: str | bytes | None, mode: str = "ab",
                script: Path = helper, suite: str = "steady") -> tuple[subprocess.CompletedProcess, dict]:
            nonlocal cases
            cases += 1
            a, b, report = root / "left.txt", root / "right.txt", root / "result.json"
            a.write_bytes(left.encode("utf-8") if isinstance(left, str) else left)
            if right is None:
                b.unlink(missing_ok=True)
            else:
                b.write_bytes(right.encode("utf-8") if isinstance(right, str) else right)
            process = subprocess.run([sys.executable, str(script), mode, "--left", str(a),
                                      "--right", str(b), "--report", str(report), "--suite", suite],
                                     capture_output=True, text=True, timeout=15)
            result = json.loads(report.read_text(encoding="utf-8"))
            assert process.returncode == result["exit_code"], (process, result)
            # The production reader must leave every raw byte intact, even on refusal.
            assert a.read_bytes() == (left.encode("utf-8") if isinstance(left, str) else left)
            if right is not None:
                assert b.read_bytes() == (right.encode("utf-8") if isinstance(right, str) else right)
                assert result["inputs"]["B" if mode == "ab" else "C"]["sha256"] == hashlib.sha256(b.read_bytes()).hexdigest()
            return process, result

        def refuses(left: str | bytes, right: str | bytes | None, reason: str,
                    mode: str = "ab", script: Path = helper) -> dict:
            process, result = run(left, right, mode, script)
            assert result["classification"] == ("INFRASTRUCTURE" if mode == "ab" else "INFORMATIONAL_UNAVAILABLE"), result
            assert result["hashes"]["status"] == result["latency"]["status"] == "NOT_COMPARED", result
            assert result["hashes"]["compared_scenarios"] is None, result
            assert result["latency"]["compared_scenarios"] is None, result
            assert "IDENTICAL" not in process.stdout, process.stdout
            assert reason in "\n".join(result["errors"] + result["warnings"]), result
            if mode == "c":
                assert process.returncode == 0 and "::warning::" in process.stdout, process
                assert "::error::" not in process.stdout and not result["errors"], result
                assert "scenario hashes differ" not in process.stdout, process.stdout
                assert result["inputs"]["C"]["record_count"] is None, result
            else:
                assert process.returncode == 2 and "::error::INFRASTRUCTURE:" in process.stdout, process
            return result

        # Independent committed text matrix: no audio or golden DSP hashes.
        assert len(rows) == 32
        valid_forms = [valid, "\n".join(rows) + "\n", "\n".join(reversed(rows)),
                       "\ufeff\r\n" + "\r\n".join("\t " + "\t".join(line.split()) + "  "
                                                      for line in valid.splitlines()) + "\r\n",
                       valid.replace("\n", "\r"),
                       valid.replace("0000000000000001", "ABCDEF0123456789"),
                       valid.replace(first, first.rsplit(maxsplit=1)[0] + " 0000"),
                       valid.replace(first, first.rsplit(maxsplit=1)[0] + " 2147483647")]
        for text in valid_forms:
            process, result = run(text, text)
            assert process.returncode == 0 and result["classification"] == "IDENTICAL", result
            assert result["hashes"]["compared_scenarios"] == 32, result
            assert result["latency"]["status"] == "EQUAL", result
        _, reordered = run(valid, "\n".join(reversed(rows)))
        assert reordered["classification"] == "IDENTICAL", reordered
        _, normalized = run(valid, valid.replace("000000000000000a", "000000000000000A")
                             .replace(first, first.rsplit(maxsplit=1)[0] + " 0000"))
        assert normalized["classification"] == "IDENTICAL" and normalized["latency"]["status"] == "EQUAL", normalized

        process, numerical = run(valid, changed)
        assert process.returncode == 1 and numerical["classification"] == "NUMERICAL", numerical
        assert numerical["hashes"]["differences"] == [
            {"scenario": "haas-os1-lr", "A": "0000000000000001", "B": "ffffffffffffffff"}], numerical
        assert numerical["latency"]["status"] == "EQUAL" and "::error::NUMERICAL:" in process.stdout, numerical

        latency_only = valid.replace(first, first.rsplit(maxsplit=1)[0] + " 123")
        process, metadata = run(valid, latency_only)
        assert process.returncode == 0 and metadata["classification"] == "IDENTICAL", metadata
        assert metadata["hashes"]["differences"] == [], metadata
        assert metadata["latency"]["differences"] == [{"scenario": "haas-os1-lr", "A": 0, "B": 123}], metadata
        assert "::warning::METADATA:" in process.stdout, process.stdout

        invalid = [
            (valid.replace(rows[-1] + "\n", ""), "missing scenarios: dimensional-os8-ms"),
            (valid + "unknown-os1-lr 0000000000000021 0\n", "unknown scenario"),
            (valid.replace("haas-os1-lr", "unknown-os1-lr"), "unknown scenario"),
            (valid.replace("haas-os1-lr", "Haas-os1-lr"), "unknown scenario"),
            (valid + first + "\n", "duplicate identity"),
            (valid + first.replace("0000000000000001", "ffffffffffffffff") + "\n", "duplicate identity"),
            (overwrite, "duplicate identity"),
            (valid.replace(first, "haas-os1-lr 0000000000000001"), "exactly"),
            (valid.replace(first, first + " extra"), "exactly"),
            (valid.replace(first, "haas-os1-lr"), "exactly"),
            (valid.replace("0000000000000001", "000000000000001"), "16-hex"),
            (valid.replace("0000000000000001", "g000000000000001"), "16-hex"),
            ("", "missing scenarios"), ("\n\t\n", "missing scenarios"),
            (valid[:valid.index(rows[20])], "missing scenarios"),
            (valid + "record-like malformed input\n", "unsupported output"),
            (valid.replace("self-check passed:", "self-check FAILED:"), "unsupported output"),
            (valid + "# haas-os1-lr ffffffffffffffff 0\n", "unsupported output"),
            (valid + "# arbitrary header\n", "unsupported output"),
            (valid.replace(rows[0] + "\n" + rows[1], rows[0] + "\v" + rows[1]), "exactly"),
            (b"\xff\xfe", "codec"), (None, "right.txt"),
        ]
        for token in ("bad", "-1", "+1", "1.0", "1e2", "0x10", "2147483648", "9" * 5000):
            invalid.append((valid.replace(first, first.rsplit(maxsplit=1)[0] + " " + token), "latency"))
        for text, reason in invalid:
            refuses(valid, text, reason)
            refuses(valid, text, reason, "c")
        refuses(overwrite, valid, "duplicate identity")
        refuses(overwrite, changed, "duplicate identity")  # invalid A precedes any hash verdict
        both = refuses("", "", "missing scenarios")
        assert len(both["errors"]) == 2, both

        # A missing component before ".." fails lookup on POSIX even when
        # the resolved file exists. Windows can normalize it before lookup.
        existing = root / "B.txt"
        existing.write_bytes(valid.encode("utf-8"))
        indirect = root / "staging" / ".." / existing.name
        assert not (root / "staging").exists() and indirect.resolve().samefile(existing)
        for mode, label in (("ab", "B"), ("c", "C")):
            cases += 1
            report = root / f"staging-{mode}.json"
            process = subprocess.run([sys.executable, str(helper), mode, "--left", str(fixture),
                                      "--right", str(indirect), "--report", str(report)],
                                     capture_output=True, text=True, timeout=15)
            assert report.is_file() and "unsafe evidence paths" not in process.stdout, process
            result = json.loads(report.read_bytes())
            assert process.returncode == result["exit_code"] and not process.stderr, process
            if indirect.exists():
                assert result["classification"] == ("IDENTICAL" if mode == "ab" else "INFORMATIONAL"), result
            else:
                assert process.returncode == (2 if mode == "ab" else 0), process
                assert result["inputs"][label]["sha256"] is None and result["hashes"]["status"] == "NOT_COMPARED"
                assert result["errors" if mode == "ab" else "warnings"][0].startswith(f"{label} ({indirect}): ")
        assert existing.read_bytes() == valid.encode("utf-8") and not (root / "staging").exists()

        # A regular file can block traversal from the start or only while
        # the report or summary is reserved. Preserve the pre-probe error.
        for mode, label in (("ab", "B"), ("c", "C")):
            for kind in ("file", "report", "summary"):
                cases += 1
                report = root / f"child-{mode}-{kind}.json"
                summary = root / f"child-{mode}-{kind}.txt"
                parent = {"file": existing, "report": report, "summary": summary}[kind]
                child = parent / "dump.txt"
                try:
                    child.read_bytes()
                except OSError as error:
                    reason = f"{label} ({child}): {error}"
                else:
                    raise AssertionError(f"unexpected readable child: {child}")
                process = subprocess.run([sys.executable, str(helper), mode, "--left", str(fixture),
                                          "--right", str(child), "--report", str(report),
                                          "--summary", str(summary)], capture_output=True, text=True, timeout=15)
                assert report.is_file() and summary.is_file() and not process.stderr, process
                result = json.loads(report.read_bytes())
                assert process.returncode == result["exit_code"] == (2 if mode == "ab" else 0), process
                assert result["errors" if mode == "ab" else "warnings"] == [reason], result
                assert result["inputs"][label]["sha256"] is None and result["hashes"]["status"] == "NOT_COMPARED"
                assert summary.read_text(encoding="utf-8") == "\n" + process.stdout
                assert existing.read_bytes() == valid.encode("utf-8")

        # Model a non-searchable input directory even on privileged runners.
        # Distinct messages prove that the reason came from read_dump.
        private = root / "private"
        private.mkdir()
        denied = private / "dump.txt"
        denied.write_bytes(valid.encode("utf-8"))

        def deny_input(operation):
            def checked(path, *args, **kwargs):
                if path == denied:
                    raise PermissionError(f"denied {operation.__name__}")
                return operation(path, *args, **kwargs)
            return checked

        for mode, label, code in (("ab", "B", 2), ("c", "C", 0)):
            for kind in ("fresh", "existing", "same-parent"):
                cases += 1
                report = (private if kind == "same-parent" else root) / f"{mode}-{kind}.json"
                summary = root / f"{mode}-{kind}.txt"
                if kind == "existing":
                    report.write_bytes(b"prior report")
                stdout = StringIO()
                with patch.object(Path, "stat", deny_input(Path.stat)), \
                        patch.object(Path, "read_bytes", deny_input(Path.read_bytes)), redirect_stdout(stdout):
                    status = main([mode, "--left", str(fixture), "--right", str(denied),
                                   "--report", str(report), "--summary", str(summary)])
                assert status == code and "scenario hashes differ" not in stdout.getvalue()
                assert denied.read_bytes() == valid.encode("utf-8")
                if kind != "fresh":
                    assert "unsafe evidence paths" in stdout.getvalue() and not summary.exists()
                    assert report.read_bytes() == b"prior report" if kind == "existing" else not report.exists()
                    continue
                assert report.is_file(), stdout.getvalue()
                result = json.loads(report.read_bytes())
                assert result["exit_code"] == code and result["inputs"][label]["sha256"] is None
                assert result["inputs"]["A" if mode == "ab" else "B"]["valid"]
                assert result["hashes"]["status"] == result["latency"]["status"] == "NOT_COMPARED"
                assert result["classification"] == ("INFRASTRUCTURE" if mode == "ab" else "INFORMATIONAL_UNAVAILABLE")
                assert result["errors" if mode == "ab" else "warnings"] == [f"{label} ({denied}): denied read_bytes"]
                assert summary.read_text(encoding="utf-8") == "\n" + stdout.getvalue()

        for text in (valid, changed, latency_only):
            process, result = run(valid, text, "c")
            assert process.returncode == 0 and result["classification"] == "INFORMATIONAL", result
            assert "::error::" not in process.stdout, process.stdout

        # C never changes the already recorded A/B disposition, including when
        # C is absent, ambiguous or a valid numerical/metadata difference.
        _, ab = run(valid, valid)
        ab_report = root / "completed-ab.json"
        ab_report.write_text(json.dumps(ab), encoding="utf-8")
        before = ab_report.read_bytes()
        for text in (None, overwrite, changed, latency_only):
            process, _ = run(valid, text, "c")
            assert process.returncode == 0 and ab_report.read_bytes() == before

        # The exact regression assertion is reused against a seeded production
        # mutant. Disabling only duplicate refusal recreates last-write-wins:
        # changed hash then baseline duplicate -> 32 keys, falsely IDENTICAL.
        mutant = root / "overwrite-mutant.py"
        source = helper.read_text(encoding="utf-8")
        mutant.write_text(source.replace("if scenario in records:", "if False and scenario in records:", 1), encoding="utf-8")
        try:
            refuses(valid, overwrite, "duplicate identity", script=mutant)
        except AssertionError:
            mutant_result = json.loads((root / "result.json").read_text(encoding="utf-8"))
            assert mutant_result["classification"] == "IDENTICAL", mutant_result
            assert mutant_result["inputs"]["B"]["record_count"] == 32, mutant_result
        else:
            raise AssertionError("duplicate-overwrite mutant survived the production-entry regression")

        def alias_path(directory: Path, target: Path, kind: str) -> Path:
            if kind == "same":
                return target
            if kind == "relative":
                return Path(target.name)  # Caller uses directory as the subprocess cwd.
            if kind == "dotdot":
                nested = directory / "alias-directory"
                nested.mkdir(exist_ok=True)
                return nested / ".." / target.name
            if kind == "extended":
                return Path("\\\\?\\" + str(target))
            alias = directory / "evidence-alias"
            if kind == "symlink":
                alias.symlink_to(target)
            elif kind == "hardlink":
                alias.hardlink_to(target)
            else:
                raise AssertionError(kind)
            return alias

        def output_collision(option: str, input_option: str, alias_kind: str, mode: str = "ab",
                             script: Path = helper, collides: bool = True) -> None:
            nonlocal cases
            cases += 1
            a, b = root / "protected-left.txt", root / "protected-right.txt"
            report, summary = root / "separate-report.json", root / "separate-summary.txt"
            alias, unrelated = root / "evidence-alias", root / "unrelated-output.txt"
            alias.unlink(missing_ok=True)
            before = valid.encode("utf-8")
            a.write_bytes(before)
            b.write_bytes(before)
            report.write_bytes(b"report untouched\n")
            summary.write_bytes(b"summary untouched\n")
            unrelated.write_bytes(b"unrelated output\n")
            target = a if input_option == "--left" else b
            if not collides:
                target = unrelated
            destination = alias_path(root, target, alias_kind)
            command = [sys.executable, str(script), mode, "--left", str(a), "--right", str(b),
                       "--report", str(destination if option == "--report" else report),
                       "--summary", str(destination if option == "--summary" else summary)]
            process = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=15)
            # Check bytes first: the bypass mutant must fail for this exact defect.
            assert a.read_bytes() == b.read_bytes() == before, "raw dump bytes changed"
            if collides:
                assert report.read_bytes() == b"report untouched\n", "report was written before summary refusal"
                assert summary.read_bytes() == b"summary untouched\n", "summary was written before report refusal"
                assert process.returncode == (2 if mode == "ab" else 0), process
                assert ("::error::INFRASTRUCTURE:" if mode == "ab" else "::warning::informational C:") in process.stdout, process
                assert option in process.stdout and input_option in process.stdout, process.stdout
                assert "refusing all evidence writes" in process.stdout, process.stdout
                assert "IDENTICAL" not in process.stdout and "scenario hashes differ" not in process.stdout, process.stdout
                if mode == "c":
                    assert "::error::" not in process.stdout, process.stdout
            else:
                assert process.returncode == 0, process
                data = json.loads((destination if option == "--report" else report).read_text(encoding="utf-8"))
                assert data["classification"] == ("IDENTICAL" if mode == "ab" else "INFORMATIONAL"), data

        # Symlink creation can require a privilege absent on Windows. Report
        # that limitation explicitly; canonical-path and hard-link cases remain
        # mandatory everywhere, without changing host privileges or settings.
        link_kinds = ["hardlink"]
        probe = root / "symlink-probe"
        try:
            probe.symlink_to(root / "left.txt")
        except (OSError, NotImplementedError) as error:
            print(annotation("warning", f"DSP dump symlink fixtures unavailable: {error}"))
        else:
            probe.unlink()
            link_kinds.append("symlink")
        # Determine the expected behavior independently on this volume.
        case_probe = root / "CaseProbe"
        case_probe.touch(exist_ok=False)
        case_insensitive = (root / "caseprobe").exists()
        case_probe.unlink()
        extended_paths = False
        extended_fallback_witness = False
        if os.name == "nt" and re.fullmatch(r"[A-Za-z]:", root.drive):
            try:
                extended_paths = root.samefile(alias_path(root, root, "extended"))
                missing = root / "absent-extended-leaf.json"
                ordinary = missing.resolve()
                extended = alias_path(root, missing, "extended").resolve()
                extended_fallback_witness = extended_paths and ordinary != extended
            except OSError as error:
                print(annotation("warning", f"DSP dump extended-path fixtures unavailable: {error}"))
            else:
                if extended_paths and not extended_fallback_witness:
                    print(annotation("warning", "DSP dump extended paths resolve identically on this runner. "
                                                "The fallback omission needs different resolved spellings."))
        for mode in ("ab", "c"):
            for option in ("--report", "--summary"):
                for source_option in ("--left", "--right"):
                    for alias_kind in ("same", "relative", "dotdot", *link_kinds):
                        output_collision(option, source_option, alias_kind, mode)
                for alias_kind in link_kinds:
                    output_collision(option, "--left", alias_kind, mode, collides=False)

        guard_call = "        check_evidence_paths(args.left, args.right, args.report, args.summary)"
        guard_mutant = root / "evidence-guard-bypass.py"
        seeded = source.replace(guard_call, "        pass  # seeded evidence guard bypass", 1)
        assert seeded != source, "evidence guard mutant was not seeded"
        guard_mutant.write_text(seeded, encoding="utf-8")
        for option in ("--report", "--summary"):
            try:
                output_collision(option, "--left", "same", script=guard_mutant)
            except AssertionError as error:
                assert str(error) == "raw dump bytes changed", str(error)
            else:
                raise AssertionError(f"evidence guard bypass survived the {option} raw-byte assertion")

        def observe_absent_windows_symlink(report: Path, summary: Path) -> None:
            def probe(operation):
                try:
                    return repr(operation())
                except (OSError, RuntimeError) as error:
                    return (f"{type(error).__name__} winerror={getattr(error, 'winerror', None)} "
                            f"errno={getattr(error, 'errno', None)}")

            print(f"DSP dump Windows absent symlink ab/steady, Python {sys.version.split()[0]}",
                  flush=True)
            native_resolve = getattr(os.path, "_getfinalpathname", None)
            for option, path in (("--report", report), ("--summary", summary)):
                native = probe(lambda: native_resolve(os.fspath(path))) if native_resolve is not None else "unavailable"
                print(f"  {option} resolved={probe(path.resolve)} stat={probe(path.stat)} "
                      f"GetFinalPathName={native}", flush=True)
            print("  existing parent identity "
                  + probe(lambda: report.resolve().parent.samefile(summary.resolve().parent)), flush=True)

        def output_pair(mode: str, suite: str, raw_dump: bytes, original_report: bytes,
                        alias_kind: str | None, populated: bool,
                        script: Path = helper, *, separate_parent: bool = False) -> None:
            nonlocal cases
            cases += 1
            with tempfile.TemporaryDirectory(dir=root, prefix="evidence-pair-") as case:
                directory = Path(case)
                left, right = directory / "left.txt", directory / "right.txt"
                report = directory / "report.json"
                left.write_bytes(raw_dump)
                right.write_bytes(raw_dump)
                case_variant = alias_kind in ("case", "case-parent", "parent-only", "extended-case")
                if case_variant:
                    summary = directory / "Report.json"
                    if alias_kind == "extended-case":
                        summary = alias_path(directory, summary, "extended")
                    elif alias_kind in ("case-parent", "parent-only"):
                        report = directory / "results" / report.name
                        name = report.name if alias_kind == "parent-only" else summary.name
                        summary = directory / "Results" / name
                        report.parent.mkdir()
                        summary.parent.mkdir(exist_ok=True)
                    assert not report.exists() and not summary.exists()
                    if populated and not case_insensitive:
                        summary.write_bytes(b"prior summary\n")
                if populated:
                    report.write_bytes(original_report)
                if not case_variant:
                    summary = (directory / "summary.txt" if alias_kind is None else
                               alias_path(directory, report, alias_kind))
                if separate_parent:
                    summary = directory / "other" / report.name
                    summary.parent.mkdir()
                    if extended_paths:
                        summary = alias_path(directory, summary, "extended")
                link_target = summary.readlink() if alias_kind == "symlink" else None
                if (os.name == "nt" and alias_kind == "symlink" and not populated
                        and mode == "ab" and suite == "steady"):
                    observe_absent_windows_symlink(report, summary)
                process = subprocess.run([sys.executable, str(script), mode, "--suite", suite,
                                          "--left", str(left), "--right", str(right),
                                          "--report", str(report), "--summary", str(summary)],
                                         cwd=directory, capture_output=True, text=True, timeout=15)
                assert left.read_bytes() == right.read_bytes() == raw_dump, "raw dump bytes changed"
                if alias_kind is None or (case_variant and not case_insensitive):
                    assert process.returncode == 0, process
                    data = json.loads(report.read_bytes())
                    assert data["classification"] == ("IDENTICAL" if mode == "ab" else "INFORMATIONAL"), data
                    count = 5 if suite == "transitions" else 32
                    summary_text = summary.read_text(encoding="utf-8")
                    assert f"0/{count} scenario hashes differ" in summary_text, process
                    if populated:
                        assert summary_text.startswith("prior summary\n"), process
                    return

                # Check the evidence first so the seeded omission fails at the clobber.
                wanted = original_report if populated else None
                case = f"{mode}/{suite}/{alias_kind}, populated={populated}, exit={process.returncode}"
                for path in (report, directory / summary):
                    assert (path.read_bytes() if path.exists() else None) == wanted, \
                        f"colliding evidence output was written ({case})"
                if link_target is not None:
                    assert summary.is_symlink() and summary.readlink() == link_target
                if alias_kind == "hardlink":
                    assert summary.samefile(report)
                level = "::error::INFRASTRUCTURE:" if mode == "ab" else "::warning::informational C:"
                assert process.returncode == (2 if mode == "ab" else 0) and level in process.stdout, process
                assert "--report" in process.stdout and "--summary" in process.stdout, process
                assert "refusing all evidence writes" in process.stdout, process
                assert "scenario hashes differ" not in process.stdout and not process.stderr, process

        def check_output_pair_mutant(mode, suite, raw_dump, original_report, kind, populated, script):
            try:
                output_pair(mode, suite, raw_dump, original_report, kind, populated, script)
            except AssertionError as error:
                case = f"{mode}/{suite}/{kind}, populated={populated}, exit=0"
                assert str(error) == f"colliding evidence output was written ({case})", str(error)
            else:
                raise AssertionError("evidence pair bypass survived the evidence-byte assertion")

        pair_guard = "    if summary is not None and paths_alias(report, summary):"
        pair_mutant = root / "evidence-pair-bypass.py"
        seeded = source.replace(pair_guard, pair_guard.replace("if ", "if False and ", 1), 1)
        assert seeded != source, "evidence pair mutant was not seeded"
        pair_mutant.write_text(seeded, encoding="utf-8")
        for suite, text in (("steady", valid), ("transitions", transient)):
            _, accepted = run(text, text, suite=suite)
            original_report = json.dumps(accepted).encode("utf-8")
            for mode in ("ab", "c"):
                raw_dump = text.encode("utf-8")
                output_pair(mode, suite, raw_dump, original_report, None, populated=False)
                output_pair(mode, suite, raw_dump, original_report, None, populated=False,
                            separate_parent=True)
                for kind in ("same", "relative", "dotdot", *link_kinds):
                    for populated in ((True,) if kind == "hardlink" else (False, True)):
                        output_pair(mode, suite, raw_dump, original_report, kind, populated)
                for kind in ("case", "case-parent", "parent-only"):
                    for populated in (False, True):
                        output_pair(mode, suite, raw_dump, original_report, kind, populated)
                if extended_paths:
                    output_pair(mode, suite, raw_dump, original_report, "extended", populated=False)
                    output_pair(mode, suite, raw_dump, original_report, "extended-case", populated=False)
                check_output_pair_mutant(mode, suite, raw_dump, original_report, "same", True, pair_mutant)
        if extended_fallback_witness or case_insensitive:
            fallback_call = "return missing_leaf_alias(resolved_first, resolved_second, other_is_input=second_is_input)"
            seeded = source.replace(fallback_call, "return False  # seeded missing-leaf bypass", 1)
            assert seeded != source, "missing-leaf alias mutant was not seeded"
            fallback_mutant = root / "missing-leaf-bypass.py"
            fallback_mutant.write_text(seeded, encoding="utf-8")
            if extended_fallback_witness:
                check_output_pair_mutant("ab", "steady", valid.encode("utf-8"), b"", "extended", False,
                                         fallback_mutant)
            if case_insensitive:
                check_output_pair_mutant("ab", "steady", valid.encode("utf-8"), b"", "case", False,
                                         fallback_mutant)

        # Optional C evidence I/O failure must be warning-only as well.
        for mode, code, level in (("ab", 2, "error"), ("c", 0, "warning")):
            process = subprocess.run([sys.executable, str(helper), mode, "--left", str(root / "left.txt"),
                                      "--right", str(root / "right.txt"), "--report", str(root)],
                                     capture_output=True, text=True, timeout=15)
            assert process.returncode == code and f"::{level}::" in process.stdout, process
            report = root / "summary-failure.json"
            process = subprocess.run([sys.executable, str(helper), mode, "--left", str(root / "left.txt"),
                                      "--right", str(root / "right.txt"), "--report", str(report),
                                      "--summary", str(root)], capture_output=True, text=True, timeout=15)
            result = json.loads(report.read_text(encoding="utf-8"))
            assert process.returncode == result["exit_code"] == code and f"::{level}::" in process.stdout, process
            assert result["classification"] == ("INFRASTRUCTURE" if mode == "ab" else "INFORMATIONAL_UNAVAILABLE"), result
        # NR-011's independent text fixture is not generated by the DSP tool.
        transient_rows = [line for line in transient.splitlines() if line.startswith("transition-")]
        assert len(transient_rows) == 5
        first_transient = transient_rows[0]
        trace_change = transient.replace("1111111111111111", "fedcba9876543210", 1)
        final_change = transient.replace(first_transient, first_transient.replace(" 4 ", " 9 "))
        audio_change = transient.replace("0000000000000001", "ffffffffffffffff", 1)
        for text in (transient, "\n".join(reversed(transient_rows)),
                     "\ufeff\r\n" + "\r\n".join("\t".join(row.split()) for row in transient_rows),
                     transient.replace("1111111111111111", "ABCDEF0123456789")):
            process, result = run(text, text, suite="transitions")
            assert process.returncode == 0 and result["classification"] == "IDENTICAL", result
            assert result["hashes"]["compared_scenarios"] == 5 and result["schema_version"] == 2, result
            assert result["latency_trace"]["status"] == "EQUAL", result
        process, result = run(transient, audio_change, suite="transitions")
        assert process.returncode == 1 and result["classification"] == "NUMERICAL", result
        assert result["latency_trace"]["status"] == "EQUAL", result
        assert len(result["hashes"]["differences"]) == 1 and "::error::NUMERICAL:" in process.stdout

        def transition_metadata_regression(text: str, script: Path = helper) -> dict:
            process, result = run(transient, text, script=script, suite="transitions")
            assert process.returncode == 1 and result["classification"] == "TRANSITION_LATENCY", result
            assert result["hashes"]["status"] == "IDENTICAL" and "::error::TRANSITION_LATENCY:" in process.stdout
            return result

        assert transition_metadata_regression(trace_change)["latency_trace"]["differences"] == [
            {"scenario": "transition-bypass-mix", "A": "1111111111111111", "B": "fedcba9876543210"}]
        assert transition_metadata_regression(final_change)["latency"]["differences"] == [
            {"scenario": "transition-bypass-mix", "A": 4, "B": 9}]
        for bad, reason in (("\n".join(transient_rows[:-1]), "missing scenarios"),
                            (transient + first_transient + "\n", "duplicate identity"),
                            (transient.replace("1111111111111111", "not-a-trace"), "invalid 16-hex latency trace"),
                            (transient.replace(first_transient, " ".join(first_transient.split()[:3])), "required 4"),
                            (transient + first + "\n", "unknown scenario"),
                            (valid, "unknown scenario"), ("", "missing scenarios")):
            for mode in ("ab", "c"):
                process, result = run(transient, bad, mode, suite="transitions")
                assert process.returncode == (2 if mode == "ab" else 0), result
                assert result["hashes"]["status"] == result["latency_trace"]["status"] == "NOT_COMPARED"
                assert reason in "\n".join(result["errors"] + result["warnings"]), result
                assert "IDENTICAL" not in process.stdout and "NUMERICAL:" not in process.stdout
        for changed_transient in (audio_change, trace_change, final_change, None):
            process, result = run(transient, changed_transient, "c", suite="transitions")
            assert process.returncode == 0 and "::error::" not in process.stdout, result
        process, result = run(transient, transient)  # no auto-detection or mixed-suite acceptance
        assert process.returncode == 2 and result["classification"] == "INFRASTRUCTURE", result

        metadata_mutant = root / "transition-metadata-bypass.py"
        seeded = source.replace('metadata_mismatch = suite == "transitions" and bool(',
                                'metadata_mismatch = False and suite == "transitions" and bool(', 1)
        assert seeded != source, "transition metadata mutant was not seeded"
        metadata_mutant.write_text(seeded, encoding="utf-8")
        for changed_transient in (trace_change, final_change):
            try:
                transition_metadata_regression(changed_transient, metadata_mutant)
            except AssertionError:
                result = json.loads((root / "result.json").read_text(encoding="utf-8"))
                assert result["classification"] == "IDENTICAL" and result["exit_code"] == 0, result
            else:
                raise AssertionError("transition metadata bypass survived its production-entry regression")

    print(f"DSP dump parser self-test: {cases} production-entry fixtures; "
          "duplicate-overwrite, evidence-guard-bypass, evidence-pair-bypass and "
          "transition-metadata mutants rejected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
