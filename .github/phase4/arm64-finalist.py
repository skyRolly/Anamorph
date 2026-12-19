#!/usr/bin/env python3
"""Compare the exact Phase IV finalist with its x86-headroom baseline."""

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import sys

BASE = "b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9"
BASE_TREE = "29a487b843a6fce38d86fd014112cb50fdc58a5f"
PIN = "ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a"
MAC = platform.system() == "Darwin"
TARGETS = ("AnamorphTests", "AnamorphStateTests", "AnamorphDspDump")
if MAC:
    TARGETS += ("AnamorphBench",)
CELLS = (
    ("stress-4", 4, "os8", 192000, 64, 4),
    ("stress-8", 4, "os8", 192000, 128, 8),
)
REPEATS = 5
MEASUREMENT_SECONDS = 10


def utc():
    return datetime.now(timezone.utc).isoformat()


def capture(argv, *, cwd=None, optional=False):
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=60)
    if result.returncode and not optional:
        raise RuntimeError(f"{argv}: {result.stderr.strip()}")
    return result.stdout.strip() if not result.returncode else None


def logged(argv, output, *, cwd=None, timeout=600):
    print(f"{utc()} {argv!r}", flush=True)
    receipt = output.with_suffix(output.suffix + ".command.json")
    record = {"command": [str(arg) for arg in argv], "started": utc()}
    try:
        with output.open("wb") as log, output.with_suffix(output.suffix + ".stderr").open("wb") as err:
            result = subprocess.run(argv, cwd=cwd, stdout=log, stderr=err, timeout=timeout)
        record["exit"] = result.returncode
        if result.returncode:
            for path in (output, output.with_suffix(output.suffix + ".stderr")):
                tail = path.read_text(errors="replace").splitlines()[-16:]
                print(f"{path.name} failure tail", *tail, sep="\n", flush=True)
            raise RuntimeError(f"{output.name} returned {result.returncode}. See the retained output.")
    finally:
        record["finished"] = utc()
        write_json(receipt, record)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="ascii")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def variants(manifest):
    rows = [("baseline", BASE)]
    for feed in manifest.read_text(encoding="ascii").splitlines():
        row = feed.split()
        if not row or row[0].startswith("#"):
            continue
        if (len(row) != 2 or not re.fullmatch(r"[a-z][a-z0-9-]{0,29}", row[0])
                or not re.fullmatch(r"[0-9a-f]{40}", row[1])):
            raise ValueError(f"Variant line requires a lowercase label and a full SHA: {feed!r}")
        if any(label == row[0] or sha == row[1] for label, sha in rows):
            raise ValueError(f"Duplicate variant: {feed!r}")
        rows.append(tuple(row))
    if len(rows) != 2 or rows[1][0] != "finalist":
        raise ValueError("The manifest must bind exactly one finalist commit")
    return rows


