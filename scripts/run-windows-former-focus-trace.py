"""Build and trace isolated Windows Save release transport schedules."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PIN = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
BASE_PATCH = "66ea2d8f7a411514a59dc128c9f0a06bf7cc3a9ac8a987e976f75b6a543e7a45"
PATCH = Path("cmake/patches/juce-9.0.6-windows-ordered-confirmation.patch")
PREPARE = Path("cmake/PrepareJuceOverlay.cmake")
TRACE = Path("worklogs/save-preset-return/juce-windows-former-focus-trace.patch")
ROUTES = ("wndproc", "hook-same", "hook-filter", "hook-other", "hook-focus")
PHYSICAL_KEYS = ("main", "keypad")


def output(cmd):
    return subprocess.check_output([str(arg) for arg in cmd])


def git(where, *args):
    return output(["git", "-C", where, *args])


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def run_logged(command, cwd, path, timeout):
    command = [str(arg) for arg in command]
    print(subprocess.list2cmdline(command), flush=True)
    with path.open("wb") as handle:
        result = subprocess.run(command, cwd=cwd, stdout=handle, stderr=subprocess.STDOUT,
                                timeout=timeout, check=False)
    if result.returncode or path.name.startswith("replay-"):
        sys.stdout.flush()
        sys.stdout.buffer.write(path.read_bytes())
        sys.stdout.buffer.flush()
    return result.returncode


def prepare_trace(scratch, upstream, evidence):
    source = git(ROOT, "rev-parse", "HEAD").decode("ascii").strip()
    project = scratch / "p"
    vendor = scratch / "v"
    vendor.mkdir()
    hooks = scratch / "hooks"
    hooks.mkdir()
    local_git = ("-c", f"core.hooksPath={hooks}", "-c", "core.autocrlf=false",
                 "-c", "user.name=Windows trace fixture", "-c", "user.email=fixture@example.invalid")
    git(scratch, "clone", "--quiet", "--shared", "--no-checkout", ROOT, project)
    git(project, *local_git, "checkout", "--quiet", "--detach", source)
    if digest(project / PATCH) != BASE_PATCH:
        raise ValueError("Unexpected production Windows patch. Rebind this baseline trace explicitly.")
    if git(upstream, "rev-parse", "HEAD").decode("ascii").strip() != PIN or git(
            upstream, "status", "--porcelain=v1").strip():
        raise ValueError("Expected the clean, original pinned JUCE checkout")

    patches = [(project / PATCH), (project / TRACE)]
    paths = sorted({match.decode("ascii") for patch in patches for match in
                    re.findall(rb"^diff --git a/(modules/[^ \r\n]+) b/", patch.read_bytes(), re.MULTILINE)})
    if not paths:
        raise ValueError("Could not bind the trace patch inputs")
    git(vendor, *local_git, "init", "--quiet", "--object-format=sha1", "--template=")
    tracked = set(git(upstream, "ls-tree", "-r", "--name-only", PIN, "--", *paths).decode("ascii").splitlines())
    for path in tracked:
        dest = vendor / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(git(upstream, "show", f"{PIN}:{path}"))
    git(vendor, *local_git, "add", "--", *sorted(tracked))
    git(vendor, *local_git, "commit", "--quiet", "--no-gpg-sign", "-m", "Record pinned trace input blobs")
    for patch in patches:
        git(vendor, *local_git, "-c", "core.whitespace=cr-at-eol", "apply", "--unidiff-zero", "--whitespace=error", patch)
    added = sorted(set(paths) - tracked)
    if added:
        git(vendor, *local_git, "add", "-N", "--", *added)
    git(vendor, *local_git, "-c", "core.whitespace=cr-at-eol", "diff", "--check")
    (project / PATCH).write_bytes(git(vendor, *local_git, "diff", "--binary", "--no-ext-diff", "--unified=0"))
    effective_patch = digest(project / PATCH)
    marker = f"set(patch_hash {BASE_PATCH})".encode("ascii")
    cmake = project / PREPARE
    content = cmake.read_bytes()
    if content.count(marker) != 1 or effective_patch == BASE_PATCH:
        raise ValueError("Could not bind trace overlay to the preparation checksum")
    cmake.write_bytes(content.replace(marker, f"set(patch_hash {effective_patch})".encode("ascii"), 1))
    git(project, *local_git, "add", "--", PREPARE, PATCH)
    git(project, *local_git, "commit", "--quiet", "--no-gpg-sign", "-m", "Apply disposable Windows release trace instrumentation")
    evidence.joinpath("effective-overlay.diff").write_bytes(git(project, "show", "--format=", "--binary", "HEAD"))
    identity = {"source": source, "variant": git(project, "rev-parse", "HEAD").decode("ascii").strip(),
                "tree": git(project, "rev-parse", "HEAD^{tree}").decode("ascii").strip(),
                "juce": PIN, "production_patch_sha256": BASE_PATCH, "trace_delta_sha256": digest(project / TRACE),
                "trace_overlay_sha256": effective_patch, "platform": platform.platform(),
                "architecture": platform.machine(), "utc": datetime.now(timezone.utc).isoformat()}
    evidence.joinpath("source.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="ascii")
    return project, effective_patch


def execute(upstream, evidence):
    with tempfile.TemporaryDirectory(prefix="w261", dir=os.environ.get("RUNNER_TEMP")) as temp:
        scratch = Path(temp)
        project, effective_patch = prepare_trace(scratch, upstream, evidence)
        build = scratch / "b"
        config = ["cmake", "-S", project, "-B", build, "-A", "x64", "-DANAMORPH_BUILD_TESTS=ON",
                  "-DANAMORPH_BUILD_STANDALONE=OFF", f"-DANAMORPH_JUCE_PATH={upstream}"]
        if run_logged(config, project, evidence / "configure.log", 600):
            raise ValueError("Trace overlay configuration failed")
        directory = "juce-windows-" + hashlib.sha256(f"{PIN}:{effective_patch}".encode("ascii")).hexdigest()
        receipt = build / directory / "juce-src" / "anamorph-effective-juce.txt"
        prepared = receipt.read_text(encoding="ascii").splitlines()
        if len(prepared) != 3 or prepared[:2] != [PIN, effective_patch] or not re.fullmatch(r"[0-9a-f]{64}", prepared[2]):
            raise ValueError("Trace prepared source receipt does not match the diagnostic overlay")
        evidence.joinpath(receipt.name).write_bytes(receipt.read_bytes())
        if run_logged(["cmake", "--build", build, "--config", "Release", "--target", "AnamorphStateTests"],
                      project, evidence / "build.log", 2100):
            raise ValueError("Trace fixture build failed")
        binary = build / "AnamorphStateTests_artefacts" / "Release" / "AnamorphStateTests.exe"
        evidence.joinpath("binary.sha256").write_text(f"{digest(binary)}  {binary.name}\n", encoding="ascii")
        results = {}
        for route in ROUTES:
            for physical_key in PHYSICAL_KEYS:
                case = f"{route}-{physical_key}"
                log = evidence / f"replay-{case}.log"
                command = [binary, "--editor-windows-former-focus-probe", route, physical_key]
                try:
                    exit_code = run_logged(command, project, log, 120)
                    timed_out = False
                except subprocess.TimeoutExpired:
                    exit_code = None
                    timed_out = True
                    print(f"Windows former-focus case timed out: {case}", file=sys.stderr, flush=True)
                marker = f"Windows former-focus trace complete: route={route} key={physical_key}".encode("ascii")
                complete = log.read_bytes().splitlines().count(marker) == 1
                results[case] = {"exit": exit_code, "timed_out": timed_out, "completion_marker": complete,
                                 "utc": datetime.now(timezone.utc).isoformat()}
                evidence.joinpath("outcomes.json").write_text(json.dumps(results, indent=2) + "\n", encoding="ascii")
        if any(result["timed_out"] or result["exit"] != 0 or not result["completion_marker"]
               for result in results.values()):
            raise ValueError("A native Windows trace did not execute its complete owned proof")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--juce", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        parser.error("native x64 Windows execution is required")
    try:
        upstream = args.juce.resolve(strict=True)
        evidence = args.evidence.resolve()
        if any(evidence.is_relative_to(path) for path in (ROOT, upstream)):
            raise ValueError("The evidence directory must be outside the two input repositories")
        evidence.mkdir(parents=True)
        execute(upstream, evidence)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Windows former-focus trace blocked or failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
