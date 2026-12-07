#!/usr/bin/env python3
"""Exercise the real Linux preparation function in disposable build directories."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
PREPARE = ROOT / "cmake" / "PrepareJuceX11.cmake"
PATCH = PREPARE.parent / "patches" / "juce-9.0.6-ordered-x11.patch"
PIN = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
RECEIPT = "anamorph-effective-juce.txt"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--cmake", default="cmake")
    args = parser.parse_args()
    upstream = args.upstream.resolve()
    with tempfile.TemporaryDirectory(prefix="anamorph-juce-integrity-") as tmp:
        root = Path(tmp)
        build = root / "build"
        build.mkdir()
        driver = root / "check.cmake"
        driver.write_text("""cmake_minimum_required(VERSION 3.22)
set(CMAKE_SYSTEM_NAME Linux)
include("${PREPARATION}")
anamorph_prepare_juce_x11("${UPSTREAM}" "${CMAKE_BINARY_DIR}/legacy" source binary)
file(WRITE "${CMAKE_BINARY_DIR}/selected.txt" "${source}\n${binary}\n")
""")

        def prepare(description, *, source=upstream, implementation=PREPARE, directory=build, env=None, fail=None):
            run = subprocess.run(
                [args.cmake, f"-DPREPARATION={implementation}", f"-DUPSTREAM={source}", "-P", str(driver)],
                cwd=directory, env=env, capture_output=True, text=True, timeout=90,
            )
            output = run.stdout + run.stderr
            if fail:
                assert run.returncode and fail in output, output
            else:
                assert run.returncode == 0, output
            print(f"{description}: {'rejected' if fail else 'accepted'}", flush=True)
            if fail is None:
                return [Path(line) for line in (directory / "selected.txt").read_text().splitlines()]

        effective, binary = prepare("fresh pinned")
        assert effective.name == "juce-src" and binary == effective.with_name("juce-build")
        receipt = (effective / RECEIPT).read_bytes()
        pin, patch, inventory = receipt.decode().splitlines()
        assert pin == PIN and patch == sha256(PATCH.read_bytes()).hexdigest() and len(inventory) == 64
        assert prepare("unchanged pinned") == [effective, binary]
        sha256_build = root / "sha256-default"
        sha256_build.mkdir()
        sha256_env = {**os.environ, "GIT_DEFAULT_HASH": "sha256"}
        sha256_source, sha256_binary = prepare("fresh pinned with SHA-256 Git default",
                                                directory=sha256_build, env=sha256_env)
        assert sha256_source.name == "juce-src" and sha256_binary == sha256_source.with_name("juce-build")
        assert (sha256_source / RECEIPT).read_bytes() == receipt
        assert prepare("unchanged pinned with SHA-256 Git default", directory=sha256_build,
                       env=sha256_env) == [sha256_source, sha256_binary]
        rejection = "effective JUCE source integrity mismatch"
        for name in (
            "modules/juce_gui_basics/keyboard/juce_KeyPress.h",
            "modules/juce_core/juce_core.h",
            "CMakeLists.txt",
            RECEIPT,
        ):
            path = effective / name
            original = path.read_bytes()
            changed = bytes([original[0] ^ 1]) + original[1:]
            path.write_bytes(changed)
            prepare(f"equal-size content change in {name}", fail=rejection)
            assert path.read_bytes() == changed
            path.write_bytes(original)

        path = effective / "CMakeLists.txt"
        original = path.read_bytes()
        path.unlink()
        prepare("missing expected file", fail=rejection)
        assert not path.exists()
        path.symlink_to(effective / "modules/juce_core/juce_core.h")
        prepare("symlink in place of a regular file", fail=rejection)
        assert path.is_symlink()
        path.unlink()
        path.write_bytes(original)
        extra = effective / ".unexpected"
        extra.write_text("extra")
        prepare("unexpected hidden file", fail=rejection)
        assert extra.read_text() == "extra"
        extra.unlink()
        extra.mkdir()
        prepare("unexpected empty directory", fail=rejection)
        assert extra.is_dir()
        extra.rmdir()
        assert prepare("restored valid source") == [effective, binary]
        assert (effective / RECEIPT).read_bytes() == receipt

        clone = root / "comparison"
        subprocess.run(["git", "clone", "--shared", "--quiet", str(upstream), str(clone)], check=True)
        attributes = clone / ".git" / "info" / "attributes"
        attributes.parent.mkdir(parents=True, exist_ok=True)
        excluded = "modules/juce_core/juce_core.h"
        attributes.write_text(f"{excluded} export-ignore\n")
        clean = subprocess.check_output(["git", "-C", str(clone), "status", "--porcelain"])
        assert not clean
        separate_build = root / "archive-attributes"
        separate_build.mkdir()
        alternate_effective, _ = prepare("fresh source with checkout-local export attributes",
                                         source=clone, directory=separate_build)
        assert (alternate_effective / excluded).is_file(), "checkout-local export attributes removed a pinned file"
        assert (alternate_effective / RECEIPT).read_bytes() == receipt
        assert prepare("revalidate source with checkout-local export attributes", source=clone,
                       directory=separate_build)[0] == alternate_effective
        attributes.unlink()
        subtree = clone / "CMakeLists.txt"
        with subtree.open("ab") as f:
            f.write(b"\n# Explicit comparison change\n")
        prepare("dirty pinned upstream", source=clone, fail="must be clean")
        subprocess.run(["git", "-C", str(clone), "-c", "user.email=integrity@example.invalid",
                        "-c", "user.name=Integrity fixture", "commit", "-qam", "Use explicit comparison"],
                       check=True)
        assert prepare("clean alternative revision", source=clone) == [clone, build / "legacy"]

        alternative = root / "test-amendment"
        (alternative / "patches").mkdir(parents=True)
        original_patch = PATCH.read_bytes()
        needle = b"a split legacy repeat's release before a later dispatch."
        assert original_patch.count(needle) == 1
        new_patch = original_patch.replace(needle, b"a split repeat release before a later dispatch.")
        (alternative / "patches" / PATCH.name).write_bytes(new_patch)
        new_hash = sha256(new_patch).hexdigest()
        amended = alternative / PREPARE.name
        amended.write_text(PREPARE.read_text().replace(patch, new_hash))
        other_source, other_binary = prepare("distinct patch identity", implementation=amended)
        assert other_source != effective and other_binary != binary
        assert (effective / RECEIPT).read_bytes() == receipt
        assert (other_source / RECEIPT).read_text().splitlines()[1] == new_hash
        print(f"upstream={pin} patch={patch} inventory={inventory}")


if __name__ == "__main__":
    main()
