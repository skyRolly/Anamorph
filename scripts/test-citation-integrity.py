#!/usr/bin/env python3
"""Exercise citation CLI path and repair guarantees in disposable repositories."""

import errno
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile


CHECKER = Path(sys.argv[1]).resolve()
SOURCE_ROOT = CHECKER.parent.parent
spec = importlib.util.spec_from_file_location("citation_integrity_subject", CHECKER)
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)
ENV = subject.fixture_environment(os.environ)
ENV["PYTHONIOENCODING"] = "utf-8:strict"
CASES = 0


def check(label, got, expected):
    global CASES
    CASES += 1
    if got != expected:
        raise AssertionError(f"{label}: got {got!r}, expected {expected!r}")


def command(args, cwd, *, env=None, expected=0, marker=None, timeout=30):
    result = subprocess.run(args, cwd=cwd, env=env or ENV, capture_output=True,
                            text=True, encoding="utf-8", errors="strict", timeout=timeout)
    label = " ".join(str(arg) for arg in args[-3:])
    if result.returncode != expected:
        print("\n".join(line for line in result.stdout.splitlines()
                        if "UNMAPPABLE" in line or "ANCHOR COUNT" in line), file=sys.stderr)
        print(result.stdout[-4000:] + result.stderr[-4000:], file=sys.stderr)
    check(f"{label} exit", result.returncode, expected)
    if marker is not None:
        check(f"{label} diagnostic {marker}", marker in result.stdout + result.stderr, True)
    return result


def git(repo, *args):
    return command(["git", *args], repo).stdout.strip()


def commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=Citation Integrity", "-c", "user.email=citation@example.invalid",
        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
        "commit", "--quiet", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def fixture(directory):
    repo = Path(directory)
    repo.mkdir()
    subject.copy_fixture_sources(repo, set(subject.TRACKED) | set(subject.GLOSS_CHECKED_DOCS),
                                 source_root=SOURCE_ROOT)
    git(repo, "init", "-q")
    return repo


def cli(repo, mode, base, *, expected=0, marker=None, env=None, timeout=30):
    return command([sys.executable, str(CHECKER), mode, "--base", base], repo,
                   env=env, expected=expected, marker=marker, timeout=timeout)


def source_with_marker(repo, name, marker):
    path = repo / name
    data = path.read_bytes()
    if not data.endswith(b"\n"):
        data += b"\n"
    data += marker + b"\n"
    path.write_bytes(data)
    return path, data, len(data.splitlines())


def prepend_to_marker(path, original, marker, insertion=b"// inserted fixture line\n"):
    check("fixture marker appears once", original.count(marker + b"\n"), 1)
    path.write_bytes(original.replace(marker + b"\n", insertion + marker + b"\n", 1))


def pathspec_fixture_names(platform):
    """Keep literal brackets everywhere; use other metacharacters on POSIX."""
    names = ["docs/cafe-\u00e9-[meta].md"]
    if platform == "posix":
        names.append("docs/cafe-\u00e9-[*]?.md")
    return names


