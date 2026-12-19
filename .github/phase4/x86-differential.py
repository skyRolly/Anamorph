#!/usr/bin/env python3
"""Compare immutable diagnostic LR4 test and dump builds on one runner."""

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SOURCES = {
    "baseline": ("1a07921358982a4a945c17932f3fc235de6c9bcf", "3931025022b5f258700d9fe16d2801000d6bd56f"),
    "candidate": ("b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9", "29a487b843a6fce38d86fd014112cb50fdc58a5f"),
}
JUCE = "ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a"
TARGETS = ("AnamorphTests", "AnamorphDspDump")
CHECKS = re.compile(rb"(?m)^([1-9][0-9]*) checks, 0 failures\r?$")
LANES = {
    "windows-msvc-x64": ("Windows", "X64"),
    "macos-native-intel": ("Darwin", "X64"),
    "macos-rosetta-x86-64": ("Darwin", "ARM64"),
}


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def logged(args, log, *, cwd=None, env=None, timeout=90, check=True):
    args = [str(arg) for arg in args]
    started = time.monotonic()
    record = {"argv": args, "cwd": str(cwd or Path.cwd()), "started_utc": utc(),
              "timeout_seconds": timeout, "returncode": None}
    receipt = log.with_suffix(log.suffix + ".command.json")
    write_json(receipt, record)
    try:
        with log.open("wb") as output:
            result = subprocess.run(args, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT,
                                    timeout=timeout, check=False)
        record["returncode"] = result.returncode
    except (OSError, subprocess.TimeoutExpired) as error:
        record["error"] = str(error)
    finally:
        record["elapsed_seconds"] = round(time.monotonic() - started, 3)
        write_json(receipt, record)
    print(f"{log.parent.name}/{log.name}: {record['returncode']} ({record['elapsed_seconds']}s)",
          flush=True)
    if check and record["returncode"] != 0:
        raise RuntimeError(f"{log.name} did not complete successfully: {record}")
    return record["returncode"]


def output(args, *, cwd=None):
    return subprocess.check_output([str(arg) for arg in args], cwd=cwd, text=True, timeout=45).strip()


def cache_entries(path):
    values = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([A-Za-z0-9_]+):[^=]+=(.*)", row)
        if match:
            values[match[1]] = match[2]
    return values


def native_route(lane, temp, record):
    system, runner_arch = LANES[lane]
    if platform.system() != system or os.environ["RUNNER_ARCH"] != runner_arch:
        raise RuntimeError(f"{lane} is on unexpected OS/architecture: {platform.uname()}")
    env = os.environ.copy()
    route = []
    logged(["cmake", "--version"], record / "cmake.log")
    if system == "Windows":
        info = "$PSVersionTable; Get-CimInstance Win32_Processor | Select-Object Name,Architecture; Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber"
        logged(["pwsh", "-NoProfile", "-Command", info], record / "native-cpu-os.log")
        return route, env

    logged(["sw_vers"], record / "sw-vers.log")
    if shutil.which("ninja") is None:
        logged(["brew", "install", "ninja"], record / "ninja-install.log", timeout=240)
    for name, args in (("cpu", ["sysctl", "-n", "machdep.cpu.brand_string"]),
                       ("xcode", ["xcodebuild", "-version"]),
                       ("sdk", ["xcrun", "--sdk", "macosx", "--show-sdk-version"]),
                       ("compiler", ["xcrun", "clang++", "--version"]),
                       ("ninja", ["ninja", "--version"])):
        logged(args, record / f"{name}.log")

    arch = output(["uname", "-m"])
    if lane == "macos-native-intel":
        status = subprocess.run(["sysctl", "-n", "sysctl.proc_translated"], capture_output=True,
                                text=True, timeout=10, check=False)
        (record / "translation.log").write_text(
            f"uname -m={arch}\nreturncode={status.returncode}\n{status.stdout}{status.stderr}",
            encoding="utf-8")
        if arch != "x86_64" or status.stdout.strip() not in ("", "0"):
            raise RuntimeError("The native Intel lane did not have native Intel execution")
        return route, env

    if arch != "arm64":
        raise RuntimeError("The Rosetta lane did not start on native Apple Silicon")
    route = ["arch", "-x86_64"]
    env["ROSETTA_ADVERTISE_AVX"] = "1"
    logged([*route, "/usr/bin/true"], record / "rosetta-launch.log", env=env)
    translated = record / "translation.log"
    logged([*route, "/usr/sbin/sysctl", "-n", "sysctl.proc_translated"], translated, env=env)
    if translated.read_text().strip() != "1":
        raise RuntimeError("The Rosetta probe did not report translation")
    probe = temp / "avx2.c"
    probe.write_text("#include <immintrin.h>\n"
                     "int main(int n, char** v) { (void) v; __m256i a = _mm256_set1_epi32(n);"
                     " a = _mm256_add_epi32(a, a); return _mm256_extract_epi32(a, 0) - 2; }\n",
                     encoding="ascii")
    binary = temp / "avx2"
    logged(["xcrun", "clang", "-arch", "x86_64", "-march=haswell", "-O0", probe, "-o", binary],
           record / "avx2-build.log")
    logged([*route, binary], record / "avx2-run.log", env=env)
    return route, env


