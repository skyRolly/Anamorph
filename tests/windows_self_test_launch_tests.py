#!/usr/bin/env python3
"""Check the actual Windows CI self-test step with disposable executables."""

from contextlib import contextmanager
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/build.yml"
STEP = ("      - name: DSP + state self-tests\n"
        "        id: tests\n"
        "        shell: pwsh\n"
        "        run: |\n")
DSP = Path("build/AnamorphTests_artefacts/Release/AnamorphTests.exe")
STATE = Path("build/AnamorphStateTests_artefacts/Release/AnamorphStateTests.exe")
ORDER = ("dsp", "state-dispatch", "state-child", "replay")
BANNER = "=== Anamorph DSP self-tests ===\n"
SUMMARY = "23 checks, 0 failures\n"
PASSED = "ALL TESTS PASSED\n"
DSP_OK = BANNER + SUMMARY + PASSED
REPLAY_OK = ("7 checks, 0 failures in test-owned Win32 replay; "
             "constructed messages, 48 kHz/128, no audio device\n")
CUSTODY = "173 checks, 0 failures in the owned Windows custody regression\n"

STUB = r"""
#include <fcntl.h>
#include <io.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
int main(int argc, char **argv) {
    const char *event = NULL;
    const char *output = NULL;
    int result = 0;
    if (argc == 1) {
        event = "dsp";
        output = getenv("ANAMORPH_LAUNCH_DSP_OUTPUT");
        result = getenv("ANAMORPH_LAUNCH_DSP_EXIT") != NULL ? 23 : 0;
    } else if (argc == 2 && strcmp(argv[1], "--fixture-state") == 0) {
        event = "state-child";
        result = getenv("ANAMORPH_LAUNCH_STATE_CHILD_EXIT") != NULL ? 19 : 0;
    } else if (argc == 2 && strcmp(argv[1], "--editor-windows-return-key-probe") == 0) {
        event = "replay";
        output = getenv("ANAMORPH_LAUNCH_REPLAY_OUTPUT");
        const char *code = getenv("ANAMORPH_LAUNCH_REPLAY_EXIT");
        if (code != NULL) result = atoi(code);
    }
    if (event == NULL) return 2;
    if (output != NULL) {
        /* Preserve the fixture's LF, CRLF or missing final newline exactly. */
        if (_setmode(_fileno(stdout), _O_BINARY) == -1 || fputs(output, stdout) == EOF) return 7;
        fprintf(stderr, "%s fixture stderr\n", event);
    }
    wchar_t nativePath[32768];
    char path[131072];
    DWORD length = GetModuleFileNameW(NULL, nativePath, sizeof(nativePath) / sizeof(nativePath[0]));
    if (length == 0 || length >= sizeof(nativePath) / sizeof(nativePath[0])) return 5;
    if (WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, nativePath, -1, path, sizeof(path), NULL, NULL) == 0)
        return 6;
    FILE *trace = fopen("events.log", "ab");
    if (trace == NULL) return 3;
    fprintf(trace, "%s\t%d\t%s\n", event, result, path);
    return fclose(trace) == 0 ? result : 4;
}
"""
STATE_STUB = """\
import os
from pathlib import Path
import subprocess
import sys
if len(sys.argv) != 4 or sys.argv[1:3] != ["--full-suite", "--"] or not Path(sys.argv[3]).is_file():
    raise SystemExit("unexpected State dispatcher arguments")
binary = sys.argv[3]
result = 17 if "ANAMORPH_LAUNCH_STATE_DISPATCH_EXIT" in os.environ else 0
with Path("events.log").open("ab") as log:
    log.write(f"state-dispatch\\t{result}\\t{binary}\\n".encode())
if result:
    raise SystemExit(result)
result = subprocess.run([binary, "--fixture-state"], check=False).returncode
sid = os.environ.get("ANAMORPH_LAUNCH_DENY_REPLAY")
if sid and result == 0:
    subprocess.run(["icacls", binary, "/deny", f"*{sid}:(X)"], check=True)
raise SystemExit(result)
"""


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
    return ("$ErrorActionPreference = 'stop'\n"
            "& cmd.exe /d /c exit /b 0\n"
            "if ($LASTEXITCODE -ne 0) { throw 'Expected the prior native exit to be zero' }\n" + body
            + "\nif ((Test-Path -LiteralPath variable:\\LASTEXITCODE)) { exit $LASTEXITCODE }\n")


def run(argv, root, env=None, check=False, *, text=True):
    # The staging fixture imports this helper for diagnostic strings and CSV.
    process = subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, text=text, encoding="utf-8" if text else None,
                             errors="replace" if text else None, timeout=120)
    if check:
        require(process.returncode == 0, f"Fixture command failed: {process}")
    return process


