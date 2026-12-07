#!/usr/bin/env python3
"""Exercise the real Linux preparation function in disposable build directories."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
PREPARE = ROOT / "cmake" / "PrepareJuceX11.cmake"
ISOLATE_GIT = PREPARE.with_name("IsolateJuceGit.cmake")
PATCH = PREPARE.parent / "patches" / "juce-9.0.6-ordered-x11.patch"
PIN = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
RECEIPT = "anamorph-effective-juce.txt"
MARKER = Path("modules/juce_gui_basics/native/juce_X11OrderedConfirmation_linux.h")
INVENTORY = "60cef0112a59706f3115622fde54abd96aa29eb0559bdedcd7b5d3e604604b75"
GIT_ROUTING = {
    "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_INDEX_FILE",
    "GIT_PREFIX", "GIT_CEILING_DIRECTORIES", "GIT_NAMESPACE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_REPLACE_REF_BASE", "GIT_NO_REPLACE_OBJECTS", "GIT_ATTR_SOURCE", "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_effective(paths, patch_hash, inventory_hash):
    effective, binary = paths
    check(effective.name == "juce-src" and binary == effective.with_name("juce-build"),
          f"Inconsistent source and binary identity: {paths}")
    check((effective / MARKER).is_file(), f"The ordered X11 patch is absent from {effective}")
    receipt = (effective / RECEIPT).read_bytes()
    check(receipt.decode().splitlines() == [PIN, patch_hash, inventory_hash],
          f"Unexpected receipt at {effective}: {receipt!r}")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--cmake", default="cmake")
    args = parser.parse_args()
    upstream = args.upstream.resolve()
    git = shutil.which("git")
    check(git is not None, "The integrity fixture requires Git.")
    cmake = shutil.which(args.cmake)
    check(cmake is not None, f"Cannot find the CMake executable: {args.cmake}")
    cmake = str(Path(cmake).resolve())
    clean_env = {key: value for key, value in os.environ.items() if key not in GIT_ROUTING}
    clean_env["TZ"] = "UTC"
    with tempfile.TemporaryDirectory(prefix="anamorph-juce-integrity-") as tmp:
        root = Path(tmp)
        project = root / "enclosing-project"
        subprocess.run([git, "init", "--quiet", str(project)], check=True, env=clean_env)
        check((project / ".git").is_dir(), "The enclosing Git fixture was not created.")
        build = project / "build"
        driver = root / "check.cmake"
        driver.write_text("""cmake_minimum_required(VERSION 3.22)
set(CMAKE_SYSTEM_NAME Linux)
include("${PREPARATION}")
anamorph_prepare_juce_x11("${UPSTREAM}" "${CMAKE_BINARY_DIR}/legacy" source binary)
file(WRITE "${CMAKE_BINARY_DIR}/selected.txt" "${source}\n${binary}\n")
""")

        def prepare(description, *, source=upstream, implementation=PREPARE, directory=build,
                    env=None, definitions=(), fail=None):
            directory.mkdir(exist_ok=True)
            selected = directory / "selected.txt"
            selected.unlink(missing_ok=True)
            run = subprocess.run(
                [cmake, f"-DPREPARATION={implementation}", f"-DUPSTREAM={source}",
                 *definitions, "-P", str(driver)],
                cwd=directory, env=clean_env if env is None else env, capture_output=True, text=True, timeout=90,
            )
            output = run.stdout + run.stderr
            if fail is not None:
                diagnostic = " ".join(output.split())
                check(run.returncode != 0 and fail in diagnostic and not selected.exists(),
                      f"{description}: expected a fatal error containing {fail!r}\n{output}")
                print(f"{description}: rejected", flush=True)
                return None

            check(run.returncode == 0 and selected.is_file(), f"{description}: {output}")
            paths = [Path(line) for line in selected.read_text().splitlines()]
            check(len(paths) == 2, f"{description}: incomplete selection {paths}")
            print(f"{description}: accepted", flush=True)
            return paths

        patch = sha256(PATCH.read_bytes()).hexdigest()
        selected = prepare("fresh pinned")
        effective, binary = selected
        receipt = check_effective(selected, patch, INVENTORY)
        repeated = prepare("unchanged pinned")
        check(repeated == selected, "Repeated preparation changed the effective paths.")
        check_effective(repeated, patch, INVENTORY)

        sha256_build = project / "sha256-default"
        sha256_env = {**clean_env, "GIT_DEFAULT_HASH": "sha256"}
        sha256_paths = prepare("fresh pinned with SHA-256 Git default",
                               directory=sha256_build, env=sha256_env)
        check_effective(sha256_paths, patch, INVENTORY)
        repeated = prepare("unchanged pinned with SHA-256 Git default",
                           directory=sha256_build, env=sha256_env)
        check(repeated == sha256_paths, "The SHA-256 Git default changed the effective paths.")
        check_effective(repeated, patch, INVENTORY)
        shutil.rmtree(sha256_build)

        rejection = "effective JUCE source integrity mismatch"
        for label, basename in (("bracketed build path", "build[linux]"),
                                ("colon-containing build path", "build:linux")):
            special_build = project / basename
            special_paths = prepare(f"fresh {label}", directory=special_build)
            check_effective(special_paths, patch, INVENTORY)
            repeated = prepare(f"unchanged {label}", directory=special_build)
            check(repeated == special_paths, f"Repeated preparation changed paths under {basename}.")
            check_effective(repeated, patch, INVENTORY)
            extra = special_paths[0] / ".unexpected-empty-directory"
            extra.mkdir()
            prepare(f"unexpected empty directory under {label}", directory=special_build, fail=rejection)
            check(extra.is_dir(), f"Integrity check changed the unexpected directory under {basename}.")
            shutil.rmtree(special_build)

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
            check(path.read_bytes() == changed, f"Integrity check rewrote {name}.")
            path.write_bytes(original)

        path = effective / "CMakeLists.txt"
        original = path.read_bytes()
        path.unlink()
        prepare("missing expected file", fail=rejection)
        check(not path.exists(), "Integrity check silently restored a missing file.")
        path.symlink_to(effective / "modules/juce_core/juce_core.h")
        prepare("symlink in place of a regular file", fail=rejection)
        check(path.is_symlink(), "Integrity check changed the unexpected symlink.")
        path.unlink()
        path.write_bytes(original)
        extra = effective / ".unexpected"
        extra.write_text("extra")
        prepare("unexpected hidden file", fail=rejection)
        check(extra.read_text() == "extra", "Integrity check rewrote the unexpected file.")
        extra.unlink()
        extra.mkdir()
        prepare("unexpected empty directory", fail=rejection)
        check(extra.is_dir(), "Integrity check removed the unexpected directory.")
        extra.rmdir()
        restored = prepare("restored valid source")
        check(restored == selected, "Restoring valid source changed the effective paths.")
        check_effective(restored, patch, INVENTORY)

        shim = root / "git-identity-probe"
        shim.write_text(f"""#!{sys.executable}