def prove_route(build, record, values, windows):
    if values["ANAMORPH_JUCE_TAG"] != JUCE or values["ANAMORPH_X86_ISA_BASELINE"] != "ON":
        raise RuntimeError("Unexpected JUCE or x86 ISA baseline")
    for option in ("ANAMORPH_LR4_DIAGNOSTIC_TESTS", "ANAMORPH_LR4_DIAGNOSTIC_TOOLS"):
        if values[option] != "ON":
            raise RuntimeError(f"{option} did not select the diagnostic profile")

    if windows:
        toolset = re.search(r"[/\\]MSVC[/\\](14\.\d+)(?:\.\d+)+",
                            "\n".join(values.get(key, "") for key in ("CMAKE_CXX_COMPILER", "CMAKE_LINKER")),
                            re.IGNORECASE)
        if (values["CMAKE_GENERATOR_PLATFORM"] != "x64" or not toolset
                or int(toolset[1].split(".")[1]) < 30):
            raise RuntimeError("A native x64 MSVC 14.30+ toolset was not established")
        for name in TARGETS:
            project = build / f"{name}.vcxproj"
            shutil.copyfile(project, record / project.name)
            tree = ET.parse(project)
            release = [element for element in tree.findall("{*}ItemDefinitionGroup")
                       if "Release|x64" in element.attrib.get("Condition", "")]
            if len(release) != 1:
                raise RuntimeError(f"{name} has no unambiguous Release x64 configuration")
            compiler = release[0].find("{*}ClCompile")
            if compiler is None:
                raise RuntimeError(f"{name} has no Release x64 compiler settings")
            compile_options = ET.tostring(compiler, encoding="unicode")
            sources = [str(item.attrib.get("Include", "")).replace("\\", "/")
                       for item in tree.iterfind(".//{*}ClCompile")]
            if (not re.search(r"AdvancedVectorExtensions2|/arch:AVX2", compile_options)
                    or "ANAMORPH_LR4_DIAGNOSTIC=1" not in compile_options
                    or re.search(r"/fp:(fast|contract)|<FloatingPointModel>Fast", compile_options, re.IGNORECASE)
                    or any("/lr4_production/" in path for path in sources)
                    or sum(path.endswith("/src/dsp/MultibandWidth.cpp") for path in sources) != 1):
                raise RuntimeError(f"{name} did not select the expected MSVC AVX2 diagnostic sources/FP")
        return

    if (values["CMAKE_BUILD_TYPE"] != "Release" or values["CMAKE_OSX_ARCHITECTURES"] != "x86_64"
            or values["CMAKE_OSX_DEPLOYMENT_TARGET"] != "10.13"):
        raise RuntimeError("The Mac configure is not thin x86_64 Release")
    commands = json.loads((build / "compile_commands.json").read_text(encoding="utf-8"))
    relevant = [entry for entry in commands if entry["file"].endswith(
        ("/MultibandWidth.cpp", "/dsp_tests.cpp", "/dsp_dump.cpp"))]
    write_json(record / "compile-commands.json", relevant)
    for name in TARGETS:
        matches = [entry for entry in relevant if f"CMakeFiles/{name}.dir/" in entry["command"]
                   and entry["file"].endswith("/MultibandWidth.cpp")]
        if len(matches) != 1:
            raise RuntimeError(f"{name} does not have one Multiband CMake compile command")
        entry = matches[0]
        flags = ("-DANAMORPH_LR4_DIAGNOSTIC=1", "-march=haswell", "-ffp-contract=off")
        if not entry["file"].endswith("/src/dsp/MultibandWidth.cpp") or not all(
                flag in entry["command"] for flag in flags):
            raise RuntimeError(f"{name} did not select the expected AppleClang diagnostic sources/FP")


