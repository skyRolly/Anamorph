"""Build and execute one disposable native AppKit Save confirmation omission."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PIN = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
PATCH = Path("cmake/patches/juce-9.0.6-darwin-ordered-confirmation.patch")
PREPARE = Path("cmake/PrepareJuceOverlay.cmake")
MODULES = Path("modules/juce_gui_basics")
KEY = MODULES / "keyboard/juce_KeyPress.h"
PEER = MODULES / "native/juce_NSViewComponentPeer_mac.mm"
ORDERED = MODULES / "native/juce_DarwinOrderedConfirmation_mac.h"
FIXTURE = Path("tests/editor_darwin_return_key_tests.mm")
MUTATIONS = {
    "omit-traversal": (
        b"                if (owner->shouldDeferConfirmationEquivalent (ev))\r\n"
        b"                    return NO;\r\n\r\n",
        b"",
        "the unrelated equivalent peer declined before delivering to the focused Save field",
    ),
    "relax-receiver": (
        b"        if (ev == detail::darwinReplayEvent)\r\n",
        b"        if (ev != nil)\r\n",
        "the actual receiver rejected confirmation with no callback, write, metadata or state change",
    ),
}


def output(command, cwd=None):
    return subprocess.check_output(command, cwd=cwd)


def git(directory, *args):
    return output(["git", "-C", directory, *args])


def commit(directory, subject):
    git(directory, "-c", "core.hooksPath=/dev/null", "-c", "user.name=AppKit omission fixture",
        "-c", "user.email=fixture@example.invalid", "commit", "--no-gpg-sign", "-qm", subject)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def receiver_fixture(content):
    # Keep the actual two-peer receiver and its seeded dirty preset. Establish
    # the released physical state without a preceding successful Save.
    start = b"        const auto accept = [&] {\n"
    end = b'    };\n\n    run (first, second, mainReturn, "Darwin same-window Return z");\n'
    if content.count(start) != 1 or content.count(end) != 1:
        raise ValueError("Expected one same-window case in the receiver omission fixture")
    begin = content.index(start)
    finish = content.index(end, begin)
    rejection = b'''        const juce::Component::SafePointer<juce::TextEditor> field (receiver.nameField);
        field->setText (name, false);
        test.require (field->getText() == name && receiver.processor.getPresets().isDirty(),
                      "the actual receiver has the exact seeded name and a dirty parameter edit");
        const auto baseline = bytes (test, file);
        const auto effects = receiver.effects();
        const auto state = receiver.state();
        const auto previousFresh = witness.fresh;
        const auto previousReturns = witness.returns;
        const auto previousReleases = witness.releases;
        up (test, receiver, mainReturn, true);
        test.require (witness.releases == previousReleases + 1, "the focused field observed trusted main Return release");
        up (test, receiver, keypadEnter, true);
        test.require (witness.releases == previousReleases + 2, "the focused field observed trusted keypad Enter release");
        test.require (host.get().isKeyWindow && host.get().firstResponder == b
                      && receiver.editor().getPeer()->isFocused()
                      && field != nullptr && field->hasKeyboardFocus (false) && field->isShowing()
                      && witness.returns == previousReturns && witness.fresh == previousFresh,
                      "the actual receiver stayed focused through both releases without a Return press");
        route (test.keyEvent (b, key, true), false);
        test.saveFence();
        const auto [oldReturn, oldClick, oldCapture, oldWrite, oldMeta] = effects;
        const auto oneSave = std::tuple { oldReturn + 1, oldClick + 1, oldCapture + 1, oldWrite + 1, oldMeta + 1 };
        if (witness.fresh != previousFresh)
            test.waitFor ([&] { return receiver.effects() == oneSave && field != nullptr && ! field->isShowing(); },
                          "the relaxed receiver completed one actual unauthorized Save");
        const auto [returned, clicked, captured, written, published] = receiver.effects();
        const auto sameFile = bytes (test, file) == baseline;
        const auto sameState = receiver.state() == state;
        std::printf ("AppKit unproved receiver: key=0x%02x releases=%d fresh=%d return=%d click=%d capture=%d write=%d metadata=%d file-unchanged=%d state-unchanged=%d\\n",
                     static_cast<unsigned> (key), witness.releases - previousReleases, witness.fresh - previousFresh,
                     returned - oldReturn, clicked - oldClick, captured - oldCapture, written - oldWrite,
                     published - oldMeta, sameFile, sameState);
        test.require (witness.fresh == previousFresh && receiver.effects() == effects && sameState && sameFile
                      && receiver.processor.getPresets().isDirty()
                      && field != nullptr && field->isShowing() && field->hasKeyboardFocus (false) && field->getText() == name
                      && unrelated.effects() == unrelatedEffects && unrelated.state() == unrelatedState,
                      "the actual receiver rejected confirmation with no callback, write, metadata or state change");
'''
    return content[:begin] + rejection + content[finish:]


def prepare_variant(scratch, upstream, mutation, candidate):
    project = scratch / "project"
    vendor = scratch / "overlay-inputs"
    vendor.mkdir()
    git(scratch, "clone", "--quiet", "--shared", "--no-checkout", ROOT, project)
    git(project, "config", "--local", "core.autocrlf", "false")
    git(project, "checkout", "--quiet", "--detach", candidate)
    original_hash = digest(project / PATCH)

    git(vendor, "init", "-q", "--object-format=sha1")
    git(vendor, "config", "--local", "core.autocrlf", "false")
    for path in (KEY, PEER):
        target = vendor / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(upstream, "show", f"{PIN}:{path.as_posix()}"))
    git(vendor, "add", "--", KEY, PEER)
    commit(vendor, "Bind the original pinned Darwin peer patch inputs")
    git(vendor, "-c", "core.whitespace=cr-at-eol", "apply", "--unidiff-zero",
        "--whitespace=error", project / PATCH)

    original, replacement, _ = MUTATIONS[mutation]
    peer = vendor / PEER
    text = peer.read_bytes()
    if text.count(original) != 1:
        raise ValueError(f"Expected one applied Darwin peer anchor for {mutation}")
    peer.write_bytes(text.replace(original, replacement, 1))
    git(vendor, "add", "-N", "--", ORDERED)
    git(vendor, "-c", "core.whitespace=cr-at-eol", "diff", "--check")
    (project / PATCH).write_bytes(git(vendor, "diff", "--binary", "--no-ext-diff", "--unified=0"))
    variant_hash = digest(project / PATCH)

    destination = project / PREPARE
    pattern = rb"(set\(patch_name juce-9\.0\.6-darwin-ordered-confirmation\.patch\)\n +set\(patch_hash )([0-9a-f]{64})\)"
    content = destination.read_bytes()
    matches = list(re.finditer(pattern, content))
    if len(matches) != 1 or matches[0][2].decode("ascii") != original_hash:
        raise ValueError("Expected the exact original Darwin patch checksum in the preparation source")
    destination.write_bytes(content[:matches[0].start(2)] + variant_hash.encode("ascii") + content[matches[0].end(2):])

    if mutation == "relax-receiver":
        fixture = project / FIXTURE
        fixture.write_bytes(receiver_fixture(fixture.read_bytes()))
        git(project, "add", "--", FIXTURE)
    git(project, "add", "--", PREPARE, PATCH)
    commit(project, f"Apply the disposable Darwin {mutation} control")
    return project, original_hash, variant_hash


def retain_run(command, cwd, log):
    line = "$ " + shlex.join(map(str, command))
    with log.open("wb") as handle:
        handle.write((line + "\n").encode("utf-8"))
        handle.flush()
        print(line, flush=True)
        result = subprocess.run(command, cwd=cwd, stdout=handle, stderr=subprocess.STDOUT, check=False)
        handle.write(f"Execution exit {result.returncode}\n".encode("ascii"))
    with log.open("rb") as handle:
        for line in handle:
            sys.stdout.buffer.write(line)
    sys.stdout.buffer.flush()
    return result.returncode


def verify_replay(code, log, mutation):
    failures = re.findall(rb"^AppKit Save replay failed at check \d+: ([^\r\n]+)\r?$", log, re.MULTILINE)
    expected = MUTATIONS[mutation][2]
    if code != 1 or failures != [expected.encode("ascii")]:
        raise ValueError(f"Expected exit 1 solely at {expected!r}; observed exit {code} and {failures!r}")
    if mutation == "relax-receiver":
        effects = re.findall(rb"^AppKit unproved receiver: ([^\r\n]+)\r?$", log, re.MULTILINE)
        required = (rb"key=0x(?:24|4c) releases=2 fresh=1 return=1 click=1 capture=1 write=1 metadata=1 "
                    rb"file-unchanged=0 state-unchanged=[01]")
        if len(effects) != 1 or not re.fullmatch(required, effects[0]):
            raise ValueError(f"The native receiver omission did not witness one unauthorized Save: {effects!r}")
    return expected


def execute(architecture, mutation, upstream, evidence):
    candidate = git(ROOT, "rev-parse", "HEAD").decode("ascii").strip()
    if git(upstream, "rev-parse", "HEAD").decode("ascii").strip() != PIN or git(
            upstream, "--no-optional-locks", "status", "--porcelain=v1").strip():
        raise ValueError("The JUCE input must be a clean Git checkout at the pinned commit")
    with tempfile.TemporaryDirectory(prefix="darwin-save-omission-", dir=os.environ.get("RUNNER_TEMP")) as directory:
        scratch = Path(directory).resolve()
        project, original_hash, variant_hash = prepare_variant(scratch, upstream, mutation, candidate)
        variant = git(project, "show", "-s", "--format=%H %T %P").decode("ascii").strip()
        original_fixture = git(ROOT, "show", f"{candidate}:{FIXTURE.as_posix()}")
        expected_fixture = receiver_fixture(original_fixture) if mutation == "relax-receiver" else original_fixture
        fixture_hash = digest(project / FIXTURE)
        if fixture_hash != sha256(expected_fixture).hexdigest():
            raise ValueError("The disposable variant changed the expected native fixture")
        if mutation == "relax-receiver":
            fixture_identity = (f"Original fixture SHA-256 {sha256(original_fixture).hexdigest()}\n"
                                f"Effective receiver fixture SHA-256 {fixture_hash}\n")
        else:
            fixture_identity = f"Unchanged fixture SHA-256 {fixture_hash}\n"
        (evidence / "source.txt").write_text(
            f"UTC {datetime.now(timezone.utc).isoformat()}\nArchitecture {architecture}\nMutation {mutation}\n"
            f"Candidate {candidate}\nVariant commit tree parent {variant}\nImmutable JUCE {PIN}\n"
            f"Original patch SHA-256 {original_hash}\nVariant patch SHA-256 {variant_hash}\n"
            + fixture_identity, encoding="ascii")
        (evidence / "variant.diff").write_bytes(git(project, "show", "--format=", "--binary", "HEAD"))

        build = scratch / "build"
        options = ["cmake", "-S", project, "-B", build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
                   "-DANAMORPH_BUILD_TESTS=ON", "-DANAMORPH_BUILD_STANDALONE=OFF",
                   f"-DANAMORPH_JUCE_PATH={upstream}", f"-DCMAKE_OSX_ARCHITECTURES={architecture}"]
        if retain_run(options, project, evidence / "configure.log") != 0:
            raise ValueError("Disposable AppKit variant configuration failed")
        receipt = build / f"juce-darwin-{PIN}-{variant_hash}" / "juce-src/anamorph-effective-juce.txt"
        identities = receipt.read_text(encoding="ascii").splitlines()
        if len(identities) != 3 or identities[:2] != [PIN, variant_hash] or not re.fullmatch(r"[0-9a-f]{64}", identities[2]):
            raise ValueError("Prepared Darwin source receipt does not match the variant")
        (evidence / receipt.name).write_bytes(receipt.read_bytes())

        if retain_run(["cmake", "--build", build, "--target", "AnamorphStateTests"], project, evidence / "build.log") != 0:
            raise ValueError("Disposable AppKit variant build failed")
        binary = build / "AnamorphStateTests_artefacts/Release/AnamorphStateTests"
        binary_arch = output(["lipo", "-archs", binary]).decode("ascii").strip()
        if binary_arch != architecture:
            raise ValueError(f"Expected one {architecture} slice, observed {binary_arch!r}")
        (evidence / "binary.txt").write_text(f"Architecture {binary_arch}\nSHA-256 {digest(binary)}\n", encoding="ascii")

        replay = evidence / "replay.log"
        code = retain_run([sys.executable, "scripts/run-darwin-key-probe.py", binary], project, replay)
        expected = verify_replay(code, replay.read_bytes(), mutation)
        print(f"{architecture} {mutation}: expected native assertion failed with exit 1: {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--architecture", required=True, choices=("arm64", "x86_64"))
    parser.add_argument("--mutation", required=True, choices=MUTATIONS)
    parser.add_argument("--juce", required=True, type=Path, help="clean checkout of the pinned JUCE source")
    parser.add_argument("--evidence", required=True, type=Path, help="new directory for provenance and control logs")
    args = parser.parse_args()
    if sys.platform != "darwin" or platform.machine() != args.architecture:
        parser.error("the selected native macOS architecture is required")
    try:
        if output(["sysctl", "-in", "sysctl.proc_translated"]).strip() not in (b"", b"0"):
            raise ValueError("Translated execution cannot qualify the native Intel control")
        evidence = args.evidence.resolve()
        evidence.mkdir(parents=True)
        execute(args.architecture, args.mutation, args.juce.resolve(strict=True), evidence)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Darwin omission control failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
