#!/usr/bin/env python3
"""Build probes against immutable git blobs or freshly built Release objects."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "07169286357dee133e6e313cc4af9278047341fd"
JUCE = "d60b7a78030661574a615b586d9325ba7a7fa7dd"
HISTORY = {
    "original": "011f6089",
    "v02": "6d36ae1e",
    "pre-recurrence": "7ec381b0^",
    "recurrence": "7ec381b0",
    "head": BASE,
}


def run(args, **kwargs):
    return subprocess.check_output(args, text=True, **kwargs).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_leaf(work, compiler):
    identity = {}
    for label, revision in HISTORY.items():
        sha = run(["git", "rev-parse", revision], cwd=ROOT)
        source = work / ("leaf-" + label)
        source.mkdir(parents=True, exist_ok=True)
        for name in ("ChorusEngine.cpp", "ChorusEngine.h"):
            blob = subprocess.check_output(["git", "show", f"{sha}:src/dsp/{name}"], cwd=ROOT)
            (source / name).write_bytes(blob)
        binary = work / ("probe-" + label)
        command = [compiler, "-O3", "-DNDEBUG", "-std=c++23", "-march=haswell",
                   "-ffp-contract=off", "-I", str(source)]
        if label != "head":
            command.append("-DCHORUS_HISTORICAL")
        command += [str(HERE / "probe.cpp"), str(source / "ChorusEngine.cpp"), "-o", str(binary)]
        subprocess.run(command, check=True)
        identity[label] = {
            "commit": sha,
            "sources": {f.name: digest(f) for f in source.iterdir()},
            "argv": command, "binary_sha256": digest(binary),
        }
    return {"compiler": run([compiler, "--version"]), "builds": identity}


def build_full(work, build, juce):
    sha = run(["git", "rev-parse", "HEAD"], cwd=juce)
    if sha != JUCE or run(["git", "status", "--porcelain"], cwd=juce):
        raise ValueError("The full probe requires a clean JUCE checkout at the pinned SHA")
    baseline = work / "baseline"
    changed = [
        name for name in run(["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT).splitlines()
        if name.startswith(("src/", "tests/", "cmake/")) or name == "CMakeLists.txt"
        if not (baseline / name).is_file()
        or subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        != (baseline / name).read_bytes()
    ]
    if changed:
        raise ValueError(f"Source mismatch in baseline checkout: {changed}")
    # The caller builds AnamorphStateTests in this dedicated archive build.
    # Confirm Ninja reports all inputs current before reusing its exact objects.
    subprocess.run(["ninja", "-C", str(build), "AnamorphStateTests"], check=True)
    lines = run(["ninja", "-C", str(build), "-t", "commands", "AnamorphStateTests"]).splitlines()
    source = str(baseline / "tests/state_tests.cpp")
    compile_args = next(shlex.split(line) for line in lines if line.endswith(" -c " + source))
    object_name = compile_args[compile_args.index("-o") + 1]
    probe_object = work / "full-probe.o"
    for flag, value in (("-o", probe_object), ("-c", HERE / "probe.cpp"),
                        ("-MF", work / "full-probe.d"), ("-MT", probe_object)):
        if flag in compile_args:
            compile_args[compile_args.index(flag) + 1] = str(value)
    compile_args += ["-DCHORUS_FULL_PROBE"]
    subprocess.run(compile_args, cwd=build, check=True)
    link_args = next(shlex.split(line) for line in lines
                     if " -o AnamorphStateTests_artefacts/Release/AnamorphStateTests " in line)
    if link_args[:2] != [":", "&&"] or link_args[-2:] != ["&&", ":"]:
        raise ValueError("Unexpected Ninja link command")
    link_args = [str(probe_object) if token == object_name else token for token in link_args[2:-2]
                 if not token.startswith("-Wl,--dependency-file")]
    binary = work / "probe-full"
    link_args[link_args.index("-o") + 1] = str(binary)
    subprocess.run(link_args, cwd=build, check=True)
    return {
        "commit": BASE, "juce": sha, "compiler": run([compile_args[0], "--version"], cwd=build),
        "compile": compile_args, "link": link_args,
        "link_objects_sha256": {
            token: digest(build / token) for token in link_args if token.endswith(".o")
        },
        "binary_sha256": digest(binary),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--compiler", default="c++")
    parser.add_argument("--build", type=Path)
    parser.add_argument("--juce", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if args.build:
        if not args.juce:
            parser.error("--build requires --juce")
        identity = build_full(work, args.build.resolve(), args.juce.resolve())
        name = "full-identity.json"
    else:
        identity = build_leaf(work, args.compiler)
        name = "leaf-identity.json"
    identity["probe_sha256"] = digest(HERE / "probe.cpp")
    (work / name).write_text(json.dumps(identity, indent=2) + "\n")


if __name__ == "__main__":
    main()
