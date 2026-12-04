#!/usr/bin/env python3
"""Fail if same-toolchain non-Chorus fingerprints or latency traces change."""
import argparse
import importlib.util
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("dump_parser", args.repo / "scripts/check-dsp-dump.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    cohorts = {}
    for log, suite in (("dsp-dump", "steady"), ("transitions", "transitions")):
        captures = {}
        for candidate in ("14ms", "9ms", "8ms"):
            path = args.logs / f"{log}-{candidate}.log"
            capture, error = checker.read_dump(path, candidate, suite)
            if error:
                raise ValueError(error)
            captures[candidate] = capture["records"]
        cohorts[suite] = captures
        base = captures["14ms"]
        for candidate in ("9ms", "8ms"):
            changed = {key for key, row in captures[candidate].items() if row["hash"] != base[key]["hash"]}
            for key, row in captures[candidate].items():
                if row["latency"] != base[key]["latency"] or row.get("latency_trace") != base[key].get("latency_trace"):
                    raise ValueError(f"{candidate} changed latency in {key}")
            if suite == "steady":
                expected = {key for key in base if key.startswith("chorus-")}
                if changed != expected:
                    raise ValueError(f"{candidate} unexpected steady DSP changes: {sorted(changed ^ expected)}")
            else:
                unexpected = changed - {"transition-algorithm-os"}
                if unexpected:
                    raise ValueError(f"{candidate} unexpected transition DSP changes: {sorted(unexpected)}")
            print(f"{suite} {candidate}: {len(base) - len(changed)}/{len(base)} audio hashes unchanged, "
                  f"all latency values/traces unchanged, changed audio {sorted(changed)}")
    args.out.write_text(json.dumps(cohorts, indent=2) + "\n")


if __name__ == "__main__":
    main()