import os
from pathlib import Path
import sys
import time

real = {git!r}
arguments = sys.argv[1:]
mode = os.environ.get("ANAMORPH_TEST_GIT_IDENTITY")
if mode and arguments[-3:] == ["rev-parse", "--show-toplevel", "HEAD"]:
    if mode == "failure":
        sys.exit(73)
    if mode == "timeout":
        time.sleep(30)
    print(arguments[1])
    if mode == "invalid":
        print("invalid-object-id")
    sys.exit(0)
if "apply" in arguments and "ANAMORPH_TEST_SWAP_PATCH" in os.environ:
    Path(os.environ["ANAMORPH_TEST_SWAP_PATCH"]).write_bytes(
        Path(os.environ["ANAMORPH_TEST_REPLACEMENT_PATCH"]).read_bytes())
os.execv(real, [real, *arguments])
""")
        shim.chmod(0o700)
        for mode, expected in (
            ("failure", "JUCE checkout identity query failed"),
            ("timeout", "JUCE checkout identity query timed out"),
            ("incomplete", "incomplete JUCE checkout identity"),
            ("invalid", "invalid JUCE checkout identity"),
        ):
            env = {**clean_env, "ANAMORPH_TEST_GIT_IDENTITY": mode}
            prepare(f"{mode} Git identity", directory=project / f"identity-{mode}",
                    env=env, definitions=(f"-DGIT_EXECUTABLE={shim}",), fail=expected)
        git_disabled = ("-DCMAKE_DISABLE_FIND_PACKAGE_Git=TRUE",)
        prepare("Git unavailable for pinned checkout", directory=project / "no-git",
                definitions=git_disabled, fail="Git is required to verify the JUCE checkout")
        archive = root / "non-git-comparison"
        archive.mkdir()
        (archive / "CMakeLists.txt").write_text("# Explicit archive comparison fixture\n")
        unpatched = prepare("explicit non-Git comparison without Git", source=archive, definitions=git_disabled)
        check(unpatched == [archive, build / "legacy"], "The archive comparison did not keep its input paths.")

        subprocess.run([git, "-C", str(project), "-c", "user.email=integrity@example.invalid",
                        "-c", "user.name=Integrity fixture", "commit", "--allow-empty", "-qm", "Caller fixture"],
                       check=True, env=clean_env)
        linked = root / "linked-caller"
        subprocess.run([git, "-C", str(project), "worktree", "add", "--detach", "--quiet", str(linked), "HEAD"],
                       check=True, env=clean_env)
        caller_git_dir = subprocess.check_output([git, "-C", str(linked), "rev-parse", "--absolute-git-dir"],
                                                env=clean_env, text=True).strip()
        caller_env = {**clean_env, "GIT_DIR": caller_git_dir}
        inherited = prepare("pinned source under an inherited worktree GIT_DIR", env=caller_env)
        check(inherited == selected, "The caller's Git identity selected different JUCE paths.")
        check_effective(inherited, patch, INVENTORY)
        verify = subprocess.run(
            [cmake, f"-Djuce_SOURCE_DIR={upstream}", f"-DANAMORPH_JUCE_TAG={PIN}",
             "-P", str(PREPARE.with_name("VerifyJuceSource.cmake"))],
            cwd=build, env=caller_env, capture_output=True, text=True, timeout=30,
        )
        check(verify.returncode == 0 and f"verified JUCE source HEAD {PIN}" in verify.stdout,
              f"Inherited Git settings reached the FetchContent provenance gate:\n{verify.stdout}{verify.stderr}")
        print("FetchContent provenance under an inherited worktree GIT_DIR: accepted", flush=True)

        clone = root / "comparison"
        subprocess.run([git, "clone", "--shared", "--quiet", str(upstream), str(clone)], check=True, env=clean_env)
        attributes = clone / ".git" / "info" / "attributes"
        attributes.parent.mkdir(parents=True, exist_ok=True)
        excluded = "modules/juce_core/juce_core.h"
        attributes.write_text(f"{excluded} export-ignore\n")
        clean = subprocess.check_output([git, "-C", str(clone), "status", "--porcelain"], env=clean_env)
        check(not clean, f"The pinned comparison checkout is not clean: {clean!r}")
        separate_build = project / "archive-attributes"
        alternate = prepare("fresh source with checkout-local export attributes",
                            source=clone, directory=separate_build)
        check((alternate[0] / excluded).is_file(), "Checkout-local export attributes removed a pinned file.")
        check_effective(alternate, patch, INVENTORY)
        repeated = prepare("revalidate source with checkout-local export attributes",
                           source=clone, directory=separate_build)
        check(repeated == alternate, "Repeated preparation selected a different checkout.")
        check_effective(repeated, patch, INVENTORY)
        shutil.rmtree(separate_build)
        attributes.unlink()
        subtree = clone / "CMakeLists.txt"
        with subtree.open("ab") as f:
            f.write(b"\n# Explicit comparison change\n")
        prepare("dirty pinned upstream", source=clone, fail="must be clean")
        subprocess.run([git, "-C", str(clone), "-c", "user.email=integrity@example.invalid",
                        "-c", "user.name=Integrity fixture", "commit", "-qam", "Use explicit comparison"],
                       check=True, env=clean_env)
        rollback = prepare("clean alternative revision and unpatched binary path", source=clone, env=caller_env)
        check(rollback == [clone, build / "legacy"], "The comparison revision did not keep its input paths.")
        check((effective / RECEIPT).read_bytes() == receipt, "Rollback modified the retained pinned receipt.")

        alternative = root / "test-amendment"
        (alternative / "patches").mkdir(parents=True)
        original_patch = PATCH.read_bytes()
        needle = b"a split legacy repeat's release before a later dispatch."
        check(original_patch.count(needle) == 1, "The alternate patch witness is missing or ambiguous.")
        new_patch = original_patch.replace(needle, b"a split repeat release before a later dispatch.")
        (alternative / "patches" / PATCH.name).write_bytes(new_patch)
        new_hash = sha256(new_patch).hexdigest()
        amended = alternative / PREPARE.name
        amended.write_text(PREPARE.read_text().replace(patch, new_hash))
        shutil.copy2(ISOLATE_GIT, alternative)
        other = prepare("distinct patch identity", implementation=amended)
        check(other[0] != effective and other[1] != binary, "The alternate patch reused a retained path.")
        check((effective / RECEIPT).read_bytes() == receipt, "The alternate patch changed the original receipt.")
        other_inventory = (other[0] / RECEIPT).read_text().splitlines()[2]
        check(len(other_inventory) == 64 and other_inventory != INVENTORY, "The alternate patch inventory did not change.")
        check_effective(other, new_hash, other_inventory)

        swapped = root / "patch-swap"
        (swapped / "patches").mkdir(parents=True)
        incoming_patch = swapped / "patches" / PATCH.name
        incoming_patch.write_bytes(original_patch)
        swapped_prepare = swapped / PREPARE.name
        swapped_prepare.write_bytes(PREPARE.read_bytes())
        shutil.copy2(ISOLATE_GIT, swapped)
        swap_env = {**clean_env, "ANAMORPH_TEST_SWAP_PATCH": str(incoming_patch),
                    "ANAMORPH_TEST_REPLACEMENT_PATCH": str(alternative / "patches" / PATCH.name)}
        swap_build = project / "patch-swap"
        swap_args = {"implementation": swapped_prepare, "directory": swap_build}
        snapshotted = prepare("replace the project patch during Git apply", **swap_args,
                              env=swap_env, definitions=(f"-DGIT_EXECUTABLE={shim}",))
        check(incoming_patch.read_bytes() == new_patch, "The patch swap was not injected.")
        check_effective(snapshotted, patch, INVENTORY)
        prepare("changed project patch on next configuration", **swap_args,
                fail="ordered X11 patch checksum differs from ADR-0083")
        check_effective(snapshotted, patch, INVENTORY)
        print(f"upstream={PIN} patch={patch} inventory={INVENTORY}", flush=True)


if __name__ == "__main__":
    main()
