#!/usr/bin/env python3
"""Verify the 9.0.7 rebase and the bounded ADR-0085 Windows delta.

The supplied clean 9.0.7 JUCE checkout must contain both commit objects. The
negative control deliberately uses the old Windows patch on the new tree.
This source comparison does not replace native execution of either overlay.
"""

import argparse
import difflib
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OLD = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
NEW = "ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a"
WINDOW = "modules/juce_gui_basics/native/juce_Windowing_windows.cpp"
KINDS = ("ordered-x11", "darwin-ordered-confirmation", "windows-ordered-confirmation")
# ADR-0085 changed four applied Windows files after the exact ADR-0084
# rebase. Pin each pair as SHA256(SHA256(rebased bytes) || SHA256(current
# bytes)), using binary digests. Every other file must still match exactly.
WINDOWS_CHOICE = {
    "juce_WindowsConfirmationDispatch_windows.h":
        "2f229d602b0f7b1cf1f8bc6ae6389a2270974c4ff049597fa1cec6012b43211b",
    "juce_KeyPress.h":
        "99ae639f6a0f9109ea449fe80c60c512abebec3a3d5b60640e858eb2a0087326",
    "juce_Windowing_windows.cpp":
        "e0a9e9d80e1eafb5d5e1974f92df473d848b96b32ca9d396c0cd7cbfc9c271da",
    "juce_WindowsOrderedConfirmation_windows.h":
        "a9f8847d8f98158db099aac3497d37bcc9a1f774b004b018b11ec1cdf7689d68",
}
GIT_ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
GIT_ENV.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_ATTR_NOSYSTEM": "1", "GIT_NO_REPLACE_OBJECTS": "1"})


def command(args, *, cwd=None, check=True):
    return subprocess.run(args, cwd=cwd, env=GIT_ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=check)


def files(patch):
    return sorted(set(m.decode("ascii") for m in re.findall(
        rb"^diff --git a/(\S+) b/\S+", patch.read_bytes(), re.M)))


def compare(juce, kind, new_patch, *, check_choice=False):
    old_patch = ROOT / "cmake" / "patches" / f"juce-9.0.6-{kind}.patch"
    paths = files(old_patch)
    if not paths or paths != files(new_patch):
        raise RuntimeError(f"{kind}: patch file inventories differ")
    with tempfile.TemporaryDirectory(prefix="juce-overlay-rebase-") as temporary:
        dirs = [Path(temporary) / name for name in ("old", "new")]
        for directory in dirs:
            directory.mkdir()
        originals = {}
        for path in paths:
            for revision, directory in zip((OLD, NEW), dirs):
                result = command(["git", "-C", str(juce), "show", f"{revision}:{path}"], check=False)
                originals[revision, path] = result.stdout if result.returncode == 0 else None
                if result.returncode == 0:
                    target = directory / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(result.stdout)
        for directory, patch in zip(dirs, (old_patch, new_patch)):
            result = command(["git", "-c", "core.whitespace=cr-at-eol", "apply",
                              "--unidiff-zero", "--whitespace=error", str(patch)],
                             cwd=directory, check=False)
            if result.returncode:
                raise RuntimeError(f"{kind}: patch application failed: {result.stderr.decode(errors='replace')}")
        mismatches = []
        for path in paths:
            old, new = originals[OLD, path], originals[NEW, path]
            old_applied, new_applied = (directory / path for directory in dirs)
            if (old is None) != (new is None) or not old_applied.is_file() or not new_applied.is_file():
                mismatches.append(path)
                continue
            if old != new:
                # Apply the context-bearing upstream change to the old patched
                # source, then require the exact new patched source bytes.
                change = b"".join(difflib.diff_bytes(
                    difflib.unified_diff, old.splitlines(keepends=True), new.splitlines(keepends=True),
                    fromfile=("a/" + path).encode(), tofile=("b/" + path).encode(), n=3))
                upstream_patch = Path(temporary) / "upstream.patch"
                upstream_patch.write_bytes(change)
                result = command(["git", "-c", "core.whitespace=cr-at-eol", "apply",
                                  "--whitespace=error", str(upstream_patch)], cwd=dirs[0], check=False)
                if result.returncode:
                    raise RuntimeError(f"{kind}: upstream delta failed for {path}: {result.stderr!r}")
            before, after = old_applied.read_bytes(), new_applied.read_bytes()
            expected = WINDOWS_CHOICE.get(Path(path).name) if check_choice else None
            if expected is not None:
                pair = hashlib.sha256(before).digest() + hashlib.sha256(after).digest()
                same = hashlib.sha256(pair).hexdigest() == expected
            else:
                same = before == after
            if not same:
                mismatches.append(path)
        return mismatches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("juce", type=Path, help="9.0.7 checkout containing both pinned commits")
    args = parser.parse_args()
    juce = args.juce.resolve(strict=True)
    head = command(["git", "-C", str(juce), "rev-parse", "HEAD"]).stdout.decode().strip()
    if head != NEW:
        raise RuntimeError("JUCE checkout HEAD must be the 9.0.7 pinned commit")
    for revision in (OLD, NEW):
        command(["git", "-C", str(juce), "cat-file", "-e", revision + "^{commit}"])
    for kind in KINDS:
        patch = ROOT / "cmake" / "patches" / f"juce-9.0.7-{kind}.patch"
        check_choice = kind == "windows-ordered-confirmation"
        mismatches = compare(juce, kind, patch, check_choice=check_choice)
        if mismatches:
            raise RuntimeError(f"{kind}: unexpected effective source changes: {mismatches}")
        print(f"PASS {kind}: verified upstream delta" + (" and ADR-0085 changes" if check_choice else ""))
    stale = ROOT / "cmake" / "patches" / "juce-9.0.6-windows-ordered-confirmation.patch"
    mismatches = compare(juce, "windows-ordered-confirmation", stale)
    if mismatches != [WINDOW]:
        raise RuntimeError(f"stale Windows patch negative control did not fail as expected: {mismatches}")
    print("PASS stale Windows patch negative control: misplaced peer edits detected")


if __name__ == "__main__":
    main()
