#!/usr/bin/env python3
"""Exercise JUCE overlay preparation and optional native product configuration."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
PREPARE = ROOT / "cmake" / "PrepareJuceOverlay.cmake"
ISOLATE_GIT = PREPARE.with_name("IsolateJuceGit.cmake")
PIN = "ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a"
RECEIPT = "anamorph-effective-juce.txt"
OVERLAYS = {
    "Linux": {
        "platform": "X11",
        "directory": "juce-x11",
        "patch": "juce-9.0.7-ordered-x11.patch",
        "marker": "modules/juce_gui_basics/native/juce_X11OrderedConfirmation_linux.h",
        "definition": None,
        "inventory": "90205580ce3d4f28808c30f027e9ad0c869fc0512dcfeb04e515ba0382ad930d",
        "patch_edit": (b"a split legacy repeat's release before a later dispatch.",
                       b"a split repeat release before a later dispatch."),
    },
    "Darwin": {
        "platform": "Darwin",
        "directory": "juce-darwin",
        "patch": "juce-9.0.7-darwin-ordered-confirmation.patch",
        "marker": "modules/juce_gui_basics/keyboard/juce_KeyPress.h",
        "definition": b"#define JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION 1",
        "inventory": "eeec49c4b82076aa07fb9d8214926986109d2f62994eab515364bcc80a04fd7d",
        "patch_edit": (b"Available only on the original focused KeyPress during native dispatch.",
                       b"Available on the original focused KeyPress during native dispatch only."),
    },
    "Windows": {
        "platform": "Windows",
        "directory": "juce-windows",
        "patch": "juce-9.0.7-windows-ordered-confirmation.patch",
        "marker": "modules/juce_gui_basics/keyboard/juce_KeyPress.h",
        "definition": b"#define JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION 1",
        "inventory": "54c76c5eff79c1814993aa48cbaf9cb33aa691fac07cb4357690b58a36324e1d",
        "patch_edit": (b"True once for the bound Return or focused choice chord during its native dispatch.",
                       b"True once for the bound Return or focused choice chord during native dispatch."),
    },
}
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


def identity_directory(overlay, patch_hash):
    identity = (sha256(f"{PIN}:{patch_hash}".encode("ascii")).hexdigest()
                if overlay["platform"] == "Windows" else f"{PIN}-{patch_hash}")
    return f"{overlay['directory']}-{identity}"


def check_effective(paths, overlay, patch_hash, inventory_hash):
    effective, binary = paths
    check(effective.parent.name == identity_directory(overlay, patch_hash) and effective.name == "juce-src"
          and binary == effective.with_name("juce-build"),
          f"Inconsistent source and binary identity: {paths}")
    marker = effective / overlay["marker"]
    check(marker.is_file() and not marker.is_symlink(), f"The overlay patch is absent from {effective}")
    if overlay["definition"] is not None:
        check(overlay["definition"] in [line.strip() for line in marker.read_bytes().splitlines()],
              f"The overlay definition is absent from {marker}")
    receipt = (effective / RECEIPT).read_bytes()
    check(receipt.decode().splitlines() == [PIN, patch_hash, inventory_hash],
          f"Unexpected receipt at {effective}: {receipt!r}")
    return receipt


def check_cache_paths(cache, expected):
    lines = cache.read_text().splitlines()
    for key, path in expected.items():
        values = [line.split("=", 1)[1] for line in lines if line.startswith(key + "=")]
        check(len(values) == 1 and Path(values[0]).resolve() == path.resolve(),
              f"{key} in {cache} does not identify {path}")


def imported_juceaide(cmake, exports):
    # Ask CMake for the same exported property that pinned JUCE copies to
    # its public juce::juceaide target. The helper is built in Custom.
    with tempfile.TemporaryDirectory(prefix="anamorph-juceaide-import-") as tmp:
        probe = Path(tmp)
        (probe / "CMakeLists.txt").write_text("""cmake_minimum_required(VERSION 3.22)
project(AnamorphJuceaideImport NONE)
include("${EXPORT_FILE}")
get_target_property(location juce_tools::juceaide IMPORTED_LOCATION_CUSTOM)
if(NOT IS_ABSOLUTE "${location}")
    message(FATAL_ERROR "JUCE's Custom juceaide export must identify an absolute path")