def machine():
    architecture = platform.machine()
    target = ("Darwin", "arm64") if MAC else ("Linux", "aarch64")
    if (platform.system(), architecture) != target or os.environ.get("RUNNER_ARCH") != "ARM64":
        raise RuntimeError("This experiment requires the selected native GitHub ARM64 runner")
    common = {
        "arch": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "cmake": capture(["cmake", "--version"]),
        "ninja": capture(["ninja", "--version"]),
        "utc": utc(),
        "image": os.environ.get("ImageOS"),
        "image_version": os.environ.get("ImageVersion"),
        "run": os.environ.get("GITHUB_RUN_ID"),
        "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
    }
    if not MAC:
        triplet = capture(["g++", "-dumpmachine"])
        if not triplet.startswith("aarch64-"):
            raise RuntimeError(f"Unexpected GCC target {triplet!r}")
        return common | {
            "scope": "Exploratory GCC AArch64 correctness only. Linux ARM64 is not a supported product platform.",
            "os": Path("/etc/os-release").read_text(),
            "compiler": capture(["g++", "--version"]),
            "target": triplet,
            "kernel": capture(["uname", "-srm"]),
        }
    translated = capture(["sysctl", "-in", "sysctl.proc_translated"])
    if translated not in ("", "0"):
        raise RuntimeError(f"Unexpected macOS translation status {translated!r}")
    return common | {
        "scope": "Hosted virtual Apple Silicon, offline serial engine calls. Comparative observations only.",
        "translation_status": translated,
        "os": capture(["sw_vers"]),
        "hardware_model": capture(["sysctl", "-n", "hw.model"]),
        "cpu_model": capture(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "virtualization": capture(["sysctl", "-in", "kern.hv_vmm_present"], optional=True),
        "compiler": capture(["xcrun", "clang++", "--version"]),
        "sdk": capture(["xcrun", "--show-sdk-version"]),
    }


def load_window():
    return {
        "utc": utc(),
        "loadavg": list(os.getloadavg()),
        "thermal": capture(["pmset", "-g", "therm"], optional=True),
    }


def build_variant(root, source, build, output, label, commit):
    record = output / label
    record.mkdir()
    exists = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=root, check=False)
    if exists.returncode:
        logged(["git", "fetch", "--no-tags", "--depth=1", "origin", commit],
               record / "fetch.log", cwd=root, timeout=180)
    tree = capture(["git", "rev-parse", f"{commit}^{{tree}}"], cwd=root)
    if label == "baseline" and tree != BASE_TREE:
        raise RuntimeError(f"Baseline tree differs: {tree}")
    logged(["git", "diff", "--exit-code", BASE, commit, "--", "CMakeLists.txt", "cmake", "src/dsp/lr4_production",
            ".github/workflows/release.yml"], record / "production-boundary.log", cwd=root)
    logged(["git", "checkout", "--detach", commit], record / "checkout.log", cwd=source)
    if capture(["git", "status", "--porcelain=v1"], cwd=source):
        raise RuntimeError(f"{label} source checkout is dirty")
    write_json(record / "source.json", {"commit": commit, "tree": tree, "baseline": BASE})
    options = [
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
        "-DANAMORPH_BUILD_TESTS=ON", "-DANAMORPH_BUILD_STANDALONE=OFF",
        f"-DANAMORPH_BUILD_BENCH={'ON' if MAC else 'OFF'}", "-DANAMORPH_BUILD_DSPDUMP=ON",
        "-DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON", "-DANAMORPH_LR4_DIAGNOSTIC_TOOLS=ON",
    ]
    if MAC:
        options += ["-DCMAKE_OSX_ARCHITECTURES=arm64", "-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13"]
    else:
        options += ["-DCMAKE_C_COMPILER=gcc", "-DCMAKE_CXX_COMPILER=g++"]
    if shutil.which("ccache"):
        options += ["-DCMAKE_C_COMPILER_LAUNCHER=ccache", "-DCMAKE_CXX_COMPILER_LAUNCHER=ccache"]
    logged(["cmake", "-S", source, "-B", build, "-G", "Ninja", *options],
           record / "configure.log", timeout=600)
    shutil.copyfile(build / "CMakeCache.txt", record / "CMakeCache.txt")
    cache = (build / "CMakeCache.txt").read_text()
    if f"ANAMORPH_JUCE_TAG:STRING={PIN}" not in cache:
        raise RuntimeError(f"{label} does not use the reviewed JUCE pin")
    compile_commands = json.loads((build / "compile_commands.json").read_text())
    relevant = [r for r in compile_commands if r["file"].endswith(("/MultibandWidth.cpp", "/bench.cpp", "/dsp_tests.cpp"))]
    for key in TARGETS:
        match = [r for r in relevant if f"CMakeFiles/{key}.dir/" in r["command"]
                 and r["file"].endswith("/src/dsp/MultibandWidth.cpp")]
        if len(match) != 1 or "-DANAMORPH_LR4_DIAGNOSTIC=1" not in match[0]["command"]:
            raise RuntimeError(f"{label} {key} lacks the diagnostic compile route")
    write_json(record / "compile-commands-diagnostic.json", relevant)
    logged(["cmake", "--build", build, "--config", "Release", "--target", *TARGETS],
           record / "build.log", timeout=2100)
    obj = build / "CMakeFiles/AnamorphTests.dir/src/dsp/MultibandWidth.cpp.o"
    assembly = ["xcrun", "otool", "-tvV", obj] if MAC else ["objdump", "-d", obj]
    logged(assembly, record / "multiband.arm64.asm")
    binaries = {name: build / f"{name}_artefacts/Release/{name}" for name in TARGETS}
    identity = {}
    for name, binary in binaries.items():
        if MAC:
            arch = capture(["lipo", "-archs", binary])
            if arch != "arm64":
                raise RuntimeError(f"{binary} is not thin arm64: {arch!r}")
            note = {"macho_uuid": capture(["xcrun", "dwarfdump", "--uuid", binary])}
            sizing = ["xcrun", "size", "-m", binary]
        else:
            elf = capture(["readelf", "-h", binary])
            if not re.search(r"Machine:\s+AArch64", elf):
                raise RuntimeError(f"{binary} is not an AArch64 ELF")
            arch = "AArch64"
            notes = capture(["readelf", "-n", binary])
            note = {"elf_build_id": next((line.strip() for line in notes.splitlines() if "Build ID:" in line), None)}
            sizing = ["size", "-A", binary]
        logged(sizing, record / f"{name}.size.txt")
        identity[name] = {"sha256": sha256(binary), "bytes": binary.stat().st_size, "arch": arch} | note
        print(f"{label} {name} identity {json.dumps(identity[name], sort_keys=True)}", flush=True)
    write_json(record / "binaries.json", identity)
    bench = None
    if MAC:
        bench = source.parent / f"AnamorphBench-{label}"
        shutil.copy2(binaries["AnamorphBench"], bench)
    focus = ("lr4-exceptional", "h4-warm-dry", "mix-zero-h4", "n2-controls", "mono-maker-reprepare")
    for selector in focus:
        logged([binaries["AnamorphTests"], f"--{selector}"], record / f"{selector}.log", cwd=source)
    logged([binaries["AnamorphTests"]], record / "dsp.log", cwd=source)
    logged([binaries["AnamorphStateTests"]], record / "state.log", cwd=source)
    for name in (*focus, "dsp", "state"):
        lines = (record / f"{name}.log").read_text(errors="replace").splitlines()
        check_lines = [line for line in lines if re.search(r"\b[0-9]+ checks, [0-9]+ failure(?:s|\(s\))", line)]
        print(f"{label} {name}: {check_lines[-1] if check_lines else 'exit 0, see raw log'}", flush=True)
    logged([binaries["AnamorphDspDump"]], record / "steady.txt", cwd=source)
    logged([binaries["AnamorphDspDump"], "--transitions"], record / "transitions.txt", cwd=source)
    if shutil.which("ccache"):
        logged(["ccache", "--show-stats"], record / "ccache.txt")
    if capture(["git", "status", "--porcelain=v1"], cwd=source):
        raise RuntimeError(f"{label} source changed during the build or tests")
    return bench


