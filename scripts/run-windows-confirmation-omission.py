"""Build and replay one disposable native Win32 Save confirmation omission."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PIN = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
APPROVED = "66ea2d8f7a411514a59dc128c9f0a06bf7cc3a9ac8a987e976f75b6a543e7a45"
PATCH = Path("cmake/patches/juce-9.0.6-windows-ordered-confirmation.patch")
PREPARE = Path("cmake/PrepareJuceOverlay.cmake")
FIXTURE = Path("tests/editor_windows_return_key_tests.cpp")
MODULE = Path("modules/juce_gui_basics")
KEY = MODULE / "keyboard/juce_KeyPress.h"
PEER = MODULE / "native/juce_Windowing_windows.cpp"
ORDER = MODULE / "native/juce_WindowsOrderedConfirmation_windows.h"
EXPECTED_SAVE = "exactly one posted Return, click, capture, file write and metadata update closed the original dialog"
MUTATIONS = {
    "async-release": (PEER, "queued-main", EXPECTED_SAVE),
    "late-host-release": (PEER, "host-offer", EXPECTED_SAVE),
    "clear-unknown": (ORDER, "unknown-pair", "one unknown release could not discharge the other possible physical hold"),
}
PHASES = {
    "queuedRelease (window, mainReturn, keypadEnter,": "queued-main",
    "queuedRelease (window, keypadEnter, mainReturn,": "queued-keypad",
    "hostOfferAndReentry (window);": "host-offer",
    "unknownOpeningCustody (window, false);": "unknown-pair",
    "unknownOpeningCustody (window, true);": "explicit-reopen",
    "focusAndLifetime (window);": "focus-lifetime",
}
GIT_APPLY = ("-c", "core.whitespace=cr-at-eol", "apply", "--unidiff-zero", "--whitespace=error")
GIT_OVERRIDES = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_DEFAULT_HASH", "GIT_EXTERNAL_DIFF",
    "GIT_TEMPLATE_DIR", "GIT_NAMESPACE", "GIT_PREFIX",
}


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(content):
    return sha256(content).hexdigest()


def git(directory, *args):
    environment = {k: v for k, v in os.environ.items()
                   if not k.startswith("GIT_CONFIG") and k not in GIT_OVERRIDES}
    environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS="1")
    command = ["git", "--no-optional-locks", "-c", "core.autocrlf=false", "-c", "core.fsmonitor=false",
               "-c", "core.longpaths=true", "-C", directory, *args]
    return subprocess.check_output(command, env=environment)


def replace_one(content, original, replacement):
    if content.count(original) != 1:
        raise ValueError(f"Expected one source anchor: {original!r}")
    return content.replace(original, replacement, 1)


def crlf(text):
    return text.replace("\n", "\r\n").encode("ascii")


def mutate(original, mutation):
    if mutation == "async-release":
        anchor = crlf("        const auto bits = static_cast<unsigned> (flags);\n"
                      "        const auto bit = detail::WindowsReturnOrder::physicalBit")
        removed = crlf("        if (! down && getWindowsAsyncReturnDown())\n            return {};\n\n")
        return replace_one(original, anchor, removed + anchor)
    if mutation == "clear-unknown":
        return replace_one(original, b"            possibleOpeningKeys &= ~bit;",
                           b"            possibleOpeningKeys = 0;")
    result = replace_one(original,
        crlf("        // Establish ordered release custody before TranslateMessage or either\n"
             "        // PeekMessage can reenter dispatch or take the early return below.\n"
             "        auto confirmation = peer->admitWindowsConfirmation (msg.message, msg.wParam, msg.lParam);"),
        crlf("        // Omission control: admit releases only after the old translation path.\n"
             "        auto confirmation = (msg.message == WM_KEYDOWN || msg.message == WM_SYSKEYDOWN)\n"
             "                          ? peer->admitWindowsConfirmation (msg.message, msg.wParam, msg.lParam)\n"
             "                          : WindowsConfirmationOffer {};"))
    return replace_one(result,
        crlf("        return peer->doKeyUp (msg.wParam);"),
        crlf("        (void) peer->admitWindowsConfirmation (msg.message, msg.wParam, msg.lParam);\n"
             "        return peer->doKeyUp (msg.wParam);"))


def seed_vendor(tree, inputs):
    tree.mkdir()
    git(tree, "init", "--quiet", "--object-format=sha1", "--template=")
    for path, content in inputs.items():
        destination = tree / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    git(tree, "add", "--", *inputs)


def prepare(upstream, scratch, mutation, evidence):
    if git(upstream, "rev-parse", "HEAD").decode("ascii").strip() != PIN or git(
            upstream, "status", "--porcelain=v1").strip():
        raise ValueError("The JUCE input must be a clean checkout of the immutable pin")
    candidate, tree = git(ROOT, "show", "-s", "--format=%H %T", "HEAD").decode("ascii").split()
    overlay = git(ROOT, "show", f"{candidate}:{PATCH.as_posix()}")
    fixture = git(ROOT, "show", f"{candidate}:{FIXTURE.as_posix()}")
    if digest(overlay) != APPROVED:
        raise ValueError("The candidate must carry the approved Windows overlay")

    baseline = scratch / "approved.patch"
    baseline.write_bytes(overlay)
    inputs = {path: git(upstream, "show", f"{PIN}:{path.as_posix()}") for path in (KEY, PEER)}
    canonical = scratch / "canonical"
    seed_vendor(canonical, inputs)
    git(canonical, *GIT_APPLY, baseline)
    approved_files = {path: (canonical / path).read_bytes() for path in (KEY, PEER, ORDER)}
    path, phase, assertion = MUTATIONS[mutation]
    original = approved_files[path]
    changed = mutate(original, mutation)
    (canonical / path).write_bytes(changed)
    if path == ORDER:
        git(canonical, "add", "-N", "--", ORDER)
    delta = git(canonical, "diff", "--binary", "--no-ext-diff", "--no-textconv", "--unified=0", "--", path)
    marker = f"diff --git a/{path.as_posix()} b/{path.as_posix()}\n".encode("ascii")
    parts = re.split(rb"(?m)(?=^diff --git )", overlay)
    selected = [i for i, part in enumerate(parts) if part.startswith(marker)]
    if len(selected) != 1 or not delta.startswith(marker):
        raise ValueError("The replacement must contain exactly one approved vendor path")
    parts[selected[0]] = delta
    variant = b"".join(parts)
    variant_patch = evidence / "variant.patch"
    variant_patch.write_bytes(variant)
    verification = scratch / "verification"
    seed_vendor(verification, inputs)
    git(verification, *GIT_APPLY, "--check", variant_patch)
    git(verification, *GIT_APPLY, variant_patch)
    for file, content in approved_files.items():
        expected = changed if file == path else content
        if (verification / file).read_bytes() != expected:
            raise ValueError(f"The prepared variant did not preserve the expected bytes for {file}")
    receipt = {
        "utc": utc(), "candidate": candidate, "candidate_tree": tree, "juce": PIN, "mutation": mutation,
        "vendor_path": path.as_posix(), "original_vendor_file_sha256": digest(original),
        "variant_vendor_file_sha256": digest(changed), "original_patch_sha256": APPROVED,
        "variant_patch_sha256": digest(variant), "original_fixture_sha256": digest(fixture),
        "expected_phase": phase, "expected_assertion": assertion,
    }
    write_receipt(evidence, receipt)
    return receipt, variant


def verify_replay(code, log, mutation):
    phase, assertion = MUTATIONS[mutation][1:]
    phases = list(PHASES.values())
    observed = re.findall(rb"^Win32 control phase ([a-z-]+)\r?$", log, re.MULTILINE)
    expected = [name.encode("ascii") for name in phases[:phases.index(phase) + 1]]
    failures = re.findall(rb"^Win32 Save replay failed at check [1-9][0-9]*: ([^\r\n]+)\r?$", log, re.MULTILINE)
    if code == 77:
        raise ValueError("The owned HWND focus prerequisite failed before the native omission executed")
    if code != 1 or observed != expected or failures != [assertion.encode("ascii")]:
        raise ValueError(f"Expected exit 1 at {phase} with {assertion!r}; observed {code}, {observed!r}, {failures!r}")


def write_receipt(directory, receipt):
    (directory / "receipt.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=True) + "\n", encoding="ascii")


def run(command, log, directory, timeout=None):
    with log.open("wb") as stream:
        stream.write((json.dumps(list(map(str, command)), ensure_ascii=True) + "\n").encode("ascii"))
        stream.flush()
        result = subprocess.run(command, cwd=directory, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout,
                                check=False)
        stream.write(f"\nExecution exit {result.returncode}\n".encode("ascii"))
    return result.returncode


def replay_native(upstream, scratch, evidence, receipt, variant):
    project = scratch / "src"
    git(scratch, "clone", "--quiet", "--shared", "--no-checkout", "--template=", ROOT, project)
    git(project, "checkout", "--quiet", "--detach", receipt["candidate"])
    patch = project / PATCH
    fixture = project / FIXTURE
    if digest(patch.read_bytes()) != APPROVED or digest(fixture.read_bytes()) != receipt["original_fixture_sha256"]:
        raise ValueError("The disposable checkout changed the approved source bytes")
    patch.write_bytes(variant)
    helper = project / PREPARE
    binding = receipt["variant_patch_sha256"]
    helper.write_bytes(replace_one(helper.read_bytes(), APPROVED.encode("ascii"), binding.encode("ascii")))
    marked = fixture.read_bytes()
    for statement, phase in PHASES.items():
        anchor = f"        {statement}".encode("ascii")
        prefix = f'        std::puts ("Win32 control phase {phase}");\n'.encode("ascii")
        marked = replace_one(marked, anchor, prefix + anchor)
    fixture.write_bytes(marked)
    git(project, "add", "--", PATCH, PREPARE, FIXTURE)
    receipt["variant_tree"] = git(project, "write-tree").decode("ascii").strip()
    receipt["marked_fixture_sha256"] = digest(marked)
    (evidence / "variant.diff").write_bytes(git(project, "diff", "--cached", "--no-ext-diff", "--binary"))
    write_receipt(evidence, receipt)

    build = scratch / "bld"
    configure = ["cmake", "-S", project, "-B", build, "-A", "x64", "-DANAMORPH_BUILD_TESTS=ON",
                 "-DANAMORPH_BUILD_STANDALONE=OFF", f"-DANAMORPH_JUCE_PATH={upstream}"]
    if run(configure, evidence / "configure.log", project) != 0:
        raise ValueError("Disposable Windows configuration failed")
    prepared_identity = digest(f"{PIN}:{binding}".encode("ascii"))
    prepared = build / f"juce-windows-{prepared_identity}" / "juce-src/anamorph-effective-juce.txt"
    lines = prepared.read_text(encoding="ascii").splitlines()
    if len(lines) != 3 or lines[:2] != [PIN, binding] or not re.fullmatch(r"[0-9a-f]{64}", lines[2]):
        raise ValueError("The Windows preparation receipt did not select the intended omission")
    (evidence / prepared.name).write_bytes(prepared.read_bytes())
    if run(["cmake", "--build", build, "--config", "Release", "--target", "AnamorphStateTests"],
           evidence / "build.log", project) != 0:
        raise ValueError("Disposable Windows fixture build failed")
    binary = build / "AnamorphStateTests_artefacts/Release/AnamorphStateTests.exe"
    receipt.update(os=platform.platform(), cpu=platform.machine(), configuration="Release",
                   binary_sha256=digest(binary.read_bytes()), prepared_identity=lines,
                   replay_utc=utc(), scope="Test-owned Win32 editor at 48000 Hz, 128 frames, no audio device")
    write_receipt(evidence, receipt)
    replay = evidence / "replay.log"
    code = run([binary, "--editor-windows-return-key-probe"], replay, project, timeout=120)
    log = replay.read_bytes()
    receipt.update(replay_exit=code, replay_log_sha256=digest(log))
    write_receipt(evidence, receipt)
    sys.stdout.buffer.write(log)
    sys.stdout.buffer.flush()
    verify_replay(code, log, receipt["mutation"])
    print(f'{receipt["mutation"]}: exact native omission assertion failed with exit 1')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutation", required=True, choices=MUTATIONS)
    parser.add_argument("--juce", required=True, type=Path, help="clean, pinned JUCE checkout")
    parser.add_argument("--evidence", required=True, type=Path, help="new directory for the execution receipts")
    parser.add_argument("--prepare-only", action="store_true", help="verify the variant source on any platform")
    args = parser.parse_args()
    if not args.prepare_only and (sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}):
        parser.error("the native Win32 execution requires x64 Windows")
    try:
        upstream = args.juce.resolve(strict=True)
        evidence = args.evidence.resolve()
        if any(evidence.is_relative_to(path) for path in (ROOT, upstream)):
            raise ValueError("The evidence directory must be outside the two input repositories")
        evidence.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix="w261-", dir=os.environ.get("RUNNER_TEMP")) as directory:
            scratch = Path(directory).resolve()
            receipt, variant = prepare(upstream, scratch, args.mutation, evidence)
            if args.prepare_only:
                print(f"{args.mutation}: exact source applicability verified")
            else:
                replay_native(upstream, scratch, evidence, receipt, variant)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Windows omission control failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
