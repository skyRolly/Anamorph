#!/usr/bin/env python3
"""Verify the 9.0.7 rebase and the bounded ADR-0085 choice changes.

The supplied clean 9.0.7 JUCE checkout must contain both commit objects. The
negative control deliberately uses the old Windows patch on the new tree.
This source comparison does not replace native execution of any overlay.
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
# Pin only ADR-0085 changes after the exact ADR-0084 rebase, per platform.
# Each value is SHA256(SHA256(rebased bytes) || SHA256(current bytes)),
# using binary digests. Every other file must still match exactly.
CHOICE_CHANGES = {
    "ordered-x11": {
        "juce_KeyPress.h":
            "9853dd07a051af509b057564169f4799440aead310d88f54d55e61bedbdc2166",
        "juce_XWindowSystem_linux.cpp":
            "266f6c9ec06daa2adcfe8930896f4a0fde2edb84ce8fb5301ebdf74e14ccb7e2",
        "juce_XWindowSystem_linux.h":
            "81da9d8ac5a33db8e19ec7a83046e92559134bfadb04cf5989707e34e93806ce",
    },
    "darwin-ordered-confirmation": {
        "juce_KeyPress.h":
            "04857c887de6bd446b8ccbb65bd236d773b3591e08ba6e3a6d516895005239da",
        "juce_DarwinOrderedConfirmation_mac.h":
            "2190e77efa18b988c0de7ee6da14ec4ca4e1413a43e21207019ef5bc22326d51",
        "juce_NSViewComponentPeer_mac.mm":
            "7cc41670c81db1ebc32095426a7d44e7d94616ecd3f9fadca9a0f3be79a375d0",
    },
    "windows-ordered-confirmation": {
        "juce_WindowsConfirmationDispatch_windows.h":
            "834dbb4ca886caba78198c3d120cdf4f9a67cc0c1a82bf5e92e04494103b2ea9",
        "juce_KeyPress.h":
            "99ae639f6a0f9109ea449fe80c60c512abebec3a3d5b60640e858eb2a0087326",
        "juce_Windowing_windows.cpp":
            "bf53dddeb6f608f9cc4a581bf356842b2faee6c67c78d903b9d3ae93411f5010",
        "juce_WindowsOrderedConfirmation_windows.h":
            "d22b17ee9e524adc72bcb98d5d965a0630ba801c5e8b8995846c2aaf1cce47eb",
    },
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
            expected = CHOICE_CHANGES[kind].get(Path(path).name) if check_choice else None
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
        mismatches = compare(juce, kind, patch, check_choice=True)
        if mismatches:
            raise RuntimeError(f"{kind}: unexpected effective source changes: {mismatches}")
        print(f"PASS {kind}: verified upstream delta and ADR-0085 changes")
    stale = ROOT / "cmake" / "patches" / "juce-9.0.6-windows-ordered-confirmation.patch"
    mismatches = compare(juce, "windows-ordered-confirmation", stale)
    if mismatches != [WINDOW]:
        raise RuntimeError(f"stale Windows patch negative control did not fail as expected: {mismatches}")
    print("PASS stale Windows patch negative control: misplaced peer edits detected")


if __name__ == "__main__":
    main()