endif()
file(WRITE "${CMAKE_BINARY_DIR}/imported-location.txt" "${location}")
""", encoding="ascii")
        output = probe / "build"
        run = subprocess.run([cmake, "-S", str(probe), "-B", str(output),
                              f"-DEXPORT_FILE={exports}"], capture_output=True, text=True, timeout=30)
        check(run.returncode == 0, f"Cannot inspect JUCE's Custom juceaide export {exports}:\n{run.stdout}{run.stderr}")
        return Path((output / "imported-location.txt").read_text()).resolve()


def check_juceaide(cmake, source, binary):
    tools = binary / "tools"
    canonical_tools = tools.resolve()
    check(tools.is_dir() and canonical_tools == tools, f"Expected an actual tools directory at {tools}")
    cache = tools / "CMakeCache.txt"
    exports = tools / "JUCEToolsExport.cmake"
    check(cache.is_file() and exports.is_file(), f"Missing configured juceaide under {binary}")
    check_cache_paths(cache, {"CMAKE_HOME_DIRECTORY:INTERNAL": source, "JUCE_SOURCE_DIR:STATIC": source,
                              "CMAKE_CACHEFILE_DIR:INTERNAL": tools})
    executable_name = "juceaide.exe" if sys.platform == "win32" else "juceaide"
    executables = [file for file in tools.rglob(executable_name) if file.is_file()]
    check(len(executables) == 1 and os.access(executables[0], os.X_OK),
          f"Expected one executable juceaide under {tools}")
    exe = executables[0].resolve()
    check(canonical_tools in exe.parents, f"Resolved helper {exe} is outside the configured tools directory {tools}")
    imported = imported_juceaide(cmake, exports)
    check(imported == exe, f"Export under {tools} imports {imported}, expected the effective helper {exe}")
    print(f"juceaide source={source} cache={cache} binary={exe} sha256={sha256(exe.read_bytes()).hexdigest()}",
          flush=True)
    return sha256(cache.read_bytes()).hexdigest()


def exercise_juceaide_import(cmake, root):
    source = root / "synthetic helper source"
    source.mkdir()
    binary = root / "synthetic helper build"
    tools = binary / "tools"
    tools.mkdir(parents=True)
    (tools / "CMakeCache.txt").write_text(f"CMAKE_HOME_DIRECTORY:INTERNAL={source}\n"
                                         f"JUCE_SOURCE_DIR:STATIC={source}\n"
                                         f"CMAKE_CACHEFILE_DIR:INTERNAL={tools}\n")
    exe = tools / ("juceaide.exe" if sys.platform == "win32" else "juceaide")
    other = exe.with_name(f"{exe.stem}-old{exe.suffix}")
    for file in (exe, other):
        file.write_text(f"Synthetic helper bytes for {file.name}\n")
        file.chmod(0o700)
    exports = tools / "JUCEToolsExport.cmake"

    def export(custom):
        exports.write_text(f"""add_executable(juce_tools::juceaide IMPORTED)
set_target_properties(juce_tools::juceaide PROPERTIES
    IMPORTED_LOCATION_CUSTOM [=[{custom.as_posix()}]=]
    IMPORTED_LOCATION_RELEASE [=[{other.as_posix()}]=])
