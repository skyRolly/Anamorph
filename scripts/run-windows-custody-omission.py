"""Build one disposable Windows editor comparison and check its intended assertion."""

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
PATCH = Path("cmake/patches/juce-9.0.6-windows-ordered-confirmation.patch")
PREPARE = Path("cmake/PrepareJuceOverlay.cmake")
NATIVE = "modules/juce_gui_basics/native"
WINDOW = f"{NATIVE}/juce_Windowing_windows.cpp"
ORDER = f"{NATIVE}/juce_WindowsOrderedConfirmation_windows.h"
TAKE = b"            const auto original = detail::ScopedWindowsConfirmationDispatch::take (h, message, wParam, lParam);\r\n"
RAW_RELEASE = b"""            auto original = detail::ScopedWindowsConfirmationDispatch::take (h, message, wParam, lParam);
            if (! original && wParam == VK_RETURN && (message == WM_KEYUP || message == WM_SYSKEYUP))
            {
                const auto late = GetTickCount64();
                MSG replay {};
                replay.hwnd = h;
                replay.message = message;
                replay.wParam = wParam;
                replay.lParam = lParam;
                replay.time = static_cast<DWORD> (late);
                original = detail::WindowsConfirmationMessage { replay, late };
            }
""".replace(b"\n", b"\r\n")
MODES = {
    "duplicate-release": (
        WINDOW, TAKE, RAW_RELEASE, "hook-same", "deferred-forward same-peer=1",
        "unbound deferred release preserved the newer physical hold",
    ),
    "stale-first-release": (
        ORDER, b"            if (stamp <= boundary)\n", b"            if (stamp == 0)\n",
        "hook-filter", "filtered-first-removal", "stale first-removed release preserved the newer physical hold",
    ),
    "previous-down-required": (
        WINDOW, b"physicalBit (bits, down, true)", b"physicalBit (bits, down)",
        "hook-other", "matching-release prev-down=0", "genuine matching release retired the remaining physical hold",
    ),
}


def output(command):
    return subprocess.check_output([str(part) for part in command])


def git(where, *parts):
    return output(["git", "-C", where, *parts])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, project, log, timeout):
    command = [str(part) for part in command]
    print(subprocess.list2cmdline(command), flush=True)
    with log.open("wb") as handle:
        completed = subprocess.run(command, cwd=project, timeout=timeout, check=False,
                                   stdout=handle, stderr=subprocess.STDOUT)
    if completed.returncode or log.name.startswith("replay"):
        sys.stdout.buffer.write(log.read_bytes())
        sys.stdout.buffer.flush()
    return completed.returncode