def path_controls(root, *, fixture_platform=None):
    repo = fixture(root / "paths")
    windows_names = pathspec_fixture_names("nt")
    check("Windows pathspec fixture keeps literal brackets",
          all("[" in name and "]" in name for name in windows_names), True)
    check("Windows pathspec fixture excludes forbidden filename characters",
          all(name.startswith("docs/") and bool(name[5:])
              and not any(ch in '<>:"/\\|?*' or ord(ch) < 32 for ch in name[5:])
              and not name[5:].endswith((" ", "."))
              for name in windows_names), True)
    check("Windows pathspec fixture is present", len(windows_names), 1)
    check("POSIX pathspec fixture keeps wildcard metacharacters",
          any("*" in name and "?" in name for name in pathspec_fixture_names("posix")), True)
    print("check-citations: platform-compatible pathspec fixture names passed.")
    native_metanames = [subject.filesystem_path(name)
                        for name in pathspec_fixture_names(fixture_platform or os.name)]
    for native_metaname in native_metanames:
        (repo / native_metaname).write_bytes(b"Existing document.\n")
    drift = repo / "docs/z-integrity-drift.md"
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:10`.\n")
    base = commit(repo, "Path baseline")
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")

    if os.name == "posix":
        raw_root = os.fsencode(repo)
        raw_names = (b"worklogs/excluded-\xe9.bin", b"worklogs/excluded-\xe9.md",
                     b"misc/excluded-\xe9.bin")
        for name in raw_names:
            full = os.path.join(raw_root, name)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as output:
                output.write(b"excluded\n")
        command([b"git", b"add", b"-f", b"--", *raw_names], repo)
        cli(repo, "--check", base, marker="anchor(s) still point at the same text")
        drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:1`.\n")
        cli(repo, "--check", base, expected=1, marker="docs/z-integrity-drift.md")
        drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:10`.\n")
        bad = b"docs/selected-\xe9.md"
        with open(os.path.join(raw_root, bad), "wb") as output:
            output.write(b"selected\n")
        command([b"git", b"add", b"--", bad], repo)
        cli(repo, "--check", base, expected=2, marker="invalid UTF-8")
        command([b"git", b"rm", "--quiet", "--cached", "--", bad, *raw_names], repo)
        os.unlink(os.path.join(raw_root, bad))
        for name in raw_names:
            os.unlink(os.path.join(raw_root, name))

        native_bytes = os.path.join(raw_root, b"native-\xe9")
        os.mkdir(native_bytes)
        native = Path(os.fsdecode(native_bytes))
        command(["git", "-C", native, "init", "-q"], repo)
        original = subject.filesystem_path
        def conversion_guard(value):
            if isinstance(value, Path):
                raise AssertionError("native Path was converted as a Git path")
            return original(value)
        try:
            subject.filesystem_path = conversion_guard
            result = subject.git_process("-C", native, "rev-parse", "--show-toplevel", env=ENV)
            check("native Git path exit", result.returncode, 0)
            check("native path bytes passed to Git", result.stdout.rstrip(b"\n"), native_bytes)
        finally:
            subject.filesystem_path = original

    for index, name in enumerate(("docs/space name.md", "docs/tab\tname.md", "docs/new\nline.md")):
        path = repo / name
        try:
            path.write_bytes(b"valid selected document\n")
            git(repo, "add", "--", name)
        except (OSError, subprocess.SubprocessError):
            if os.name == "nt" and index > 0:
                continue
            raise
        cli(repo, "--check", base, marker="anchor(s) still point at the same text")
        path.write_bytes(b"invalid selected document \xff\n")
        cli(repo, "--check", base, expected=2, marker="invalid UTF-8")
        path.write_bytes(b"valid selected document\n")
        git(repo, "rm", "--quiet", "--cached", "--", name)
        path.unlink()

    new = repo / "docs/a-new-missing.md"
    new.write_bytes(b"valid new document\n")
    git(repo, "add", "--", str(new.relative_to(repo)))
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    new.write_bytes(b"malformed \xff\n")
    cli(repo, "--check", base, expected=2, marker="invalid UTF-8")
    new.unlink()
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:1`.\n")
    cli(repo, "--check", base, expected=1, marker="docs/z-integrity-drift.md")
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:10`.\n")
    git(repo, "rm", "--quiet", "--cached", "--", str(new.relative_to(repo)))
    drift.unlink()
    cli(repo, "--check", base, expected=2, marker="z-integrity-drift.md")
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:10`.\n")

    hookdir = repo / "hook"
    hookdir.mkdir()
    (hookdir / "sitecustomize.py").write_text('''import os, subprocess, sys
original = subprocess.Popen
class Fault(original):
 def __init__(self, args, *a, **kw):
  if isinstance(args, (list, tuple)) and len(args) > 2 and os.fsdecode(args[0]).endswith("git"):
   if args[1] == "show" and os.fsdecode(args[2]).endswith(os.environ.get("CITATION_CONTROL_PATH", "never")):
    args = [sys.executable, "-c", "import sys;sys.stderr.buffer.write(b'localized '+bytes([227]));sys.exit(37)"]
   elif args[1] == "ls-tree" and os.environ.get("CITATION_CONTROL_TREE") == "fail":
    args = [sys.executable, "-c", "import sys;sys.stderr.buffer.write(b'localized '+bytes([227]));sys.exit(42)"]
  super().__init__(args, *a, **kw)
subprocess.Popen = Fault
''', encoding="ascii")
    for native_metaname in native_metanames:
        for key in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
            env = dict(ENV, PYTHONPATH=hookdir.name, CITATION_CONTROL_PATH=native_metaname)
            env[key] = "1"
            cli(repo, "--check", base, env=env, expected=2, marker=r"Git command failed (37): localized \xe3")
        env = dict(ENV, PYTHONPATH=hookdir.name, CITATION_CONTROL_PATH=native_metaname)
        cli(repo, "--check", base, env=env, expected=2, marker=r"Git command failed (37): localized \xe3")
    cli(repo, "--check", "no/such/revision", expected=2, marker="Git command failed")
    new.write_bytes(b"new entry with no working copy\n")
    git(repo, "add", "--", str(new.relative_to(repo)))
    new.unlink()
    cli(repo, "--check", base, env=dict(ENV, PYTHONPATH=hookdir.name, CITATION_CONTROL_TREE="fail"),
        expected=2, marker=r"Git command failed (42): localized \xe3")
    git(repo, "rm", "--quiet", "--cached", "--", str(new.relative_to(repo)))
    new.write_bytes(b"valid new document\n")
    git(repo, "add", "--", str(new.relative_to(repo)))
    for key in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
        cli(repo, "--check", base, env=dict(ENV, **{key: "1"}),
            marker="anchor(s) still point at the same text")
    if os.name == "posix":
        new.chmod(0)
        if not os.access(new, os.R_OK):
            cli(repo, "--check", base, expected=2, marker="a-new-missing.md")
        new.chmod(0o644)
    git(repo, "rm", "--quiet", "--cached", "--", str(new.relative_to(repo)))
    new.unlink()

    if hasattr(os, "symlink"):
        sentinel = root / "outside-sentinel.md"
        sentinel.write_bytes(b"external sentinel\n")
        selected = repo / "docs/a-selected.md"
        selected.write_bytes(b"index file\n")
        git(repo, "add", "--", str(selected.relative_to(repo)))
        selected.unlink()
        try:
            selected.symlink_to(sentinel)
        except OSError:
            if os.name != "nt":
                raise
        else:
            for mode in ("--check", "--fix"):
                cli(repo, mode, base, expected=2, marker="selected path traverses a link")
            check("external sentinel unchanged", sentinel.read_bytes(), b"external sentinel\n")
            selected.unlink(); selected.symlink_to(drift)
            cli(repo, "--check", base, expected=2, marker="selected path traverses a link")
            selected.unlink(); selected.symlink_to(root / "absent")
            cli(repo, "--check", base, expected=2, marker="selected path traverses a link")
            selected.unlink()
            if hasattr(os, "mkfifo"):
                os.mkfifo(selected)
                cli(repo, "--check", base, expected=2, marker="not a regular file", timeout=15)
                selected.unlink()
        git(repo, "rm", "--quiet", "--cached", "--", str(selected.relative_to(repo)))

        parent = repo / "docs/linked-parent"
        parent.mkdir()
        child = parent / "child.md"
        child.write_bytes(b"index file\n")
        git(repo, "add", "--", str(child.relative_to(repo)))
        child.unlink(); parent.rmdir()
        external = root / "external-parent"; external.mkdir()
        (external / "child.md").write_bytes(b"external parent sentinel\n")
        try:
            parent.symlink_to(external, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
        else:
            cli(repo, "--check", base, expected=2, marker="selected path traverses a link")
            check("parent sentinel unchanged", (external / "child.md").read_bytes(), b"external parent sentinel\n")
            parent.unlink()
        git(repo, "rm", "--quiet", "--cached", "--", "docs/linked-parent/child.md")

        excluded = repo / "worklogs/outside-link.md"; excluded.parent.mkdir(exist_ok=True)
        try:
            excluded.symlink_to(sentinel)
        except OSError:
            if os.name != "nt":
                raise
        else:
            git(repo, "add", "-f", "--", "worklogs/outside-link.md")
            cli(repo, "--check", base, marker="anchor(s) still point at the same text")
            cli(repo, "--fix", base, marker="verifying the resulting tree")
            check("excluded link sentinel unchanged", sentinel.read_bytes(), b"external sentinel\n")
            git(repo, "rm", "--quiet", "--cached", "--", "worklogs/outside-link.md")
            excluded.unlink()

        for name in ("src/dsp/ScopeBuffer.h", "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md"):
            path = repo / name; content = path.read_bytes(); path.unlink()
            try:
                path.symlink_to(sentinel)
            except OSError:
                path.write_bytes(content)
                if os.name != "nt":
                    raise
            else:
                cli(repo, "--check", base, expected=2, marker=name)
                cli(repo, "--fix", base, expected=2, marker=name)
                if name == "src/dsp/ScopeBuffer.h":
                    previous_cwd = os.getcwd()
                    try:
                        os.chdir(repo)
                        try:
                            subject.copy_fixture_sources(root / "linked-copy", [name], source_root=repo)
                        except OSError as error:
                            check("fixture copy rejects a selected source link", error.errno, errno.ELOOP)
                        else:
                            check("fixture copy rejects a selected source link", False, True)
                    finally:
                        os.chdir(previous_cwd)
                path.unlink(); path.write_bytes(content)
            check(f"{name} sentinel unchanged", sentinel.read_bytes(), b"external sentinel\n")
    print("check-citations: selected path and pathspec controls passed.")


def byte_repair_controls(root):
    repo = fixture(root / "bytes")
    scope, scope_base, number = source_with_marker(repo, "src/dsp/ScopeBuffer.h", b"// byte fixture target")
    reference = f"src/dsp/ScopeBuffer.h:{number}"
    moved = f"src/dsp/ScopeBuffer.h:{number + 1}"
    examples = [
        ("lf", "\n", "\n", "\n", "\n"),
        ("crlf", "\r\n", "\r\n", "\r\n", "\r\n"),
        ("cr", "\r", "\r", "\r", "\r"),
        ("mixed", "\r\n", "\r", "\n", "\r\n\r\n"),
        ("no-final", "\r", "\n", "\r\n", ""),
        ("trailing-empty", "\n", "\r\n", "\r", "\n\n\n"),
    ]
    expected = {}
    for name, first, second, third, tail in examples:
        def content(citation):
            return (f"Diagram \u2502{first}Source: `{citation}`{second}"
                    f"Again: `{citation}`{third}Other: `src/dsp/AnamorphEngine.cpp:2140`{tail}").encode("utf-8")
        path = repo / f"docs/a-bytes-{name}.md"
        path.write_bytes(content(reference))
        expected[path] = content(moved)
    multiline = repo / "docs/a-bytes-multiline.md"
    multiline.write_bytes(f"Diagram \u2502\r\nSource: `{reference},\r\n {number}`\rEnd".encode("utf-8"))
    expected[multiline] = f"Diagram \u2502\r\nSource: `{moved},\r\n {number + 1}`\rEnd".encode("utf-8")
    tracked = repo / "src/dsp/VelvetNoise.cpp"
    tracked_before = tracked.read_bytes() + f"\n// Fixture: {reference}\n".encode("ascii")
    tracked.write_bytes(tracked_before)
    base = commit(repo, "Byte repair baseline")
    prepend_to_marker(scope, scope_base, b"// byte fixture target")
    cli(repo, "--check", base, expected=1, marker=reference)
    cli(repo, "--fix", base, marker="verifying the resulting tree")
    for path, wanted in expected.items():
        check(f"{path.name} preserves all other bytes", path.read_bytes(), wanted)
    check("tracked source citation repair preserves other bytes", tracked.read_bytes(),
          tracked_before.replace(reference.encode("ascii"), moved.encode("ascii")))
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    cli(repo, "--fix", base, marker="verifying the resulting tree")
    for path, wanted in expected.items():
        check(f"{path.name} second repair is idempotent", path.read_bytes(), wanted)

    original = subject.normalized_line_map(["a", "b"], ["x", "a", "b", ""], env=ENV)
    check("added final newline preserves old logical line", original(2), 3)
    removed = subject.normalized_line_map(["a", "b", ""], ["a", "b"], env=ENV)
    check("removed final newline preserves neighboring line", removed(2), 2)
    empty = subject.normalized_line_map([""], ["x", ""], env=ENV)
    check("empty logical record remains mapped", empty(1), 2)
    changed = subject.normalized_line_map(["a", "b", "c"], ["a", "changed", "c"], env=ENV)
    check("changed logical line is unmappable", changed(2), None)
    check("untouched logical neighbor remains mapped", changed(3), 3)
    deleted = subject.normalized_line_map(["a", "b", "c"], ["a", "c"], env=ENV)
    check("deleted logical line is unmappable", deleted(2), None)
    print("check-citations: byte-preserving repair and logical-line controls passed.")


def state_fixture(root, name, *, later, cr):
    repo = fixture(root / name)
    target, target_base, target_line = source_with_marker(repo, "src/dsp/SoloMonitor.cpp", b"// state fixture target")
    scope = repo / "src/dsp/ScopeBuffer.h"
    scope_bytes = scope.read_bytes()
    if not scope_bytes.endswith(b"\n"):
        scope_bytes += b"\n"
    scope_bytes += b"// state fixture before\n"
    scope_line = len(scope_bytes.splitlines()) + 1
    source_ref = f"src/dsp/SoloMonitor.cpp:{target_line}"
    scope_bytes += f"// state fixture {source_ref}\n// state fixture after\n".encode("ascii")
    scope_bytes += f"// self: src/dsp/ScopeBuffer.h:{scope_line - 1}\n".encode("ascii")
    if cr:
        scope_bytes = scope_bytes.replace(b"\n", b"\r")
    scope.write_bytes(scope_bytes)
    early = repo / "docs/a-state-early.md"
    early.write_text(f"Source: `src/dsp/ScopeBuffer.h:{scope_line}`\n"
                     f"Range: `src/dsp/ScopeBuffer.h:{scope_line - 1}-{scope_line + 1}`\n"
                     f"Neighbor: `src/dsp/ScopeBuffer.h:{scope_line - 1}`\n", encoding="ascii")
    later_path = repo / "src/dsp/VelvetNoise.cpp"
    later_original = later_path.read_bytes()
    if later:
        later_original += (f"\n// later: src/dsp/ScopeBuffer.h:{scope_line}\n"
                           f"// range: src/dsp/ScopeBuffer.h:{scope_line - 1}-{scope_line + 1}\n").encode("ascii")
        later_path.write_bytes(later_original)
    base = commit(repo, "Repair state baseline")
    prepend_to_marker(target, target_base, b"// state fixture target")
    result = cli(repo, "--fix", base, expected=2,
                 marker="UNMAPPABLE src/dsp/VelvetNoise.cpp" if later else "final verification failed")
    check("source citation moved", f"src/dsp/SoloMonitor.cpp:{target_line + 1}".encode("ascii") in scope.read_bytes(), True)
    check("source self-citation retained", f"src/dsp/ScopeBuffer.h:{scope_line - 1}".encode("ascii") in scope.read_bytes(), True)
    if later:
        before_verification = result.stdout.split("check-citations: verifying the resulting tree", 1)[0]
        check("later stale source is rejected during the repair pass",
              "UNMAPPABLE src/dsp/VelvetNoise.cpp" in before_verification, True)
        check("later document was not falsely rewritten", later_path.read_bytes(), later_original)
        check("changed interior range is reported unmappable",
              f"src/dsp/ScopeBuffer.h:{scope_line - 1}-{scope_line + 1}" in before_verification, True)
    check("earlier document remains byte-identical", early.read_bytes(),
          (f"Source: `src/dsp/ScopeBuffer.h:{scope_line}`\n"
           f"Range: `src/dsp/ScopeBuffer.h:{scope_line - 1}-{scope_line + 1}`\n"
           f"Neighbor: `src/dsp/ScopeBuffer.h:{scope_line - 1}`\n").encode("ascii"))
    cli(repo, "--check", base, expected=1, marker="docs/a-state-early.md")
    check("repair reports source rewrite", "tracked SOURCE file" in result.stdout, True)


def gloss_repair_controls(root):
    repo = fixture(root / "gloss")
    # Keep this fixture focused on the moved call: a separate broad process
    # range intentionally crosses the insertion and would require review.
    signal = repo / "docs/architecture/SIGNAL_FLOW.md"
    signal_text = signal.read_text(encoding="utf-8")
    broad = "src/dsp/AnamorphEngine.cpp:1397-2416 (`process`)"
    check("gloss fixture identifies broad range", signal_text.count(broad), 1)
    signal.write_text(signal_text.replace(broad, "src/dsp/AnamorphEngine.cpp:1397 (`process`)", 1),
                      encoding="utf-8")
    base = commit(repo, "Gloss baseline")
    engine = repo / "src/dsp/AnamorphEngine.cpp"
    original = engine.read_bytes()
    marker = b"    soloMonitor.process (L, R, p.mbEnable ? p.mbSolo : 0, n);\n"
    check("gloss fixture call appears once", original.count(marker), 1)
    engine.write_bytes(original.replace(marker, b"    // gloss fixture insertion\n" + marker, 1))
    cli(repo, "--check", base, expected=2, marker="soloMonitor.process")
    cli(repo, "--fix", base, marker="verifying the resulting tree")
    adr = repo / "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md"
    contents = adr.read_text(encoding="utf-8")
    check("moved gloss is repaired", "AnamorphEngine.cpp:2293` (`soloMonitor.process`)" in contents, True)
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    adr.write_text(contents.replace("(`soloMonitor.process`)", "(`soloMonitor.absentForIntegrity`)", 1), encoding="utf-8")
    cli(repo, "--fix", base, expected=2, marker="soloMonitor.absentForIntegrity")
    print("check-citations: repair-state and post-repair gloss controls passed.")


def misaimed_reaim_controls(root):
    repo = fixture(root / "misaimed")
    scope, before, number = source_with_marker(repo, "src/dsp/ScopeBuffer.h", b"// unrelated fixture target")
    doc = repo / "docs/a-reaim-unrelated.md"
    original = f"Source: `src/dsp/ScopeBuffer.h:{number}`\n".encode("ascii")
    doc.write_bytes(original)
    base = commit(repo, "Misaimed declaration baseline")
    target = repo / "src/gui/SpectrumImager.cpp"
    lines = target.read_bytes().splitlines(keepends=True)
    check("declared target contains its stable token", b"bandCount" in lines[751], True)
    lines[751] = lines[751].replace(b"bandCount", b"missingBandCount")
    target.write_bytes(b"".join(lines))
    prepend_to_marker(scope, before, b"// unrelated fixture target")
    cli(repo, "--check", base, expected=2, marker="declared re-aim")
    cli(repo, "--fix", base, expected=2, marker="declared re-aim")
    check("unrelated drift is still repaired beside a misaimed declaration", doc.read_bytes(),
          f"Source: `src/dsp/ScopeBuffer.h:{number + 1}`\n".encode("ascii"))


def invalidated_reaim_controls(root):
    repo = fixture(root / "invalidated-reaim")
    name = "docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md"
    owner = repo / name
    owner.parent.mkdir(parents=True, exist_ok=True)
    owner.write_bytes(subject.read_bytes(str(SOURCE_ROOT / name)))
    check("re-aim owner has the current declared source span",
          "src/dsp/LoudnessMatch.cpp:16-289" in owner.read_text(encoding="utf-8"), True)
    base = commit(repo, "Re-aim invalidation baseline")
    source = repo / "src/dsp/LoudnessMatch.cpp"
    lines = source.read_bytes().splitlines(keepends=True)
    check("re-aim target starts at the expected token", b"setSampleRate" in lines[15], True)
    lines.insert(15, b"// inserted before re-aim target\n")
    source.write_bytes(b"".join(lines))
    result = cli(repo, "--fix", base, expected=2, marker="re-aim declaration(s) were invalidated by repair")
    check("re-aim invalidation is separate from unmappable citations", "0 need a human" in result.stdout, True)
    check("repair moved the re-aim owner's source span",
          "src/dsp/LoudnessMatch.cpp:17-290" in owner.read_text(encoding="utf-8"), True)


def main():
    with tempfile.TemporaryDirectory(prefix="anamorph-citation-integrity-") as temporary:
        root = Path(temporary)
        path_controls(root)
        byte_repair_controls(root)
        state_fixture(root, "state-later-lf", later=True, cr=False)
        state_fixture(root, "state-later-cr", later=True, cr=True)
        state_fixture(root, "state-early", later=False, cr=False)
        gloss_repair_controls(root)
        misaimed_reaim_controls(root)
        invalidated_reaim_controls(root)
    print(f"check-citations: integrity integration passed ({CASES} checks).")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, subprocess.SubprocessError) as error:
        print(f"check-citations: integrity integration FAILED: {error}", file=sys.stderr)
        sys.exit(1)