""")

    def expect_rejection(diagnostic, case):
        try:
            check_juceaide(cmake, source, binary)
        except RuntimeError as error:
            check(diagnostic in str(error), f"{case}: unexpected helper rejection: {error}")
        else:
            raise RuntimeError(f"{case}: the invalid helper passed")
        print(f"{case}: rejected", flush=True)

    export(exe)
    check_juceaide(cmake, source, binary)
    print("Synthetic exact Custom juceaide export: accepted", flush=True)
    export(other)
    expect_rejection("expected the effective helper", "Synthetic Custom juceaide-old export sharing the expected prefix")

    if sys.platform != "win32":
        external = root / "legacy helper"
        exe.rename(external)
        exe.symlink_to(external)
        export(exe)
        expect_rejection("outside the configured tools directory", "Synthetic Custom export to an escaping helper link")

        exe.unlink()
        external.rename(exe)
        redirected = root / "legacy tools"
        tools.rename(redirected)
        tools.symlink_to(redirected, target_is_directory=True)
        expect_rejection("Expected an actual tools directory", "Synthetic Custom export through a relocated tools root")


def check_configured_build(cmake, build, overlay, patch_hash):
    effective = build / identity_directory(overlay, patch_hash) / "juce-src"
    paths = [effective, effective.with_name("juce-build")]
    receipt = check_effective(paths, overlay, patch_hash, overlay["inventory"])
    check_cache_paths(build / "CMakeCache.txt", {"JUCE_SOURCE_DIR:STATIC": paths[0], "JUCE_BINARY_DIR:STATIC": paths[1]})
    check_juceaide(cmake, *paths)
    return paths, receipt


def exercise_product_configurations(cmake, env, root, upstream, alternative, system, overlay, patch_hash,
                                    compiler_launcher):
    alternate_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=alternative,
                                             env=env, text=True).strip()
    for route, build_name, legacy_name in (("ANAMORPH_JUCE_PATH", "local", "JUCE"),
                                           ("FetchContent", "fetch", "_deps/juce-build")):
        build = root / build_name
        config = [cmake, "-S", str(ROOT), "-B", str(build),
                  "-DCMAKE_BUILD_TYPE=Release", "-DANAMORPH_BUILD_TESTS=OFF",
                  "-DANAMORPH_BUILD_STANDALONE=OFF"]
        if system != "Windows":
            config.extend(["-G", "Ninja"])
        if system == "Darwin":
            config.append("-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13")
        if compiler_launcher is not None:
            config += [f"-DCMAKE_C_COMPILER_LAUNCHER={compiler_launcher}",
                       f"-DCMAKE_CXX_COMPILER_LAUNCHER={compiler_launcher}"]

        def configure(source, phase, *, fail=False):
            if route == "ANAMORPH_JUCE_PATH":
                selection = [f"-DANAMORPH_JUCE_PATH={source}"]
            else:
                # Exercise the product's actual FetchContent integration with
                # an explicit checkout so rollback can restore the same bytes.
                tag = PIN if source == upstream else alternate_head
                selection = [f"-DFETCHCONTENT_SOURCE_DIR_JUCE={source}", f"-DANAMORPH_JUCE_TAG={tag}"]
            run = subprocess.run([*config, *selection], env=env, capture_output=True,
                                 text=True, timeout=900)
            output = run.stdout + run.stderr
            if fail:
                check(run.returncode != 0 and "effective JUCE source integrity mismatch" in " ".join(output.split()),
                      f"{route} {phase}: expected failure before configuring the changed overlay\n{output}")
            else:
                check(run.returncode == 0, f"{route} {phase}: {output}")
            print(f"Native {system} product configure via {route}, {phase}: "
                  f"{'rejected' if fail else 'accepted'}", flush=True)

        legacy = build / legacy_name
        configure(alternative, "unpatched comparison")
        legacy_paths = {"JUCE_SOURCE_DIR:STATIC": alternative, "JUCE_BINARY_DIR:STATIC": legacy}
        check_cache_paths(build / "CMakeCache.txt", legacy_paths)
        legacy_cache = check_juceaide(cmake, alternative, legacy)
        configure(upstream, "migration to the pinned overlay")
        paths, receipt = check_configured_build(cmake, build, overlay, patch_hash)
        legacy_file = legacy / "tools/CMakeCache.txt"
        check(sha256(legacy_file.read_bytes()).hexdigest() == legacy_cache,
              f"{route} changed the legacy nested cache during migration")
        configure(upstream, "unchanged overlay reconfiguration")
        check(check_configured_build(cmake, build, overlay, patch_hash) == (paths, receipt),
              f"{route} changed effective input identity during reconfiguration")
        marker = paths[0] / overlay["marker"]
        original = marker.read_bytes()
        corrupt = original + b"\n// Test mutation in the retained effective source.\n"
        marker.write_bytes(corrupt)
        configure(upstream, "modified effective source", fail=True)
        check(marker.read_bytes() == corrupt, "Configuration changed the rejected effective source")
        marker.write_bytes(original)
        configure(alternative, "rollback to the unpatched comparison")
        check_cache_paths(build / "CMakeCache.txt", legacy_paths)
        check_juceaide(cmake, alternative, legacy)
        check((paths[0] / RECEIPT).read_bytes() == receipt, f"{route} modified the retained overlay on rollback")
        configure(upstream, "reapply the pinned overlay")
        check(check_configured_build(cmake, build, overlay, patch_hash) == (paths, receipt),
              f"{route} did not restore the same effective identity")
        shutil.rmtree(build)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, nargs="?")
    parser.add_argument("--cmake", default="cmake")
    parser.add_argument("--system", choices=OVERLAYS, default="Linux")
    builds = parser.add_mutually_exclusive_group()
    builds.add_argument("--configured-build", type=Path, help="verify an existing native build before preparation tests")
    builds.add_argument("--configured-build-only", type=Path, help="verify an existing native build and the helper path controls")
    parser.add_argument("--configure-product", action="store_true", help="exercise actual native product configuration and rollback")
    parser.add_argument("--configure-product-only", action="store_true",
                        help="exercise native product migration without the POSIX fault-injection fixtures")
    parser.add_argument("--compiler-launcher", help="C and CXX compiler launcher for product configuration")
    args = parser.parse_args()
    configured = args.configured_build or args.configured_build_only
    native = {"linux": "Linux", "darwin": "Darwin", "win32": "Windows"}.get(sys.platform)
    if configured or args.configure_product or args.configure_product_only:
        check(args.system == native, "Product configure checks require a matching native system")
    check(not (args.configure_product and args.configure_product_only), "Select one product configuration mode")
    check(native != "Windows" or args.configure_product_only or args.configured_build_only,
          "Use --configure-product-only on Windows. Run the POSIX preparation controls on Linux.")
    if args.configured_build_only:
        check(not (args.upstream or args.configure_product or args.configure_product_only),
              "An existing-build-only check does not take an upstream checkout or a configuration mode")
    elif args.upstream is None:
        parser.error("preparation tests require an upstream checkout")
    overlay = OVERLAYS[args.system]
    patch_path = PREPARE.parent / "patches" / overlay["patch"]
    patch = sha256(patch_path.read_bytes()).hexdigest()
    inventory = overlay["inventory"]
    cmake = shutil.which(args.cmake)
    check(cmake is not None, f"Cannot find the CMake executable: {args.cmake}")
    cmake = str(Path(cmake).resolve())
    if configured is not None:
        check_configured_build(cmake, configured.resolve(), overlay, patch)
    print(f"JUCE {args.system} preparation script on {sys.platform}, Python optimize={sys.flags.optimize}", flush=True)
    with tempfile.TemporaryDirectory(prefix="anjuce-") as tmp:
        root = Path(tmp).resolve()
        exercise_juceaide_import(cmake, root)
        if args.configured_build_only:
            return

        upstream = args.upstream.resolve()
        git = shutil.which("git")
        check(git is not None, "The integrity fixture requires Git.")
        fixture_commit = ["-c", "commit.gpgsign=false", "-c", "user.email=integrity@example.invalid",
                          "-c", "user.name=Integrity fixture", "commit"]
        clean_env = {key: value for key, value in os.environ.items() if key not in GIT_ROUTING}
        clean_env["TZ"] = "UTC"
        disabled_hooks = root / "disabled-git-hooks"
        disabled_hooks.mkdir()
        fixture_git = [git, "-c", f"core.hooksPath={disabled_hooks}"]
        if args.configure_product_only:
            clone = root / "comparison"
            subprocess.run([*fixture_git, "clone", "--shared", "--quiet", str(upstream), str(clone)],
                           check=True, env=clean_env)
            subprocess.run([*fixture_git, "-C", str(clone), *fixture_commit,
                            "--allow-empty", "-qm", "Use explicit comparison"], check=True, env=clean_env)
            exercise_product_configurations(cmake, clean_env, root, upstream, clone, args.system, overlay, patch,
                                            args.compiler_launcher)
            return
        project = root / "enclosing-project"
        subprocess.run([*fixture_git, "init", "--quiet", str(project)], check=True, env=clean_env)
        check((project / ".git").is_dir(), "The enclosing Git fixture was not created.")
        build = project / "build"
        driver = root / "check.cmake"
        driver.write_text("""cmake_minimum_required(VERSION 3.22)