def check_dumps(output, label):
    for filename in ("steady.txt", "transitions.txt"):
        expected = (output / "baseline" / filename).read_bytes()
        actual = (output / label / filename).read_bytes()
        if not actual or actual != expected:
            raise RuntimeError(f"{label} has a same-architecture {filename} mismatch")
        print(f"{label} matched {filename} SHA-256 {hashlib.sha256(actual).hexdigest()}", flush=True)


def validate_benchmark(row, cell, rep):
    _, bands, case, rate, block, instances = cell
    want = (1, "engine-group", bands, case, rate, block, instances, rep, False, MEASUREMENT_SECONDS)
    fields = ("schema", "kind", "bands", "case", "rate", "block", "instances", "rep", "smoke", "seconds")
    if tuple(row[key] for key in fields) != want or not row["cpu"]:
        raise ValueError("Engine-group identity disagrees with the registered command")
    frame_count = math.ceil(MEASUREMENT_SECONDS * rate / block) * block
    times = row["block_ns"]
    outputs = row["outputs"]
    if (len(times) != frame_count // block or row["frames_per_instance"] != frame_count
            or not all(type(v) is int and v > 0 for v in times) or len(outputs) != instances):
        raise ValueError("Engine-group sample inventory is incomplete")
    for r in outputs:
        if r["scope_end"] - r["scope_start"] != frame_count:
            raise ValueError("Scope publication continuity disagrees")
        for key in ("audio_hash", "input_hash"):
            if not re.fullmatch(r"[0-9a-f]{16}", r[key]):
                raise ValueError(f"Invalid output identity {r[key]!r}")
    return outputs, times


def summarize(times, rate, block, instances):
    ordered = sorted(times)
    percentile = lambda p: ordered[math.ceil(p * len(ordered)) - 1]
    return {
        "groups": len(times), "median_ns": statistics.median(ordered),
        "p95_ns": percentile(.95), "p99_ns": percentile(.99), "max_ns": ordered[-1],
        "serial_median_per_instance_ns": statistics.median(ordered) / instances,
        "period_ns": 1e9 * block / rate,
        "period_crossings": sum(t * rate > 1_000_000_000 * block for t in times),
    }


