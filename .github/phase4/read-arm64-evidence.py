#!/usr/bin/env python3
"""Verify one retained Phase IV observation archive and print a compact readback."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import statistics
import zipfile


def manifest_for(names, read):
    if len(names) != len(set(names)) or any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts
                                          for n in names):
        raise ValueError("Unexpected repeated or outside path in observation evidence")
    manifests = [n for n in names if n == "SHA256SUMS" or n.endswith("/SHA256SUMS")]
    if len(manifests) != 1:
        raise ValueError("Exactly one observation manifest is required")
    manifest = manifests[0]
    prefix = manifest.removesuffix("SHA256SUMS")
    expected = {}
    for line in read(manifest).decode("ascii").splitlines():
        digest, relative = line.split("  ", 1)
        path = prefix + relative
        if path in expected or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Duplicate or malformed manifest line: {line}")
        expected[path] = digest
    if set(expected) != set(names) - {manifest}:
        raise ValueError("Evidence payload inventory differs from manifest")
    return prefix, expected


def verify(archive):
    names = [i.filename for i in archive.infolist() if not i.is_dir()]
    prefix, expected = manifest_for(names, archive.read)
    for path, digest in expected.items():
        with archive.open(path) as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Payload digest differs: {path}")
    return prefix, len(expected)


def verify_directory(directory):
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unexpected extracted file type: {path}")
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = path

    def read(name):
        return files[name].read_bytes()

    prefix, expected = manifest_for(list(files), read)
    for path, digest in expected.items():
        with files[path].open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Payload digest differs: {path}")
    return prefix, len(expected), list(files), read


def records(names, read_bytes, prefix):
    def read(name):
        return json.loads(read_bytes(prefix + name))

    def present(name):
        return prefix + name in names

    machine = read("machine.json") if present("machine.json") else None
    print("Machine", json.dumps(machine, sort_keys=True))
    status = read("state.json") if present("state.json") else None
    print("Status", json.dumps(status, sort_keys=True))
    if present("harness.json"):
        print("Harness", json.dumps(read("harness.json"), sort_keys=True))
    if not status or not present("plan.json"):
        return
    plan = read("plan.json")
    labels = dict(plan["variants"])
    for label, commit in labels.items():
        if present(f"{label}/source.json"):
            observed = read(f"{label}/source.json")
            if observed["commit"] != commit:
                raise ValueError(f"{label} source pin disagrees")
            print("Source", label, json.dumps(observed, sort_keys=True))
        path = f"{label}/binaries.json"
        if present(path):
            print("Executable identities", label, json.dumps(read(path), sort_keys=True))
        compile_path = f"{label}/compile-commands-diagnostic.json"
        if present(compile_path):
            for entry in read(compile_path):
                if ("CMakeFiles/AnamorphTests.dir/" in entry["command"]
                        and entry["file"].endswith("/src/dsp/MultibandWidth.cpp")):
                    print("Diagnostic compiler command", label, entry["command"])
                    break
        for name in ("lr4-exceptional", "h4-warm-dry", "mix-zero-h4", "mono-maker-reprepare", "dsp", "state"):
            path = f"{label}/{name}.log"
            command = path + ".command.json"
            if present(path) and present(command):
                lines = read_bytes(prefix + path).decode(errors="replace").splitlines()
                checks = [line for line in lines if re.search(r"\b[0-9]+ checks, [0-9]+ failures\b", line)]
                result = read(command).get("exit")
                print("Tests", label, name, "exit", result, *checks[-2:])
                if result:
                    witnesses = [line for line in lines if re.search(r"FAIL|Error|error:", line)][:12]
                    print("Failed test witnesses", label, name, *witnesses, sep="\n")
        for stage in ("configure", "build", "fetch", "checkout"):
            path = f"{label}/{stage}.log"
            command = path + ".command.json"
            if present(command) and read(command).get("exit") != 0:
                stderr = path + ".stderr"
                witness = read_bytes(prefix + stderr).decode(errors="replace").splitlines() if present(stderr) else []
                print("Failed stage", label, stage, *witness[-12:], sep="\n")
        for dump in ("steady.txt", "transitions.txt"):
            path = f"{label}/{dump}"
            if present(path):
                data = read_bytes(prefix + path)
                count = sum(bool(line) and not line.startswith(b"#") for line in data.splitlines())
                reference = f"baseline/{dump}"
                same = present(reference) and data == read_bytes(prefix + reference)
                print(f"Dump {label} {dump}: {count} rows, matches baseline={same}, SHA-256 {hashlib.sha256(data).hexdigest()}")

    if not present("timing-summary.json"):
        return
    timing = read("timing-summary.json")
    table = {(row["variant"], row["cell"]): row["repetitions"] for row in timing}
    if len(table) != len(timing):
        raise ValueError("Repeated timing summary cell")
    complete = status["state"] in ("completed", "candidate_failure")
    if complete:
        planned = {(label, cell[0]) for label in status["completed"] for cell in plan["cells"]}
        if set(table) != planned:
            raise ValueError("Completed campaign lacks the full timing grid")
        expected_reps = set(range(1, plan["repeats"] + 1))
        if any(len(rows) != len(expected_reps) or {r["rep"] for r in rows} != expected_reps
               for rows in table.values()):
            raise ValueError("Completed campaign lacks all distinct repetitions per cell")
    seen = Counter()
    for cell in plan["cells"]:
        name, bands, case, rate, block, instances = cell
        baseline = {r["rep"]: r for r in table.get(("baseline", name), ())}
        expected = {}
        for label in status["completed"]:
            rows = table.get((label, name), ())
            for r in rows:
                path = f"{label}/bench-{name}-{r['rep']}.json"
                raw = read(path)
                request = (bands, case, rate, block, instances, r["rep"], False, plan["seconds"])
                fields = ("bands", "case", "rate", "block", "instances", "rep", "smoke", "seconds")
                if tuple(raw[key] for key in fields) != request or raw["schema"] != 1:
                    raise ValueError(f"Unbound native timing row {path}")
                durations = sorted(raw["block_ns"])
                groups = math.ceil(rate * plan["seconds"] / block)
                if len(durations) != groups or len(raw["outputs"]) != instances:
                    raise ValueError(f"Incomplete timing row {path}")
                for key in ("audio_hash", "input_hash"):
                    if any(not re.fullmatch("[0-9a-f]{16}", x[key]) for x in raw["outputs"]):
                        raise ValueError(f"Invalid {key} in {path}")
                if (r["median_ns"] != statistics.median(durations)
                        or r["p95_ns"] != durations[math.ceil(.95 * groups) - 1]
                        or r["p99_ns"] != durations[math.ceil(.99 * groups) - 1]
                        or r["max_ns"] != durations[-1]
                        or r["period_crossings"] != sum(ns * rate > 1_000_000_000 * block for ns in durations)):
                    raise ValueError(f"Timing summary disagrees with raw receipt {path}")
                reference = expected.setdefault(r["rep"], raw["outputs"])
                if raw["outputs"] != reference:
                    raise ValueError(f"Audio, input, latency or scope mismatch {path}")
                seen[label] += 1
            if not rows:
                continue
            medians = [r["median_ns"] for r in rows]
            comparison = [100 * (r["median_ns"] / baseline[r["rep"]]["median_ns"] - 1) for r in rows]
            print("Timing", name, label, json.dumps({
                "median_ns": statistics.median(medians), "median_min_ns": min(medians),
                "median_max_ns": max(medians), "p95_ns": statistics.median(r["p95_ns"] for r in rows),
                "p99_ns": statistics.median(r["p99_ns"] for r in rows), "max_ns": max(r["max_ns"] for r in rows),
                "period_crossings": sum(r["period_crossings"] for r in rows), "groups": sum(r["groups"] for r in rows),
                "paired_change_percent": round(statistics.median(comparison), 3), "reps_faster": sum(v < 0 for v in comparison),
                "paired_change_min_percent": round(min(comparison), 3), "paired_change_max_percent": round(max(comparison), 3),
            }, sort_keys=True))
    print("Timing rows verified", dict(seen))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--digest", help="Trusted outer SHA-256 from Actions artifact metadata")
    args = parser.parse_args()
    if args.evidence.is_dir():
        if args.digest:
            raise ValueError("The outer digest must be checked by the pinned archive downloader")
        prefix, count, names, read = verify_directory(args.evidence)
        print(f"Verified all {count} extracted payload digests against the retained manifest")
        records(names, read, prefix)
        return
    with args.evidence.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if args.digest and digest != args.digest.removeprefix("sha256:"):
        raise ValueError("Artifact ZIP differs from the Actions artifact digest")
    with zipfile.ZipFile(args.evidence) as archive:
        prefix, count = verify(archive)
        print(f"Verified {count} payload digests, whole archive SHA-256 {digest}")
        records(archive.namelist(), archive.read, prefix)


if __name__ == "__main__":
    main()
