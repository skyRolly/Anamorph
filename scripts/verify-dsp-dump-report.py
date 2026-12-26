#!/usr/bin/env python3
"""Check a completed Windows DSP comparison against the actual raw dumps."""

import argparse
import json
from pathlib import Path
from runpy import run_path
import sys


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON object member")
    return obj


def expected_report(mode, suite, left, right):
    # Share the raw grammar and digest capture, not the producer's verdict.
    read_dump = run_path(str(Path(__file__).with_name("check-dsp-dump.py")))["read_dump"]
    a, b = ("A", "B") if mode == "ab" else ("B", "C")
    inputs = {}
    for label, path in ((a, left), (b, right)):
        item, error = read_dump(path, label, suite)
        if error:
            raise ValueError(f"raw input {label} cannot support a comparison")
        inputs[label] = item

    records_a, records_b = inputs[a]["records"], inputs[b]["records"]
    expected = {"schema_version": 1, "mode": mode, "inputs": inputs,
                "errors": [], "warnings": []}
    comparisons = [("hashes", "hash", "IDENTICAL"), ("latency", "latency", "EQUAL")]
    transitions = suite == "transitions"
    if transitions:
        expected.update(schema_version=2, suite=suite)
        comparisons.append(("latency_trace", "latency_trace", "EQUAL"))

    for key, field, equal_status in comparisons:
        differences = []
        for scenario in sorted(records_a):
            x, y = records_a[scenario][field], records_b[scenario][field]
            if x != y:
                differences.append({"scenario": scenario, a: x, b: y})
        expected[key] = {
            "status": "DIFFERENT" if differences else equal_status,
            "compared_scenarios": len(records_a),
            "differences": differences,
        }

    latency = expected["latency"]["differences"]
    if not transitions or mode == "c":
        expected["warnings"] = [
            f"METADATA: {row['scenario']} reported latency {a}={row[a]}, "
            f"{b}={row[b]}; separate from ADR-0032 hash equality"
            for row in latency
        ]
    if mode == "c":
        classification, code = "INFORMATIONAL", 0
    elif expected["hashes"]["differences"]:
        classification, code = "NUMERICAL", 1
    elif transitions and (latency or expected["latency_trace"]["differences"]):
        classification, code = "TRANSITION_LATENCY", 1
    else:
        classification, code = "IDENTICAL", 0
    expected.update(classification=classification, exit_code=code)
    return expected


def verify(report, mode, suite, left, right, code):
    expected = expected_report(mode, suite, left, right)
    actual = json.loads(report.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(actual, dict) or actual.keys() != expected.keys():
        raise ValueError("comparison report fields do not match the selected schema")

    for section in ("hashes", "latency", "latency_trace"):
        if section not in expected:
            continue
        value = actual[section]
        rows = value.get("differences") if isinstance(value, dict) else None
        if not isinstance(rows, list) or not all(
                isinstance(row, dict) and isinstance(row.get("scenario"), str) for row in rows):
            raise ValueError(f"invalid {section} difference rows")
        # Array ordering has no effect on evidence membership. Retain
        # duplicate entries so they fail the comparison below.
        value["differences"] = sorted(rows, key=lambda row: row["scenario"])

    for key, value in expected.items():
        # Unlike Python's numeric equality, JSON preserves the distinction
        # between booleans, integers, floats and strings.
        if json.dumps(actual[key], sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"comparison report {key} disagrees with raw evidence")
    if code != expected["exit_code"]:
        raise ValueError("completed checker exit disagrees with raw evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("ab", "c"))
    parser.add_argument("--suite", choices=("steady", "transitions"), required=True)
    parser.add_argument("--left", type=Path, required=True)
    parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--exit-code", type=int, required=True)
    args = parser.parse_args()
    try:
        verify(args.report, args.mode, args.suite, args.left, args.right, args.exit_code)
    except (OSError, ValueError) as error:
        print(f"DSP dump report verification failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
