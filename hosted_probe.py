#!/usr/bin/env python3
"""Native negative controls for exact Windows selection and launch bodies."""

import argparse
import csv
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


def load(path, name="windows_self_test_launch_tests"):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def native_fixture(module, build, env):
    (build / "stub.c").write_text(module.STUB, encoding="ascii")
    (build / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n"
                                        "project(Proof C)\nadd_executable(Proof stub.c)\n", encoding="ascii")
    module.run(["cmake", "-S", ".", "-B", "native"], build, env, check=True)
    module.run(["cmake", "--build", "native", "--config", "Release"], build, env, check=True)
    programs = list((build / "native").rglob("Proof.exe"))
    module.require(len(programs) == 1, f"Fixture build returned {programs}")
    print(f"comparison native fixture SHA-256 {sha256(programs[0].read_bytes()).hexdigest()}")
    return programs[0]


def search_order(module, root, env, wanted, include_force=False, directories=False, build_root="build"):
    module.require(wanted in ("AnamorphTests.exe", "AnamorphStateTests.exe", "Anamorph.vst3", "Anamorph.exe"),
                   "Unexpected fixture filter")
    module.require(build_root == "build", "Unexpected fixture root")
    kind = "Directory" if directories else "File"
    force = "-Force" if include_force else ""
    command = (f"Get-ChildItem -LiteralPath {build_root} -Recurse {force} -Filter '{wanted}' -{kind} "
               "-ErrorAction Continue 2>&1 | ForEach-Object { "
               "if ($_ -is [System.Management.Automation.ErrorRecord]) { 'error ' + $_.Exception.GetType().Name } "
               "else { 'match ' + $_.Name } }")
    reply = module.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command], root, env)
    observations = reply.stdout.splitlines()
    module.require(any(entry.startswith("error ") for entry in observations)
                   and f"match {wanted}" in observations, f"Expected actual partial traversal: {reply}")
    return observations


def exercise_original(module, original, root, program, env, sid):
    script = root / "gate.ps1"
    script.write_text(module.launch_step(original), encoding="utf-8")
    command = ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
               ". '" + str(script).replace("'", "''") + "'"]
    (root / "tests").mkdir()
    (root / "tests/state_isolation_tests.py").write_text(module.STATE_STUB, encoding="ascii")
    module.initialise_repository(root, env)
    dsp, state = root / module.DSP, root / module.STATE
    for executable in (dsp, state):
        executable.parent.mkdir(parents=True)
        shutil.copyfile(program, executable)

    def accepted(label, expected_dsp):
        (root / "events.log").unlink(missing_ok=True)
        result = module.run(command, root, env)
        events = module.read_events(root)
        expected_paths = (expected_dsp, state, state, state)
        expected = tuple((name, 0, binary.resolve(strict=True))
                         for name, binary in zip(module.ORDER, expected_paths, strict=True))
        module.require(result.returncode == 0 and events == expected,
                       f"Original-body comparison was not reproduced: {label}, {result}, {events}")
        print(f"original {label}: exit 0 after {[name for name, _, _ in events]}")

    accepted("valid Release tree", dsp)
    for name, duplicate in (("AA unreadable", False), ("ZZ unreadable", True)):
        folder = root / "build" / name
        folder.mkdir()
        if duplicate:
            shutil.copyfile(state, folder / state.name)
        with module.denied(folder, "RD", sid, root):
            observations = search_order(module, root, env, state.name)
            print(f"native State enumeration {name}: {observations}, hidden duplicate={duplicate}")
            accepted(f"accepted incomplete traversal {name}", dsp)
        shutil.rmtree(folder)

    debug = dsp.parent.with_name("Debug") / dsp.name
    debug.parent.mkdir()
    dsp.rename(debug)
    accepted("accepted only a Debug DSP", debug)
    debug.rename(dsp)
    accepted("restored Release tree", dsp)


def packaging(original, args):
    test = load(args.product_fixture, "windows_product_discovery_tests")
    original_selector = args.original_selector.read_text(encoding="utf-8")
    candidate = args.product_candidate.read_text(encoding="utf-8")
    selector = args.candidate_selector.read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="anamorph-windows-product-comparison-") as directory:
        owned = Path(directory)
        root = owned / "original checkout with spaces"
        test.initialise(root, original, original_selector)
        for product in (test.VST3, test.STANDALONE):
            test.marker(root / "build/Release", product)
        test.check(root, "original valid Release staging")
        for product in (test.VST3, test.STANDALONE):
            with test.lost_traversal(root, original_selector, product) as env:
                test.check(root, f"original accepted selection with incomplete {product.name} search", env=env)
        test.check(root, "original restored staging")
        test.verify_staging(owned / "candidate checkout with [spaces] & punctuation", candidate, selector)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--product-fixture", type=Path)
    parser.add_argument("--product-candidate", type=Path)
    parser.add_argument("--original-selector", type=Path)
    parser.add_argument("--candidate-selector", type=Path)
    args = parser.parse_args()
    module = load(args.fixture)
    module.require(sys.platform == "win32", "A native Windows runner is required")
    original = args.original.read_text(encoding="utf-8")
    print(f"workflow SHA-256 original={sha256(args.original.read_bytes()).hexdigest()} "
          f"candidate={sha256(args.candidate.read_bytes()).hexdigest()}", flush=True)
    with TemporaryDirectory(prefix="anamorph-windows-comparison-") as directory:
        owned = Path(directory)
        # Isolate the incomplete-search failure from the separately observed
        # original Get-FileHash wildcard failure in a bracketed checkout.
        root = owned / "original checkout with spaces"
        root.mkdir()
        env = module.fixture_environment(os.environ)
        sid = next(csv.reader(module.run(["whoami", "/user", "/fo", "csv", "/nh"], root,
                                         check=True).stdout.splitlines()))[-1]
        module.require(sid.startswith("S-1-"), "Expected the test account SID")
        program = native_fixture(module, owned, env)
        exercise_original(module, original, root, program, env, sid)
    module.WORKFLOW = args.candidate
    module.main()
    product_inputs = (args.product_fixture, args.product_candidate, args.original_selector, args.candidate_selector)
    if any(product_inputs):
        module.require(all(product_inputs), "Specify all four product comparison files")
        packaging(original, args)


if __name__ == "__main__":
    main()