def compare_benchmarks(output, binaries):
    results = defaultdict(list)
    identities = {}
    for cell_index, cell in enumerate(CELLS):
        name, bands, case, rate, block, instances = cell
        labels = list(binaries)
        for rep in range(1, REPEATS + 1):
            # Both order and direction vary between repeated comparisons.
            offset = (rep - 1 + cell_index) % len(labels)
            order = labels[offset:] + labels[:offset]
            if rep % 2 == 0:
                order.reverse()
            observed = {}
            for label in order:
                record = output / label / f"bench-{name}-{rep}.json"
                if record.exists():
                    raise ValueError("Measurement output must be fresh")
                args = [binaries[label], "--engine-group-json", "--instances", str(instances),
                        "--bands", str(bands), "--case", case, "--rate", str(rate),
                        "--block", str(block), "--seconds", str(MEASUREMENT_SECONDS), "--rep", str(rep)]
                logged(args, record)
                row = json.loads(record.read_text())
                observed[label], times = validate_benchmark(row, cell, rep)
                results[(label, name)].append(summarize(times, rate, block, instances)
                                              | {"rep": rep, "order": order, "rss_prepared": row["rss_prepared"]})
            expected = observed["baseline"]
            if any(actual != expected for actual in observed.values()):
                raise ValueError(f"Benchmark output/latency/scope mismatch for {name} repetition {rep}")
            if name in identities and identities[name] != expected:
                raise ValueError(f"Nondeterministic benchmark output/latency/scope for {name}")
            identities[name] = expected
            # Keep the artifact useful if the next test fails.
            write_json(output / "timing-summary.json", [
                {"variant": k[0], "cell": k[1], "repetitions": rows} for k, rows in results.items()
            ])
    aggregate = []
    for (label, name), rows in results.items():
        medians = [row["median_ns"] for row in rows]
        historical = {row["rep"]: row["median_ns"] for row in results[("baseline", name)]}
        paired = [100 * (row["median_ns"] / historical[row["rep"]] - 1) for row in rows]
        record = {
            "variant": label, "cell": name, "repetitions": len(rows),
            "median_ns": statistics.median(medians), "median_range_ns": [min(medians), max(medians)],
            "median_of_p95_ns": statistics.median(row["p95_ns"] for row in rows),
            "median_of_p99_ns": statistics.median(row["p99_ns"] for row in rows),
            "maximum_ns": max(row["max_ns"] for row in rows),
            "serial_median_per_instance_ns": statistics.median(row["serial_median_per_instance_ns"] for row in rows),
            "period_crossings": sum(row["period_crossings"] for row in rows),
            "crossings_by_repetition": [row["period_crossings"] for row in rows],
            "maximum_ns_by_repetition": [row["max_ns"] for row in rows],
            "groups": sum(row["groups"] for row in rows),
            "paired_median_change_percent": statistics.median(paired),
            "paired_change_range_percent": [min(paired), max(paired)],
            "repetitions_faster": sum(ratio < 0 for ratio in paired),
        }
        aggregate.append(record)
        print("ARM64 observation " + json.dumps(record, sort_keys=True), flush=True)
    write_json(output / "timing-aggregate.json", aggregate)


def main():
    root = Path(__file__).resolve().parents[2]
    temp = Path(os.environ["RUNNER_TEMP"]) / "phase4-arm64"
    temp.mkdir()
    source, build = temp / "source", temp / "build"
    output = root / "phase4-native-evidence"
    output.mkdir(exist_ok=True)
    collection = {"state": "started", "failed": [], "completed": []}
    write_json(output / "state.json", collection)
    try:
        host = machine()
        write_json(output / "machine.json", host)
        print("Native environment " + json.dumps(host, sort_keys=True), flush=True)
        inputs = variants(root / ".github/phase4/arm64-finalist.tsv")
        write_json(output / "plan.json", {"variants": inputs, "cells": CELLS if MAC else (), "repeats": REPEATS if MAC else 0,
                                         "seconds": MEASUREMENT_SECONDS})
        head = capture(["git", "rev-parse", "HEAD"], cwd=root)
        write_json(output / "harness.json", {"commit": head, "script_sha256": sha256(Path(__file__))})
        logged(["git", "fetch", "--no-tags", "--depth=1", "origin", BASE], output / "baseline-fetch.log", cwd=root)
        logged(["git", "worktree", "add", "--detach", source, BASE], output / "worktree.log", cwd=root)
        binaries = {}
        for label, commit in inputs:
            try:
                binary = build_variant(root, source, build, output, label, commit)
                check_dumps(output, label)
            except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
                collection["failed"].append({"variant": label, "error": str(error)})
                print(f"{label} validation failed: {error}", flush=True)
                if label == "baseline":
                    raise
                continue
            binaries[label] = binary
            collection["completed"].append(label)
            write_json(output / "state.json", collection)
        if MAC and not collection["failed"]:
            write_json(output / "machine-before-timing.json", load_window())
            compare_benchmarks(output, binaries)
            write_json(output / "machine-after-timing.json", load_window())
            for label, binary in binaries.items():
                expected = json.loads((output / label / "binaries.json").read_text())
                if sha256(binary) != expected["AnamorphBench"]["sha256"]:
                    raise RuntimeError(f"{label} benchmark bytes changed")
        collection["state"] = "candidate_failure" if collection["failed"] else "completed"
        return 1 if collection["failed"] else 0
    except BaseException as error:
        collection.update(state="failed", error=str(error))
        raise
    finally:
        write_json(output / "state.json", collection)
        with (output / "SHA256SUMS").open("w", encoding="ascii") as manifest:
            for file in sorted(output.rglob("*")):
                if file.is_file() and file.name != "SHA256SUMS":
                    manifest.write(f"{sha256(file)}  {file.relative_to(output).as_posix()}\n")


if __name__ == "__main__":
    sys.exit(main())
