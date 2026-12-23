#!/usr/bin/env python3
"""Exercise the shipped Windows CI launch step against test-owned processes."""

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap


BASE = "bd8f727632a395acf7ab17032fc3e0acfd142685"
WORKFLOW = ".github/workflows/build.yml"
START = ("      - name: DSP + state self-tests\n"
         "        id: tests\n"
         "        shell: pwsh\n"
         "        run: |\n")
END = "\n      - name: Prove Windows Save custody on original native ingress"
OLD = "$ErrorActionPreference = 'Continue'\n& $exe.FullName\n"
NEW = "$PSNativeCommandUseErrorActionPreference = $false\n& $exe.FullName\n"
RUNNER_PREPEND = "$ErrorActionPreference = 'stop'\n"
RUNNER_APPEND = "\nif ((Test-Path -LiteralPath variable:\\LASTEXITCODE)) { exit $LASTEXITCODE }\n"
STUB = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc > 1 && (argc != 2 || strcmp(argv[1], "--editor-windows-return-key-probe") != 0))
        return 87;
    const char *path = argc == 1 ? "dsp.entered" : "replay.entered";
    FILE *marker = fopen(path, "wb");
    if (!marker) return 86;
    if (fclose(marker) != 0) return 85;
    return argc == 1 && getenv("PHASE11_DSP_EXIT_23") != NULL ? 23 : 0;
}
'''
STATE_STUB = """\
from pathlib import Path
import sys
if len(sys.argv) != 4 or sys.argv[1:3] != ["--full-suite", "--"]:
    raise SystemExit("unexpected State dispatcher arguments")
if not Path(sys.argv[3]).is_file():
    raise SystemExit("State executable is missing")
Path("state.entered").touch()
"""


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def extract_step(workflow):
    windows = workflow.split("\n  windows:\n", 1)[1].split("\n  macos:\n", 1)[0]
    require(windows.count(START) == 1 and windows.count(END) == 1,
            "The known Windows launch step boundaries moved")
    old = textwrap.dedent(windows.split(START, 1)[1].split(END, 1)[0])
    require(old.count(OLD) == 1, "The known Windows launch preference moved")
    return old, old.replace(OLD, NEW, 1)


def run(argv, cwd, env=None, check=True):
    return subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120, check=check)


def exercise(root, old, fixed):
    hooks = root / "empty-hooks"
    hooks.mkdir()
    run(["git", "init", "--quiet"], root)
    run(["git", "-c", "core.hooksPath=" + str(hooks), "-c", "commit.gpgsign=false",
         "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
         "commit", "--quiet", "--allow-empty", "-m", "Owned launch control"], root)
    scratch = root / "stub"
    scratch.mkdir()
    (scratch / "stub.c").write_text(STUB, encoding="ascii")
    (scratch / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.20)\nproject(LaunchControl C)\n"
        "add_executable(LaunchControl stub.c)\n", encoding="ascii")
    run(["cmake", "-S", str(scratch), "-B", str(scratch / "build")], root)
    run(["cmake", "--build", str(scratch / "build"), "--config", "Release"], root)
    built = list((scratch / "build").rglob("LaunchControl.exe"))
    require(len(built) == 1, "Expected one compiled native control program")
    binaries = {"dsp": "AnamorphTests", "state": "AnamorphStateTests"}
    for role, name in binaries.items():
        exe = root / "build" / (name + "_artefacts") / "Release" / (name + ".exe")
        exe.parent.mkdir(parents=True)
        shutil.copyfile(built[0], exe)
        binaries[role] = exe
    (root / "tests").mkdir()
    (root / "tests" / "state_isolation_tests.py").write_text(STATE_STUB, encoding="ascii")
    marker_names = ("dsp.entered", "state.entered", "replay.entered")
    env = dict(os.environ)
    env.pop("PHASE11_DSP_EXIT_23", None)
    sid_row = next(csv.reader(io.StringIO(run(["whoami", "/user", "/fo", "csv", "/nh"], root).stdout)))
    sid = sid_row[-1]
    require(sid.startswith("S-1-"), "Could not establish current Windows account SID")
    image = binaries["dsp"]
    before = hashlib.sha256(image.read_bytes()).hexdigest()

    for label, script in (("original", old), ("candidate", fixed)):
        path = root / (label + ".ps1")
        path.write_text(RUNNER_PREPEND + script + RUNNER_APPEND, encoding="utf-8")
        command = ["pwsh", "-command", ". '" + str(path).replace("'", "''") + "'"]

        def observe(case, launch_env):
            for marker in marker_names:
                (root / marker).unlink(missing_ok=True)
            result = run(command, root, launch_env, check=False)
            seen = [marker for marker in marker_names if (root / marker).is_file()]
            print(json.dumps({"body": label, "case": case,
                              "returncode": result.returncode, "markers": seen,
                              "stdout": result.stdout, "stderr": result.stderr}, ensure_ascii=True),
                  flush=True)
            return result.returncode, seen

        require(observe("normal", env) == (0, list(marker_names)), "normal route did not complete")
        require(observe("native-exit-23", dict(env, PHASE11_DSP_EXIT_23="1")) ==
                (23, ["dsp.entered"]), "DSP native exit did not propagate")

        # Deny only execution of the test-owned copied PE. The regular file and
        # exact known runnable bytes remain visible to the actual Get-ChildItem.
        run(["icacls", str(image), "/deny", f"*{sid}:(X)"], root)
        try:
            require(hashlib.sha256(image.read_bytes()).hexdigest() == before,
                    "Denied fixture no longer has its known readable image")
            try:
                run([str(image)], root, env, check=False)
            except OSError as error:
                require(error.winerror == 5, f"Expected native access-denied start, got {error!r}")
                print(json.dumps({"body": label, "native_launch_winerror": error.winerror,
                                  "executable_sha256": before}), flush=True)
            else:
                raise RuntimeError("ExecuteFile deny did not block native launch")
            status, markers = observe("denied-launch", env)
            require("dsp.entered" not in markers, "Native launch rejection fixture executed")
            if label == "candidate":
                require(status != 0 and not markers, "Candidate accepted or ran past an unstarted DSP process")
            else:
                print(json.dumps({"original_false_green_observed": status == 0,
                                  "original_advanced_past_dsp": bool(markers)}), flush=True)
        finally:
            run(["icacls", str(image), "/remove:d", f"*{sid}"], root)
        require(observe("access-restored", env) == (0, list(marker_names)),
                "Reversible fixture execute permission did not recover")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--source", default=BASE)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    workflow = run(["git", "show", args.source + ":" + WORKFLOW], args.repo).stdout
    old, fixed = extract_step(workflow)
    print(json.dumps({
        "source": run(["git", "rev-parse", args.source], args.repo).stdout.strip(),
        "workflow_blob": run(["git", "rev-parse", args.source + ":" + WORKFLOW], args.repo).stdout.strip(),
        "wrapper": "actions/runner ScriptHandlerHelpers FixUpScriptContents, explicit pwsh",
        "original_body_sha256": hashlib.sha256(old.encode()).hexdigest(),
        "candidate_body_sha256": hashlib.sha256(fixed.encode()).hexdigest(),
    }), flush=True)
    if args.self_test:
        for altered in (workflow.replace(START, "", 1), workflow.replace(OLD.replace("\n", "\n          ").rstrip(" "), "", 1)):
            if altered == workflow:
                continue
            try:
                extract_step(altered)
            except (RuntimeError, IndexError):
                pass
            else:
                raise RuntimeError("altered extraction boundaries were accepted")
        return
    require(sys.platform == "win32", "Native Windows PowerShell is required")
    require(shutil.which("pwsh"), "Hosted PowerShell is unavailable")
    with tempfile.TemporaryDirectory(prefix="anamorph-windows-launch-") as path:
        exercise(Path(path), old, fixed)


if __name__ == "__main__":
    main()