def binary_identity(path, windows):
    identity = {"path": str(path), "size": path.stat().st_size, "sha256": digest(path)}
    if windows:
        with path.open("rb") as image:
            image.seek(0x3C)
            offset, = struct.unpack("<I", image.read(4))
            image.seek(offset)
            if image.read(6) != b"PE\x00\x00\x64\x86":
                raise RuntimeError(f"Not an x64 PE: {path}")
        identity["machine"] = "PE x64 0x8664"
    else:
        identity["arch"] = output(["lipo", "-archs", path])
        identity["uuid"] = output(["xcrun", "dwarfdump", "--uuid", path])
        if identity["arch"] != "x86_64":
            raise RuntimeError(f"Not a thin x86_64 Mach-O: {path}")
    return identity


def collect(label, commit_tree, temp, record, route, env):
    record.mkdir()
    commit, tree = commit_tree
    source, build = temp / f"{label}-s", temp / f"{label}-b"
    logged(["git", "fetch", "--no-tags", "--depth=1", "origin", commit], record / "fetch.log", timeout=180)
    logged(["git", "-c", "core.longpaths=true", "worktree", "add", "--detach", source, commit],
           record / "checkout.log", timeout=120)
    if output(["git", "rev-parse", "HEAD", "HEAD^{tree}"], cwd=source).splitlines() != [commit, tree]:
        raise RuntimeError(f"{label} commit/tree does not match the approved point")
    if output(["git", "status", "--porcelain=v1"], cwd=source):
        raise RuntimeError(f"{label} source checkout is not clean")
    write_json(record / "source.json", {"commit": commit, "tree": tree})

    windows = platform.system() == "Windows"
    config = ["-A", "x64"] if windows else ["-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
        "-DCMAKE_OSX_ARCHITECTURES=x86_64", "-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"]
    options = ["-DANAMORPH_BUILD_TESTS=ON", "-DANAMORPH_BUILD_DSPDUMP=ON",
               "-DANAMORPH_BUILD_STANDALONE=OFF", "-DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON",
               "-DANAMORPH_LR4_DIAGNOSTIC_TOOLS=ON", "-DANAMORPH_X86_ISA_BASELINE=ON"]
    logged(["cmake", "-S", source, "-B", build, *config, *options], record / "configure.log", timeout=720)
    cache = build / "CMakeCache.txt"
    shutil.copyfile(cache, record / cache.name)
    values = cache_entries(cache)
    prove_route(build, record, values, windows)
    verifier = source / "worklogs" / "save-preset-return" / "verify-effective-juce.py"
    logged([sys.executable, verifier, "--system", platform.system(), "--configured-build-only", build],
           record / "verify-juce.log", timeout=240)
    effective = Path(values["JUCE_SOURCE_DIR"])
    shutil.copyfile(effective / "anamorph-effective-juce.txt", record / "anamorph-effective-juce.txt")
    upstream = build / "_deps" / "juce-src"
    write_json(record / "juce.json", {"commit": output(["git", "rev-parse", "HEAD"], cwd=upstream),
        "tree": output(["git", "rev-parse", "HEAD^{tree}"], cwd=upstream),
        "effective_source": str(effective), "effective_binary": values["JUCE_BINARY_DIR"]})

    logged(["cmake", "--build", build, "--config", "Release", "--parallel", "4", "--verbose",
            "--target", *TARGETS], record / "build.log", timeout=1500)
    if windows:
        for name in TARGETS:
            for trace in (build / f"{name}.dir").rglob("*.command.*.tlog"):
                shutil.copyfile(trace, record / f"{name}-{trace.name}")
    binaries = {name: build / f"{name}_artefacts" / "Release" / f"{name}{'.exe' if windows else ''}"
                for name in TARGETS}
    identities = {name: binary_identity(path, windows) for name, path in binaries.items()}
    write_json(record / "binaries.json", identities)
    tests, dump = (binaries[name] for name in TARGETS)
    failures = []
    for name, exe, args, is_test in (
        ("lr4-exceptional", tests, ["--lr4-exceptional"], True),
        ("h4-warm-dry", tests, ["--h4-warm-dry"], True),
        ("dsp", tests, [], True),
        ("dump-self-check", dump, ["--self-check"], False),
        ("steady", dump, [], False),
        ("transitions", dump, ["--transitions"], False),
    ):
        log = record / f"{name}.txt"
        rc = logged([*route, exe, *args], log, cwd=source, env=env, timeout=600, check=False)
        match = CHECKS.search(log.read_bytes()) if is_test and log.exists() else None
        if match:
            print(f"{label}/{name}: {match[1].decode()} checks, 0 failures", flush=True)
        if rc != 0 or (is_test and match is None):
            failures.append(name)
    if output(["git", "status", "--porcelain=v1"], cwd=source):
        failures.append("source dirtied during execution")
    for name, path in binaries.items():
        if digest(path) != identities[name]["sha256"]:
            failures.append(f"{name} binary changed during execution")
    if failures:
        for path in binaries.values():
            shutil.copy2(path, record / path.name)
        raise RuntimeError(f"{label} failed: {', '.join(failures)}")
    return source


