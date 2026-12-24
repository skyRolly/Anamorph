#!/usr/bin/env python3
"""Check the actual Windows CI self-test step with disposable executables."""

import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/build.yml"
STEP = ("      - name: DSP + state self-tests\n"
        "        id: tests\n"
        "        shell: pwsh\n"
        "        run: |\n")
STUB = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc > 1 && (argc != 2 || strcmp(argv[1], "--editor-windows-return-key-probe") != 0))
        return 2;
    const int result = argc == 1 && getenv("ANAMORPH_TEST_LAUNCH_EXIT_23") != NULL ? 23 : 0;
    FILE *marker = fopen(argc == 1 ? "dsp.entered" : "replay.entered", "wb");
    if (marker == NULL) return 3;
    fprintf(marker, "%d\n", result);
    return fclose(marker) == 0 ? result : 4;
}
"""
STATE_STUB = """\
from pathlib import Path
import sys
if len(sys.argv) != 4 or sys.argv[1:3] != ["--full-suite", "--"] or not Path(sys.argv[3]).is_file():
    raise SystemExit("unexpected State dispatcher arguments")
Path("state.entered").touch()
"""
MARKERS = ("dsp.entered", "state.entered", "replay.entered")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def launch_step(workflow):
    windows = workflow.split("\n  windows:\n", 1)[1].split("\n  macos:\n", 1)[0]
    require(windows.count(STEP) == 1, "Expected the Windows PowerShell self-test step")
    lines = []
    for line in windows.split(STEP, 1)[1].splitlines():
        if line and not line.startswith(" " * 10):
            break
        lines.append(line)
    require(lines, "The Windows PowerShell self-test step is empty")
    body = textwrap.dedent("\n".join(lines))
    # Same snippet and dot sourcing used by the PowerShell Actions shell.
    return ("$ErrorActionPreference = 'stop'\n" + body
            + "\nif ((Test-Path -LiteralPath variable:\\LASTEXITCODE)) { exit $LASTEXITCODE }\n")


def run(argv, root, env=None, check=False):
    process = subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=120)
    if check:
        require(process.returncode == 0, f"Fixture command failed: {process}")
    return process


def fixture_environment(environment):
    env = {key: value for key, value in environment.items() if not key.upper().startswith("GIT_")}
    env.pop("ANAMORPH_TEST_LAUNCH_EXIT_23", None)
    return env


def initialise_repository(root, env):
    run(["git", "init", "--quiet", "--template="], root, env, check=True)
    hooks = root / "empty-hooks"
    hooks.mkdir()
    run(["git", "-c", "core.hooksPath=" + str(hooks), "-c", "commit.gpgsign=false",
         "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
         "commit", "--quiet", "--allow-empty", "-m", "Owned launch control"], root, env, check=True)


def main():
    require(sys.platform == "win32", "The Windows execution check requires native PowerShell")
    with tempfile.TemporaryDirectory(prefix="anamorph-test-launch-") as temp:
        root = Path(temp)
        env = fixture_environment(os.environ)
        script = root / "gate.ps1"
        script.write_text(launch_step(WORKFLOW.read_text(encoding="utf-8")), encoding="utf-8")
        command = ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
                   ". '" + str(script).replace("'", "''") + "'"]

        (root / "stub.c").write_text(STUB, encoding="ascii")
        (root / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n"
                                             "project(LaunchControl C)\n"
                                             "add_executable(LaunchControl stub.c)\n", encoding="ascii")
        run(["cmake", "-S", ".", "-B", "fixture"], root, env, check=True)
        run(["cmake", "--build", "fixture", "--config", "Release"], root, env, check=True)
        fixtures = list((root / "fixture").rglob("LaunchControl.exe"))
        require(len(fixtures) == 1, "Expected one native control executable")
        for name in ("AnamorphTests", "AnamorphStateTests"):
            executable = root / "build" / (name + "_artefacts") / "Release" / (name + ".exe")
            executable.parent.mkdir(parents=True)
            shutil.copyfile(fixtures[0], executable)
        dsp = root / "build/AnamorphTests_artefacts/Release/AnamorphTests.exe"
        (root / "tests").mkdir()
        (root / "tests/state_isolation_tests.py").write_text(STATE_STUB, encoding="ascii")
        initialise_repository(root, env)

        def invoke(control_env):
            for marker in MARKERS:
                (root / marker).unlink(missing_ok=True)
            process = run(command, root, control_env)
            seen = tuple(marker for marker in MARKERS if (root / marker).is_file())
            return process, seen

        normal, seen = invoke(env)
        require(normal.returncode == 0 and seen == MARKERS, f"Successful launch control failed: {normal}")
        nonzero, seen = invoke(dict(env, ANAMORPH_TEST_LAUNCH_EXIT_23="1"))
        require(nonzero.returncode != 0 and seen == ("dsp.entered",)
                and (root / "dsp.entered").read_bytes() == b"23\n",
                f"Completed native failure did not stop the step: {nonzero}")

        sid = next(csv.reader(run(["whoami", "/user", "/fo", "csv", "/nh"], root,
                                  check=True).stdout.splitlines()))[-1]
        require(sid.startswith("S-1-"), "Expected the test process's Windows account SID")
        # Keep the same visible and readable PE, but prevent this account from
        # starting it. Change permissions only on the temporary test copy.
        run(["icacls", str(dsp), "/deny", f"*{sid}:(X)"], root, check=True)
        try:
            require(dsp.read_bytes() == fixtures[0].read_bytes(), "DSP fixture changed after permission setup")
            try:
                run([str(dsp)], root, env)
            except OSError as error:
                require(error.winerror == 5, f"Expected an access-denied native launch: {error}")
            else:
                raise RuntimeError("The denied fixture unexpectedly started")
            unstarted, seen = invoke(env)
            require("ResourceUnavailable" in unstarted.stderr and dsp.name in unstarted.stderr,
                    f"The step did not report the failed native launch: {unstarted}")
            require(unstarted.returncode != 0 and not seen,
                    f"The step reported success or advanced after DSP could not start: {unstarted}")
        finally:
            run(["icacls", str(dsp), "/remove:d", f"*{sid}"], root, check=True)
        restored, seen = invoke(env)
        require(restored.returncode == 0 and seen == MARKERS,
                f"Launch did not recover after restoring permissions: {restored}")
        print("Windows self-test launch: success, nonzero native exit and unstarted DSP verified")


if __name__ == "__main__":
    main()