def fixture_environment(environment):
    return {key: value for key, value in environment.items()
            if not key.upper().startswith(("GIT_", "ANAMORPH_LAUNCH_"))}


def initialise_repository(root, env):
    run(["git", "init", "--quiet", "--template="], root, env, check=True)
    hooks = root / "empty-hooks"
    hooks.mkdir()
    run(["git", "-c", "core.hooksPath=" + str(hooks), "-c", "commit.gpgsign=false",
         "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
         "commit", "--quiet", "--allow-empty", "-m", "Owned launch control"], root, env, check=True)


@contextmanager
def denied(path, permission, sid, root):
    run(["icacls", str(path), "/deny", f"*{sid}:({permission})"], root, check=True)
    try:
        yield
    finally:
        run(["icacls", str(path), "/remove:d", f"*{sid}"], root, check=True)


def read_events(root):
    trace = root / "events.log"
    rows = trace.read_text(encoding="utf-8").splitlines() if trace.is_file() else []
    return tuple((name, int(code), Path(executable).resolve(strict=True))
                 for name, code, executable in (row.split("\t", 2) for row in rows))


def main():
    require(sys.platform == "win32", "The Windows execution check requires native PowerShell")
    with tempfile.TemporaryDirectory(prefix="anamorph-test-launch-") as temp:
        fixture = Path(temp)
        env = fixture_environment(os.environ)
        root = fixture / "checkout with [spaces] & punctuation"
        root.mkdir()
        script = root / "gate.ps1"
        script.write_text(launch_step(WORKFLOW.read_text(encoding="utf-8")), encoding="utf-8")
        # Expose the script's exit code. Without the final exit, -Command maps
        # every native failure to 1, concealing a lost child status.
        command = ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
                   ". '" + str(script).replace("'", "''") + "'; exit $LASTEXITCODE"]

        (fixture / "stub.c").write_text(STUB, encoding="ascii")
        (fixture / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n"
                                             "project(LaunchControl C)\n"
                                             "add_executable(LaunchControl stub.c)\n", encoding="ascii")
        run(["cmake", "-S", ".", "-B", "fixture"], fixture, env, check=True)
        run(["cmake", "--build", "fixture", "--config", "Release"], fixture, env, check=True)
        fixtures = list((fixture / "fixture").rglob("LaunchControl.exe"))
        require(len(fixtures) == 1, "Expected one native control executable")
        (root / "scripts").mkdir()
        shutil.copyfile(ROOT / "scripts/suite_completion.py", root / "scripts/suite_completion.py")
        (root / "tests").mkdir()
        (root / "tests/state_isolation_tests.py").write_text(STATE_STUB, encoding="ascii")
        initialise_repository(root, env)

        sid = next(csv.reader(run(["whoami", "/user", "/fo", "csv", "/nh"], root,
                                  check=True).stdout.splitlines()))[-1]
        require(sid.startswith("S-1-"), "Expected the test process's Windows account SID")
        dsp, state = root / DSP, root / STATE

        def check(label, order, codes=(), diagnostic=None, control=None, dsp_output=DSP_OK,
                  replay_output=REPLAY_OK):
            (root / "events.log").unlink(missing_ok=True)
            case_env = dict(env, **(control or {}))
            if dsp_output:
                case_env["ANAMORPH_LAUNCH_DSP_OUTPUT"] = dsp_output
            if replay_output:
                case_env["ANAMORPH_LAUNCH_REPLAY_OUTPUT"] = replay_output
            process = run(command, root, case_env, text=False)
            events = read_events(root)
            expected = tuple((name, code, (dsp if name == "dsp" else state).resolve(strict=True))
                             for name, code in zip(order, codes or (0,) * len(order), strict=True))
            output = (process.stdout + process.stderr).decode("utf-8", errors="replace")
            for event, data in (("dsp", dsp_output), ("replay", replay_output)):
                if event in order and data:
                    require(data.encode("ascii") in process.stdout
                            and f"{event} fixture stderr".encode("ascii") in process.stderr,
                            f"{label}: lost native {event} output\n{output}")
            require(events == expected and (process.returncode != 0) == (diagnostic is not None)
                    and (not codes or process.returncode == codes[-1])
                    and (diagnostic is None or diagnostic in output),
                    f"{label}: exit={process.returncode} trace={events} expected={expected}\n{output}")
            print(f"{label}: exit {process.returncode}, ordered events {order}")

        check("missing build root", (), diagnostic="not found under build -- build first")
        (root / "build").mkdir()
        check("empty build root", (), diagnostic="not found under build -- build first")
        for executable in (dsp, state):
            executable.parent.mkdir(parents=True)
            shutil.copyfile(fixtures[0], executable)
        check("unique Release paths", ORDER)
        for executable in (dsp, state):
            wrong = executable.parent.with_name("Debug") / executable.name
            wrong.parent.mkdir()
            shutil.copyfile(executable, wrong)
            check(f"visible duplicate {executable.name}", (), diagnostic="is ambiguous -- found 2")
            executable.unlink()
            check(f"unique Debug {executable.name}", (), diagnostic="Expected configured Release test")
            wrong.rename(executable)

        for name, duplicate in (("AA unreadable", False), ("ZZ unreadable", True)):
            folder = root / "build" / name
            folder.mkdir()
            if duplicate:
                shutil.copyfile(state, folder / state.name)
            with denied(folder, "RD", sid, root):
                try:
                    list(folder.iterdir())
                except PermissionError as error:
                    require(error.winerror == 5, f"Expected an access-denied traversal: {error}")
                else:
                    raise RuntimeError(f"Directory enumeration unexpectedly succeeded: {folder}")
                check(f"incomplete traversal {name}", (), diagnostic="search did not complete under build")
            shutil.rmtree(folder)

        check("DSP CRLF", ORDER, dsp_output=DSP_OK.replace("\n", "\r\n"))
        for label, output in (
                ("silent", ""),
                ("State only", "Anamorph state-compatibility self-tests\n23 checks, 0 failure(s)\n"),
                ("focused summary", SUMMARY),
                ("zero checks", DSP_OK.replace("23", "0")),
                ("reordered", BANNER + PASSED + SUMMARY),
                ("missing pass", BANNER + SUMMARY),
                ("truncated pass", DSP_OK[:-1]),
                ("duplicate summary", BANNER + SUMMARY + SUMMARY + PASSED),
                ("stale result", DSP_OK + BANNER),
                ("conflicting result", DSP_OK + "23 checks, 1 failures\n"),
                ("explicit failure", BANNER + "[FAIL] check\n" + SUMMARY + PASSED),
                ("late failure", DSP_OK + "TESTS FAILED\n")):
            check("DSP " + label, ORDER[:1], diagnostic="dsp completion:", dsp_output=output)
        check("DSP exit 23 without completion", ORDER[:1], (23,), diagnostic="dsp completion:",
              control={"ANAMORPH_LAUNCH_DSP_EXIT": "1"}, dsp_output="")
        check("DSP exit 23", ORDER[:1], (23,), diagnostic="",
              control={"ANAMORPH_LAUNCH_DSP_EXIT": "1"})
        check("State dispatcher exit 17", ORDER[:2], (0, 17), diagnostic="",
              control={"ANAMORPH_LAUNCH_STATE_DISPATCH_EXIT": "1"})
        check("State child exit 19", ORDER[:3], (0, 0, 19), diagnostic="",
              control={"ANAMORPH_LAUNCH_STATE_CHILD_EXIT": "1"})
        check("replay CRLF", ORDER, replay_output=REPLAY_OK.replace("\n", "\r\n"))
        for label, output in (
                ("silent", ""),
                ("custody only", CUSTODY),
                ("DSP only", DSP_OK),
                ("zero checks", REPLAY_OK.replace("7 ", "0 ", 1)),
                ("failed checks", REPLAY_OK.replace("0 failures", "1 failures")),
                ("wrong configuration", REPLAY_OK.replace("/128", "/64")),
                ("truncated", REPLAY_OK[:-1]),
                ("duplicate", REPLAY_OK + REPLAY_OK),
                ("conflicting", CUSTODY + REPLAY_OK),
                ("late failure", REPLAY_OK + "Win32 Save replay failed at check 12: control\n")):
            check("replay " + label, ORDER, diagnostic="replay completion:", replay_output=output)
        check("replay exit 77", ORDER, (0, 0, 0, 77), diagnostic="Win32 peer replay blocked",
              control={"ANAMORPH_LAUNCH_REPLAY_EXIT": "77"}, replay_output="")
        check("replay exit 27 with completion", ORDER, (0, 0, 0, 27), diagnostic="",
              control={"ANAMORPH_LAUNCH_REPLAY_EXIT": "27"})

        # Deny execution on the fixture only. Discovery and hashing can still read it.
        with denied(dsp, "X", sid, root):
            require(dsp.read_bytes() == fixtures[0].read_bytes(), "DSP fixture changed after permission setup")
            try:
                run([str(dsp)], root, env)
            except OSError as error:
                require(error.winerror == 5, f"Expected an access-denied native launch: {error}")
            else:
                raise RuntimeError("The denied fixture unexpectedly started")
            check("DSP launch denied", (), diagnostic="dsp launch failed: [WinError 5]")
        try:
            check("replay launch denied", ORDER[:3], diagnostic="replay launch failed: [WinError 5]",
                  control={"ANAMORPH_LAUNCH_DENY_REPLAY": sid})
        finally:
            run(["icacls", str(state), "/remove:d", f"*{sid}"], root, check=True)
        check("restored launch", ORDER)


if __name__ == "__main__":
    main()