def compare(source, record):
    parser = source / "scripts" / "check-dsp-dump.py"
    comparisons = {}
    for suite in ("steady", "transitions"):
        left, right = (record / label / f"{suite}.txt" for label in SOURCES)
        parsed = logged([sys.executable, parser, "ab", "--suite", suite, "--left", left, "--right", right,
                         "--report", record / f"{suite}-compare.json"], record / f"{suite}-compare.log",
                        check=False)
        exact = left.read_bytes() == right.read_bytes()
        comparisons[suite] = {"raw_stdout_exact": exact, "parsed_status": parsed,
                              "left_sha256": digest(left), "right_sha256": digest(right)}
    write_json(record / "comparison.json", comparisons)
    return all(row["raw_stdout_exact"] and row["parsed_status"] == 0 for row in comparisons.values())


def main():
    root = Path.cwd()
    lane = os.environ["PHASE4_LANE"]
    record = root / "phase4-x86-evidence"
    record.mkdir()
    temp = Path(os.environ["RUNNER_TEMP"]) / f"p4-{os.environ['GITHUB_RUN_ATTEMPT']}"
    temp.mkdir()
    info = {key: os.environ.get(key) for key in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
            "GITHUB_JOB", "RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion")}
    write_json(record / "machine.json", info | {"platform": platform.uname()._asdict(), "lane": lane,
        "source_inputs": SOURCES, "harness_sha256": digest(Path(__file__)), "started_utc": utc(),
        "compiler_cache": "fresh independent builds without a compiler launcher",
        "ROSETTA_ADVERTISE_AVX": "1" if lane == "macos-rosetta-x86-64" else None})
    failures = []
    completed = False
    try:
        route, env = native_route(lane, temp, record)
        sources = {}
        for label, commit_tree in SOURCES.items():
            try:
                sources[label] = collect(label, commit_tree, temp, record / label, route, env)
            except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
                failures.append(f"{label}: {error}")
                print(failures[-1], flush=True)
        if len(sources) == 2 and not compare(sources["candidate"], record):
            failures.append("The exact steady or transition dump comparison failed")
            for label in SOURCES:
                suffix = ".exe" if platform.system() == "Windows" else ""
                path = temp / f"{label}-b" / "AnamorphDspDump_artefacts" / "Release" / f"AnamorphDspDump{suffix}"
                shutil.copy2(path, record / label / path.name)
        completed = True
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        failures.append(str(error))
    finally:
        outcome = "failed" if failures else ("passed" if completed else "incomplete")
        write_json(record / "result.json", {"outcome": outcome,
            "failures": failures, "finished_utc": utc()})
        files = sorted(path for path in record.rglob("*") if path.is_file())
        (record / "SHA256SUMS").write_text("".join(f"{digest(path)}  {path.relative_to(record).as_posix()}\n"
                                                   for path in files), encoding="ascii")
    print(f"{lane}: {'; '.join(failures) if failures else 'all tests and bytewise comparisons passed'}", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