set(CMAKE_SYSTEM_NAME "${SYSTEM}")
include("${PREPARATION}")
anamorph_prepare_juce_overlay("${UPSTREAM}" "${CMAKE_BINARY_DIR}/legacy" source binary)
file(WRITE "${CMAKE_BINARY_DIR}/selected.txt" "${source}\n${binary}\n")
""")

        def prepare(description, *, source=upstream, implementation=PREPARE, directory=build,
                    env=None, definitions=(), fail=None):
            directory.mkdir(exist_ok=True)
            selected = directory / "selected.txt"
            selected.unlink(missing_ok=True)
            run = subprocess.run(
                [cmake, f"-DPREPARATION={implementation}", f"-DUPSTREAM={source}", f"-DSYSTEM={args.system}",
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

        selected = prepare("fresh pinned")
        effective, binary = selected
        receipt = check_effective(selected, overlay, patch, inventory)
        repeated = prepare("unchanged pinned")
        check(repeated == selected, "Repeated preparation changed the effective paths.")
        check_effective(repeated, overlay, patch, inventory)

        sha256_build = project / "sha256-default"
        sha256_env = {**clean_env, "GIT_DEFAULT_HASH": "sha256"}
        sha256_paths = prepare("fresh pinned with SHA-256 Git default",
                               directory=sha256_build, env=sha256_env)
        check_effective(sha256_paths, overlay, patch, inventory)
        repeated = prepare("unchanged pinned with SHA-256 Git default",
                           directory=sha256_build, env=sha256_env)
        check(repeated == sha256_paths, "The SHA-256 Git default changed the effective paths.")
        check_effective(repeated, overlay, patch, inventory)
        shutil.rmtree(sha256_build)

        rejection = "effective JUCE source integrity mismatch"
        system_name = args.system.lower()
        for label, basename in (("bracketed build path", f"build[{system_name}]"),
                                ("colon-containing build path", f"build:{system_name}")):
            special_build = project / basename
            special_paths = prepare(f"fresh {label}", directory=special_build)
            check_effective(special_paths, overlay, patch, inventory)
            repeated = prepare(f"unchanged {label}", directory=special_build)
            check(repeated == special_paths, f"Repeated preparation changed paths under {basename}.")
            check_effective(repeated, overlay, patch, inventory)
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
        check_effective(restored, overlay, patch, inventory)

        shim = root / "git-identity-probe"
        probe = root / "git identity probe.py"
        shim.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(probe))} "$@"\n')
        probe.write_text(f"""import os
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
phase = os.environ.get("ANAMORPH_TEST_GIT_PREPARATION_FAILURE")
if phase in arguments:
    print(f"Injected Git {{phase}} failure", file=sys.stderr)
    sys.exit(74)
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
        for phase in ("init", "archive", "apply"):
            env = {**clean_env, "ANAMORPH_TEST_GIT_PREPARATION_FAILURE": phase}
            prepare(f"failed Git {phase} with retained effective source", env=env,
                    definitions=(f"-DGIT_EXECUTABLE={shim}",), fail=f"Injected Git {phase} failure")
            check(not list(effective.parent.glob("verify-*")), f"Git {phase} left scratch preparation files.")
            check_effective(selected, overlay, patch, inventory)
        retry = prepare("reuse retained effective source after Git preparation failures")
        check(retry == selected, "Retry selected a different effective identity.")
        check_effective(retry, overlay, patch, inventory)
        git_disabled = ("-DCMAKE_DISABLE_FIND_PACKAGE_Git=TRUE",)
        prepare("Git unavailable for pinned checkout", directory=project / "no-git",
                definitions=git_disabled, fail="Git is required to verify the JUCE checkout")
        archive = root / "non-git-comparison"
        archive.mkdir()
        (archive / "CMakeLists.txt").write_text("# Explicit archive comparison fixture\n")
        unpatched = prepare("explicit non-Git comparison without Git", source=archive, definitions=git_disabled)
        check(unpatched == [archive, build / "legacy"], "The archive comparison did not keep its input paths.")

        subprocess.run([*fixture_git, "-C", str(project), *fixture_commit, "--allow-empty", "-qm", "Caller fixture"],
                       check=True, env=clean_env)
        linked = root / "linked-caller"
        subprocess.run([*fixture_git, "-C", str(project), "worktree", "add", "--detach", "--quiet", str(linked), "HEAD"],
                       check=True, env=clean_env)
        caller_git_dir = subprocess.check_output([git, "-C", str(linked), "rev-parse", "--absolute-git-dir"],
                                                env=clean_env, text=True).strip()
        caller_env = {**clean_env, "GIT_DIR": caller_git_dir}
        inherited = prepare("pinned source under an inherited worktree GIT_DIR", env=caller_env)
        check(inherited == selected, "The caller's Git identity selected different JUCE paths.")
        check_effective(inherited, overlay, patch, inventory)
        verify = subprocess.run(
            [cmake, f"-Djuce_SOURCE_DIR={upstream}", f"-DANAMORPH_JUCE_TAG={PIN}",
             "-P", str(PREPARE.with_name("VerifyJuceSource.cmake"))],
            cwd=build, env=caller_env, capture_output=True, text=True, timeout=30,
        )
        check(verify.returncode == 0 and f"verified JUCE source HEAD {PIN}" in verify.stdout,
              f"Inherited Git settings reached the FetchContent provenance gate:\n{verify.stdout}{verify.stderr}")
        print("FetchContent provenance under an inherited worktree GIT_DIR: accepted", flush=True)

        clone = root / "comparison"
        subprocess.run([*fixture_git, "clone", "--shared", "--quiet", str(upstream), str(clone)], check=True, env=clean_env)
        attributes = clone / ".git" / "info" / "attributes"
        attributes.parent.mkdir(parents=True, exist_ok=True)
        excluded = "modules/juce_core/juce_core.h"
        attributes.write_text(f"{excluded} export-ignore\n")
        clean = subprocess.check_output([*fixture_git, "--no-optional-locks", "-C", str(clone), "status", "--porcelain"],
                                        env=clean_env)
        check(not clean, f"The pinned comparison checkout is not clean: {clean!r}")
        separate_build = project / "archive-attributes"
        alternate = prepare("fresh source with checkout-local export attributes",
                            source=clone, directory=separate_build)
        check((alternate[0] / excluded).is_file(), "Checkout-local export attributes removed a pinned file.")
        check_effective(alternate, overlay, patch, inventory)
        repeated = prepare("revalidate source with checkout-local export attributes",
                           source=clone, directory=separate_build)
        check(repeated == alternate, "Repeated preparation selected a different checkout.")
        check_effective(repeated, overlay, patch, inventory)
        shutil.rmtree(separate_build)
        attributes.unlink()
        original_file = clone / excluded
        original_bytes = original_file.read_bytes()
        hidden_edit = original_bytes + b"\n// Fixture edit hidden from porcelain status.\n"
        for flag in ("assume-unchanged", "skip-worktree"):
            subprocess.run([*fixture_git, "-C", str(clone), "update-index", f"--{flag}", "--", excluded],
                           check=True, env=clean_env)
            original_file.write_bytes(hidden_edit)
            clean = subprocess.check_output([git, "--no-optional-locks", "-C", str(clone), "status", "--porcelain"],
                                            env=clean_env)
            check(not clean, f"The {flag} fixture did not hide its edit from Git status: {clean!r}")
            prepare(f"pinned source with {flag} hiding an edit", source=clone,
                    fail="index contains assume-unchanged or skip-worktree entries")
            index = subprocess.check_output([git, "-C", str(clone), "ls-files", "-v", "--", excluded], env=clean_env)
            check(index.startswith(b"h " if flag == "assume-unchanged" else b"S ")
                  and original_file.read_bytes() == hidden_edit,
                  f"Preparation changed the {flag} index or working tree.")
            original_file.write_bytes(original_bytes)
            subprocess.run([*fixture_git, "-C", str(clone), "update-index", f"--no-{flag}", "--", excluded],
                           check=True, env=clean_env)
        subtree = clone / "CMakeLists.txt"
        with subtree.open("ab") as f:
            f.write(b"\n# Explicit comparison change\n")
        prepare("dirty pinned upstream", source=clone, fail="must be clean")
        subprocess.run([*fixture_git, "-C", str(clone), *fixture_commit, "-qam", "Use explicit comparison"],
                       check=True, env=clean_env)
        rollback = prepare("clean alternative revision and unpatched binary path", source=clone, env=caller_env)
        check(rollback == [clone, build / "legacy"], "The comparison revision did not keep its input paths.")
        check((effective / RECEIPT).read_bytes() == receipt, "Rollback modified the retained pinned receipt.")

        reapplied = prepare("reapply pinned after unpatched comparison")
        check(reapplied == selected, "Reapplying the pinned patch changed the effective paths.")
        check_effective(reapplied, overlay, patch, inventory)

        alternative = root / "test-amendment"
        (alternative / "patches").mkdir(parents=True)
        original_patch = patch_path.read_bytes()
        needle, replacement = overlay["patch_edit"]
        check(original_patch.count(needle) == 1, "The alternate patch witness is missing or ambiguous.")
        new_patch = original_patch.replace(needle, replacement)
        (alternative / "patches" / patch_path.name).write_bytes(new_patch)
        new_hash = sha256(new_patch).hexdigest()
        amended = alternative / PREPARE.name
        amended.write_text(PREPARE.read_text().replace(patch, new_hash))
        shutil.copy2(ISOLATE_GIT, alternative)
        other = prepare("distinct patch identity", implementation=amended)
        check(other[0] != effective and other[1] != binary, "The alternate patch reused a retained path.")
        check((effective / RECEIPT).read_bytes() == receipt, "The alternate patch changed the original receipt.")
        other_inventory = (other[0] / RECEIPT).read_text().splitlines()[2]
        check(len(other_inventory) == 64 and other_inventory != inventory, "The alternate patch inventory did not change.")
        check_effective(other, overlay, new_hash, other_inventory)

        swapped = root / "patch-swap"
        (swapped / "patches").mkdir(parents=True)
        incoming_patch = swapped / "patches" / patch_path.name
        incoming_patch.write_bytes(original_patch)
        swapped_prepare = swapped / PREPARE.name
        swapped_prepare.write_bytes(PREPARE.read_bytes())
        shutil.copy2(ISOLATE_GIT, swapped)
        swap_env = {**clean_env, "ANAMORPH_TEST_SWAP_PATCH": str(incoming_patch),
                    "ANAMORPH_TEST_REPLACEMENT_PATCH": str(alternative / "patches" / patch_path.name)}
        swap_build = project / "patch-swap"
        swap_args = {"implementation": swapped_prepare, "directory": swap_build}
        snapshotted = prepare("replace the project patch during Git apply", **swap_args,
                              env=swap_env, definitions=(f"-DGIT_EXECUTABLE={shim}",))
        check(incoming_patch.read_bytes() == new_patch, "The patch swap was not injected.")
        check_effective(snapshotted, overlay, patch, inventory)
        prepare("changed project patch on next configuration", **swap_args,
                fail=f"ordered {overlay['platform']} patch checksum differs from ADR-0083")
        check_effective(snapshotted, overlay, patch, inventory)
        if overlay["definition"] is not None:
            marker_free = original_patch.replace(overlay["definition"], b"// Removed by the marker fixture.")
            check(marker_free != original_patch, "The marker removal was not injected.")
            incoming_patch.write_bytes(marker_free)
            marker_free_hash = sha256(marker_free).hexdigest()
            swapped_prepare.write_text(PREPARE.read_text().replace(patch, marker_free_hash))
            prepare("patch with verified bytes but missing capability marker", **swap_args,
                    fail="did not install its staging source marker")
        print(f"upstream={PIN} patch={patch} inventory={inventory}", flush=True)
        if args.configure_product:
            exercise_product_configurations(cmake, clean_env, root, upstream, clone, args.system, overlay, patch,
                                            args.compiler_launcher)
        source_status = subprocess.check_output([git, "--no-optional-locks", "status", "--porcelain"],
                                                cwd=upstream, env=clean_env)
        check(not source_status, f"Validation changed the original upstream checkout: {source_status!r}")


if __name__ == "__main__":
    main()
