#!/usr/bin/env python3
"""Check that 9.0.7 overlays preserve the 9.0.6 overlay plus upstream edits.

The supplied clean 9.0.7 JUCE checkout must contain both commit objects. The
negative control deliberately uses the old Windows patch on the new tree.
This source comparison does not replace native execution of either overlay.
"""

import argparse
import difflib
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
GIT_ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
GIT_ENV.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_ATTR_NOSYSTEM": "1", "GIT_NO_REPLACE_OBJECTS": "1"})


def command(args, *, cwd=None, check=True):
    return subprocess.run(args, cwd=cwd, env=GIT_ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=check)


def files(patch):
    return sorted(set(m.decode("ascii") for m in re.findall(
        rb"^diff --git a/(\S+) b/\S+", patch.read_bytes(), re.M)))


def compare(juce, kind, new_patch):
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
            if old is None and new is None:
                same = old_applied.is_file() and new_applied.is_file() and old_applied.read_bytes() == new_applied.read_bytes()
            elif old is None or new is None or not old_applied.is_file() or not new_applied.is_file():
                same = False
            elif old == new:
                same = old_applied.read_bytes() == new_applied.read_bytes()
            else:
                # Apply the context-bearing upstream change to the old patched
                # source, then require the exact new patched source bytes.
                change = b"".join(difflib.diff_bytes(
                    difflib.unified_diff, old.splitlines(keepends=True), new.splitlines(keepends=True),
                    fromfile=("a/" + path).encode(), tofile=("b/" + path).encode(), n=3))
                upstream_patch = Path(temporary) / "upstream.patch"
                upstream_patch.write_bytes(change)
                result = command(["git", "-c", "core.whitespace=cr-at-eol", "apply",
                                  "--whitespace=error", str(upstream_patch)], cwd=dirs[0], check=False)
                same = result.returncode == 0 and old_applied.read_bytes() == new_applied.read_bytes()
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
        mismatches = compare(juce, kind, patch)
        if mismatches:
            raise RuntimeError(f"{kind}: patched source differs from the upstream delta: {mismatches}")
        print(f"PASS {kind}: patched source preserves the upstream delta")
    stale = ROOT / "cmake" / "patches" / "juce-9.0.6-windows-ordered-confirmation.patch"
    mismatches = compare(juce, "windows-ordered-confirmation", stale)
    if mismatches != [WINDOW]:
        raise RuntimeError(f"stale Windows patch negative control did not fail as expected: {mismatches}")
    print("PASS stale Windows patch negative control: misplaced peer edits detected")


if __name__ == "__main__":
    main()