def prepare(scratch, upstream, mode, evidence):
    source = git(ROOT, "rev-parse", "HEAD").decode("ascii").strip()
    project, vendor, hooks = (scratch / name for name in ("p", "v", "hooks"))
    vendor.mkdir()
    hooks.mkdir()
    opts = ("-c", f"core.hooksPath={hooks}", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
            "-c", "user.name=Windows custody comparison", "-c", "user.email=fixture@example.invalid")
    git(scratch, "clone", "--quiet", "--shared", "--no-checkout", ROOT, project)
    git(project, *opts, "checkout", "--quiet", "--detach", source)
    if git(upstream, "rev-parse", "HEAD").decode("ascii").strip() != PIN or git(
            upstream, "status", "--porcelain=v1").strip():
        raise ValueError("Use the clean pinned JUCE Git checkout")

    original = digest(project / PATCH)
    patch = (project / PATCH).read_bytes()
    paths = sorted({match.decode("ascii") for match in re.findall(rb"^diff --git a/(modules/[^ \r\n]+) b/", patch, re.M)})
    tracked = git(upstream, "ls-tree", "-r", "--name-only", PIN, "--", *paths).decode("ascii").splitlines()
    git(vendor, *opts, "init", "--quiet", "--object-format=sha1", "--template=")
    for path in tracked:
        target = vendor / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(upstream, "show", f"{PIN}:{path}"))
    git(vendor, *opts, "add", "--", *tracked)
    git(vendor, *opts, "commit", "--quiet", "--no-gpg-sign", "-m", "Record exact pinned JUCE patch inputs")
    git(vendor, *opts, "-c", "core.whitespace=cr-at-eol", "apply", "--unidiff-zero", "--whitespace=error", project / PATCH)

    path, before, after, _, _, _ = MODES[mode]
    target = vendor / path
    content = target.read_bytes()
    if content.count(before) != 1:
        raise ValueError(f"{mode} did not find one exact source anchor")
    target.write_bytes(content.replace(before, after))
    added = sorted(set(paths) - set(tracked))
    if added:
        git(vendor, *opts, "add", "-N", "--", *added)
    git(vendor, *opts, "-c", "core.whitespace=cr-at-eol", "diff", "--check")
    (project / PATCH).write_bytes(git(vendor, *opts, "diff", "--binary", "--no-ext-diff", "--unified=0"))
    overlay = digest(project / PATCH)
    recipe = project / PREPARE
    expected = f"set(patch_hash {original})".encode("ascii")
    recipe_bytes = recipe.read_bytes()
    if recipe_bytes.count(expected) != 1 or original == overlay:
        raise ValueError("Comparison overlay must have a new independently prepared identity")
    recipe.write_bytes(recipe_bytes.replace(expected, f"set(patch_hash {overlay})".encode("ascii")))
    git(project, *opts, "add", "--", PATCH, PREPARE)
    git(project, *opts, "commit", "--quiet", "--no-gpg-sign", "-m", f"Apply disposable custody control {mode}")
    identity = {"patched_source": git(project, "show", "-s", "--format=%H %T %P").decode("ascii").strip(),
                "candidate": source, "pin": PIN, "original_overlay": original, "overlay": overlay, "mode": mode}
    (evidence / "source.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="ascii")
    (evidence / "comparison.diff").write_bytes(git(project, "show", "--format=", "--binary", "HEAD"))
    return project, overlay


def verify(log, code, route, key, actual_premise, assertion):
    flags = " flags=0x1" if route == "hook-filter" else ""
    premise = f"Windows custody premise: {actual_premise} alias={key}{flags}".encode("ascii")
    failure = re.findall(rb"^Windows custody trace failed: route=([^ ]+) key=([^ ]+) check=\d+: ([^\r\n]+)\r?$",
                         log, re.MULTILINE)
    expected = [(route.encode("ascii"), key.encode("ascii"), assertion.encode("ascii"))]
    if (code != 1 or b"Windows custody cleanup blocked:" in log
            or premise not in log.splitlines() or failure != expected):
        raise ValueError(f"Expected the reached native {key} case to fail only {assertion!r}; exit {code}, {failure!r}")


def execute(scratch, upstream, mode, evidence):
    project, overlay = prepare(scratch, upstream, mode, evidence)
    build = scratch / "b"
    if run(["cmake", "-S", project, "-B", build, "-A", "x64", "-DANAMORPH_BUILD_TESTS=ON",
            "-DANAMORPH_BUILD_STANDALONE=OFF", f"-DANAMORPH_JUCE_PATH={upstream}"],
           project, evidence / "configure.log", 600):
        raise ValueError("Comparison configure failed")
    suffix = hashlib.sha256(f"{PIN}:{overlay}".encode("ascii")).hexdigest()
    receipt = build / f"juce-windows-{suffix}" / "juce-src/anamorph-effective-juce.txt"
    identity = receipt.read_text(encoding="ascii").splitlines()
    if len(identity) != 3 or identity[:2] != [PIN, overlay] or not re.fullmatch(r"[0-9a-f]{64}", identity[2]):
        raise ValueError("The verified source receipt does not identify this comparison")
    (evidence / receipt.name).write_bytes(receipt.read_bytes())
    if run(["cmake", "--build", build, "--config", "Release", "--target", "AnamorphStateTests"],
           project, evidence / "build.log", 2100):
        raise ValueError("Comparison build failed")
    binary = build / "AnamorphStateTests_artefacts/Release/AnamorphStateTests.exe"
    binary_receipt = {"sha256": digest(binary), "utc": datetime.now(timezone.utc).isoformat(),
                      "platform": platform.platform(), "architecture": platform.machine()}
    (evidence / "binary.json").write_text(json.dumps(binary_receipt, indent=2) + "\n", encoding="ascii")

    _, _, _, route, premise, assertion = MODES[mode]
    failures = []
    outcomes = {}
    for key in ("main", "keypad"):
        log = evidence / f"replay-{key}.log"
        code = run([binary, "--editor-windows-custody-probe", route, key], project, log, 120)
        outcomes[key] = code
        (evidence / "outcomes.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="ascii")
        content = log.read_bytes()
        if code not in (0, 1, 2, 77) or b"Windows custody cleanup blocked:" in content:
            raise ValueError(f"Stopped native comparison after {key} because input cleanup is unproved")
        try:
            verify(content, code, route, key, premise, assertion)
        except ValueError as error:
            failures.append(str(error))
    if failures:
        raise ValueError("\n".join(failures))
    print(f"Both native {mode} comparisons reached the intended assertion: {assertion}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--juce", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=MODES)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        parser.error("native x64 Windows is required")
    try:
        upstream = args.juce.resolve(strict=True)
        evidence = args.evidence.resolve()
        if any(evidence.is_relative_to(path) for path in (ROOT, upstream)):
            raise ValueError("Store comparison evidence outside the input checkouts")
        evidence.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix="wsc", dir=os.environ.get("RUNNER_TEMP")) as directory:
            execute(Path(directory), upstream, args.mode, evidence)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Blocked or failed native custody comparison: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
