#!/usr/bin/env python3
"""Run Windows staging through its public checkpoint using disposable markers."""

from contextlib import contextmanager
import csv
import os
from pathlib import Path
import shutil
import sys
import tempfile
import textwrap

from windows_self_test_launch_tests import require, run


ROOT = Path(__file__).resolve().parents[1]
STAGE = "      - name: Stage Windows artifacts (VST3 + Standalone; PDBs separated)\n"
VST3 = Path("VST3/Anamorph.vst3/Contents/x86_64-win/Anamorph.vst3")
STANDALONE = Path("Standalone/Anamorph.exe")


def public_staging(workflow):
    require(workflow.count(STAGE) == 1, "Expected one Windows staging step")
    step = workflow.split(STAGE, 1)[1].split("\n      - ", 1)[0]
    require("        id: stage_windows\n" in step and "        shell: pwsh\n" in step,
            "Unexpected Windows staging runner")
    stage = step.split("        run: |\n", 1)[1]
    require(stage.count("          # 5) Retain each shipped image's linker PDB") == 1,
            "Expected the public checkpoint before debug symbol handling")
    public = stage.split("          # 5) Retain each shipped image's linker PDB", 1)[0]
    require(public.count('"public_ok=true"') == 1, "Expected one public staging checkpoint")
    return "$ErrorActionPreference = 'Stop'\n" + textwrap.dedent(public)


def marker(root, path, content=b"test-owned marker\n"):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)
    return file


def initialise(root, workflow, selector):
    marker(root, "stage.ps1", public_staging(workflow).encode("utf-8"))
    marker(root, "scripts/find-windows-vst3.ps1", selector.encode("utf-8"))
    marker(root, "packaging/windows/INSTALL.txt")


def invoke(root, env=None):
    output = root / "checkpoint"
    output.unlink(missing_ok=True)
    portfolio = root / "dist"
    if portfolio.exists():
        shutil.rmtree(portfolio)
    script = str(root / "stage.ps1").replace("'", "''")
    process = run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", f". '{script}'"], root,
                  dict(env or os.environ, GITHUB_OUTPUT=str(output)))
    checkpoint = output.read_text(encoding="utf-8-sig").splitlines() if output.exists() else []
    payloads = tuple(p.relative_to(portfolio).as_posix() for p in sorted(portfolio.rglob("*")) if p.is_file())
    return process, checkpoint, payloads


def check(root, label, expected_error=None, env=None):
    process, checkpoint, payloads = invoke(root, env)
    if expected_error is None:
        expected = {"Anamorph-Windows/Anamorph.exe", "Anamorph-Windows/INSTALL.txt",
                    "Anamorph-Windows/Anamorph.vst3/Contents/x86_64-win/Anamorph.vst3"}
        require(process.returncode == 0 and checkpoint == ["public_ok=true"]
                and set(payloads) == expected, f"{label}: valid staging failed: {process}, {checkpoint}, {payloads}")
    else:
        require(process.returncode != 0 and expected_error in process.stderr
                and checkpoint == [] and payloads == (),
                f"{label}: invalid staging advanced: {process}, {checkpoint}, {payloads}")
    print(f"{label}: exit {process.returncode}, public checkpoint {checkpoint}, copied {len(payloads)}")


@contextmanager
def lost_traversal(root, selector, selected):
    sid = next(csv.reader(run(["whoami", "/user", "/fo", "csv", "/nh"], root,
                              check=True).stdout.splitlines()))[-1]
    require(sid.startswith("S-1-"), "Expected the test process's Windows account SID")
    hidden = marker(root / "build" / "ZZ unreadable", selected)
    folder = hidden.parent
    if selected == VST3:
        # Keep the hidden bundle nested under a deliberately unreadable child.
        folder = root / "build" / "ZZ unreadable"
    hook = root / "scripts/find-windows-vst3.ps1"
    env = dict(os.environ, ANAMORPH_FIXTURE_DIR=str(folder), ANAMORPH_FIXTURE_SID=sid)
    if selected == STANDALONE:
        # Delay the owned directory's ACL change until the real VST3 finder
        # has completed. The Standalone search then sees the native failure.
        hook.write_text(selector + "\n" + r"""
$FixtureVst3Resolver = ${function:Get-AnamorphVst3Bundle}
function Get-AnamorphVst3Bundle {
    param([string]$BuildRoot)
    $bundle = & $FixtureVst3Resolver -BuildRoot $BuildRoot
    & icacls $env:ANAMORPH_FIXTURE_DIR /deny "*$($env:ANAMORPH_FIXTURE_SID):(RD)" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Fixture could not deny the Standalone traversal' }
    return $bundle
}
""", encoding="utf-8")
    else:
        run(["icacls", str(folder), "/deny", f"*{sid}:(RD)"], root, check=True)
    try:
        yield env
        try:
            list(folder.iterdir())
        except PermissionError as error:
            require(error.winerror == 5, f"Expected access-denied filesystem traversal: {error}")
        else:
            raise RuntimeError(f"Fixture did not prove the traversal failure at {folder}")
    finally:
        run(["icacls", str(folder), "/remove:d", f"*{sid}"], root, check=True)
        hook.write_text(selector, encoding="utf-8")
        shutil.rmtree(root / "build" / "ZZ unreadable")


def verify_staging(root, workflow, selector):
    initialise(root, workflow, selector)
    check(root, "missing build tree", "Built Anamorph.vst3 module not found")
    marker(root / "build/Debug", "VST3/Anamorph.vst3/desktop.ini")
    check(root, "configure-only VST3", "Built Anamorph.vst3 module not found")
    marker(root / "build/Release", VST3)
    check(root, "missing Standalone", "expected exactly one Standalone Anamorph.exe, found 0")
    marker(root / "build/Release", STANDALONE)
    check(root, "valid Release staging")
    for path, diagnostic in ((VST3, "Anamorph.vst3 is ambiguous"),
                             (STANDALONE, "expected exactly one Standalone Anamorph.exe, found 2")):
        duplicate = marker(root / "build/Debug", path)
        check(root, f"visible duplicate {path.name}", diagnostic)
        duplicate.unlink()
    with lost_traversal(root, selector, VST3) as env:
        check(root, "unreadable VST3 subtree", "Anamorph.vst3 search did not complete", env)
    with lost_traversal(root, selector, STANDALONE) as env:
        check(root, "unreadable Standalone subtree after valid VST3 selection",
              "Standalone Anamorph.exe search did not complete", env)
    check(root, "restored Release staging")


def main():
    require(sys.platform == "win32", "The staging discovery test requires native Windows")
    workflow = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    selector = (ROOT / "scripts/find-windows-vst3.ps1").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="anamorph-product-discovery-") as temporary:
        root = Path(temporary) / "checkout with [spaces] & punctuation"
        verify_staging(root, workflow, selector)


if __name__ == "__main__":
    main()
