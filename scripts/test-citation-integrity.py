#!/usr/bin/env python3
"""Exercise citation CLI path and repair guarantees in disposable repositories."""

import concurrent.futures
from collections import deque
import errno
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading


CHECKER = Path(sys.argv[1]).resolve()
SOURCE_ROOT = CHECKER.parent.parent
spec = importlib.util.spec_from_file_location("citation_integrity_subject", CHECKER)
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)
ENV = subject.fixture_environment(os.environ)
ENV["PYTHONIOENCODING"] = "utf-8:strict"
CASES = 0
CASES_LOCK = threading.Lock()


def check(label, got, expected):
    global CASES
    with CASES_LOCK:
        CASES += 1
    if got != expected:
        raise AssertionError(f"{label}: got {got!r}, expected {expected!r}")


def command(args, cwd, *, env=None, expected=0, marker=None, timeout=30):
    result = subprocess.run(args, cwd=cwd, env=env or ENV, capture_output=True,
                            text=True, encoding="utf-8", errors="strict", timeout=timeout)
    label = " ".join(str(arg) for arg in args[-3:])
    if result.returncode != expected:
        print("\n".join(line for line in result.stdout.splitlines()
                        if any(term in line for term in ("UNMAPPABLE", "ANCHOR COUNT",
                                                         "ACCEPTED reviewed content", "MISMATCH reviewed content"))),
              file=sys.stderr)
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


def cli(repo, mode, base, *, expected=0, marker=None, env=None, timeout=30, checker=None):
    if checker is None:
        source = subject.read(str(CHECKER))
        identity = hashlib.sha256(source.encode("utf-8")).hexdigest()
        checker = repo.parent / ("fixture-checker-" + identity + ".py")
        if not checker.exists():
            checker.write_bytes(subject.fixture_checker_source(source).encode("utf-8"))
    return command([sys.executable, str(checker), mode, "--base", base], repo,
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


def native_path_control(parent):
    raw_root = os.fsencode(parent)
    native_bytes = os.path.join(raw_root, b"native-\xe9")
    os.mkdir(native_bytes)
    native = Path(os.fsdecode(native_bytes))
    command(["git", "-C", native, "init", "-q"], parent)
    original = subject.filesystem_path
    original_run = subject.subprocess.run
    observed = []
    def conversion_guard(value):
        if isinstance(value, Path):
            raise AssertionError("native Path was converted as a Git path")
        return original(value)
    def observe_process(args, *positional, **keywords):
        observed.append(os.fsencode(args[2]))
        return original_run(args, *positional, **keywords)
    try:
        subject.filesystem_path = conversion_guard
        subject.subprocess.run = observe_process
        result = subject.git_process("-C", native, "rev-parse", "--show-toplevel", env=ENV)
        check("native Git path exit", result.returncode, 0)
        check("native path bytes passed to Git", observed, [native_bytes])
        check("Git's canonical root identifies the intended directory",
              os.path.samefile(result.stdout.rstrip(b"\n"), native_bytes), True)
        check("a different directory is not the returned Git root",
              os.path.samefile(result.stdout.rstrip(b"\n"), raw_root), False)
    finally:
        subject.filesystem_path = original
        subject.subprocess.run = original_run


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

        native_path_control(repo)
        # The temporary root itself may be a symlink; selected paths within a
        # scanned repository are still independently checked for symlinks.
        actual = root / "native:actual"
        actual.mkdir()
        linked = root / "native:linked"
        linked.symlink_to(actual, target_is_directory=True)
        native_path_control(linked)
        print("check-citations: symlinked native temporary root control passed.")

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
    oversized = b"New: `src/dsp/ScopeBuffer.h:" + b"9" * 5000 + b"`.\n"
    new.write_bytes(oversized)
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:1`.\n")
    cli(repo, "--check", base, expected=1, marker="docs/z-integrity-drift.md")
    check("new document does not prevent later drift checking", new.read_bytes(), oversized)
    drift.write_bytes(b"Source: `src/dsp/ScopeBuffer.h:10`.\n")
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
                            # cwd identifies the same repository after chdir,
                            # even when its temporary parent is a symlink.
                            subject.copy_fixture_sources(root / "linked-copy", [name], source_root=Path.cwd())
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
        # This particular fixture deliberately constructs a CR-only source,
        # independent of the checkout's existing CRLF or LF representation.
        scope_bytes = subject.decode_git_text(scope_bytes).replace("\n", "\r").encode("utf-8")
    scope.write_bytes(scope_bytes)
    early = repo / "docs/a-state-early.md"
    early_original = (f"Source: `src/dsp/ScopeBuffer.h:{scope_line}`\n"
                      f"Range: `src/dsp/ScopeBuffer.h:{scope_line - 1}-{scope_line + 1}`\n"
                      f"Neighbor: `src/dsp/ScopeBuffer.h:{scope_line - 1}`\n").encode("ascii")
    early.write_bytes(early_original)
    check("earlier document starts with deterministic bytes", early.read_bytes(), early_original)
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
    check("earlier document remains byte-identical", early.read_bytes(), early_original)
    cli(repo, "--check", base, expected=1, marker="docs/a-state-early.md")
    check("repair reports source rewrite", "tracked SOURCE file" in result.stdout, True)


def gloss_repair_controls(root, newline):
    repo = fixture(root / ("gloss-" + newline))
    git(repo, "config", "core.autocrlf", "false")
    # Keep this fixture focused on the moved call: a separate broad process
    # range intentionally crosses the insertion and would require review.
    signal = repo / "docs/architecture/SIGNAL_FLOW.md"
    signal_bytes = signal.read_bytes()
    broad = list(re.finditer(rb"src/dsp/AnamorphEngine[.]cpp:([0-9]+)-([0-9]+) [(]`process`[)]", signal_bytes))
    check("gloss fixture identifies broad range", len(broad), 1)
    anchor = broad[0]
    engine = repo / "src/dsp/AnamorphEngine.cpp"
    adr = repo / "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md"
    lines = engine.read_bytes().splitlines()
    first, last = map(int, anchor.groups())
    check("broad citation starts at the process definition", b"AnamorphEngine::process (" in lines[first - 1], True)
    marker = b"    soloMonitor.process (L, R, p.mbEnable ? p.mbSolo : 0, n);"
    check("broad citation crosses the insertion", marker in lines[first:last - 1], True)
    signal.write_bytes(signal_bytes[:anchor.start(2) - 1] + signal_bytes[anchor.end(2):])
    ending = "\r\n" if newline == "crlf" else "\n"
    for path in (engine, adr):
        logical = subject.decode_git_text(path.read_bytes())
        path.write_bytes(logical.replace("\n", ending).encode("utf-8"))
    base = commit(repo, "Gloss baseline")
    original = engine.read_bytes()
    check("gloss fixture uses the intended source newline",
          b"\r\n" in original, newline == "crlf")
    baseline = subprocess.run(["git", "show", base + ":src/dsp/AnamorphEngine.cpp"],
                              cwd=repo, env=ENV, capture_output=True, check=True)
    check("Git baseline preserves the intended source bytes", baseline.stdout, original)
    check("gloss fixture call appears once", original.count(marker), 1)
    start = original.index(marker)
    end = start + len(marker)
    check("gloss fixture marker starts a logical line", start == 0 or original[start - 1] in (10, 13), True)
    source_ending = b"\r\n" if original[end:end + 2] == b"\r\n" else original[end:end + 1]
    check("gloss fixture marker has a supported line ending", source_ending in (b"\n", b"\r\n", b"\r"), True)
    insertion = b"    // gloss fixture insertion" + source_ending
    # Shift the solo call and the two downstream citations independently.
    # Preserve the intervening self-heal offsets: its live re-aim declarations
    # are unrelated to this fixture's byte-preserving repair. The dedicated
    # invalidation fixture still requires those failures to be reported.
    blank = end + len(source_ending)
    after_blank = blank + len(source_ending)
    check("gloss fixture has a compensating blank line after the solo call",
          original[blank:after_blank], source_ending)
    bypass = b"    // ======================== BYPASS CROSSFADE"
    check("gloss fixture identifies the bypass stage", original.count(bypass), 1)
    bypass_start = original.index(bypass)
    check("gloss fixture preserves a separate intervening stage", bypass_start > after_blank, True)
    changed = (original[:start] + insertion + original[start:blank] + original[after_blank:bypass_start]
               + insertion + original[bypass_start:])
    engine.write_bytes(changed)
    check("gloss fixture insertion preserves all other source bytes", engine.read_bytes(), changed)
    first_line = original[:after_blank].count(b"\n")
    last_line = original[:bypass_start].count(b"\n")
    check("gloss fixture keeps the intervening source at its original lines",
          changed.splitlines(keepends=True)[first_line:last_line],
          original.splitlines(keepends=True)[first_line:last_line])
    before = adr.read_bytes()
    cli(repo, "--check", base, expected=2, marker="soloMonitor.process")
    cli(repo, "--fix", base, marker="verifying the resulting tree")
    expected = before
    for token in (b"soloMonitor.process", b"bypassBlend", b"scope.pushBlock"):
        pattern = rb"`src/dsp/AnamorphEngine[.]cpp:([0-9]+)(?:-([0-9]+))?`"
        references = []
        for ref in re.finditer(pattern, expected):
            line = int(ref[1])
            last = int(ref[2]) if ref[2] else line
            if any(token in row for row in lines[line - 1:last]):
                references.append(ref)
        check("gloss repair intended source range appears once", len(references), 1)
        ref = references[0]
        check("expected source range is at or after the insertion", int(ref[1]) > original[:start].count(b"\n"), True)
        for group in (2, 1):
            if ref[group]:
                expected = (expected[:ref.start(group)] + str(int(ref[group]) + 1).encode("ascii")
                            + expected[ref.end(group):])
    check("gloss repair preserves unrelated document bytes", adr.read_bytes(), expected)
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    old_gloss, wrong_gloss = b"(`soloMonitor.process`)", b"(`soloMonitor.absentForIntegrity`)"
    check("gloss repair target is unique", expected.count(old_gloss), 1)
    adr.write_bytes(expected.replace(old_gloss, wrong_gloss, 1))
    cli(repo, "--fix", base, expected=2, marker="soloMonitor.absentForIntegrity")
    print(f"check-citations: {newline} post-repair gloss controls passed.")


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
          "src/dsp/LoudnessMatch.cpp:16-322" in owner.read_text(encoding="utf-8"), True)
    base = commit(repo, "Re-aim invalidation baseline")
    source = repo / "src/dsp/LoudnessMatch.cpp"
    lines = source.read_bytes().splitlines(keepends=True)
    check("re-aim target starts at the expected token", b"setSampleRate" in lines[15], True)
    lines.insert(15, b"// inserted before re-aim target\n")
    source.write_bytes(b"".join(lines))
    result = cli(repo, "--fix", base, expected=2, marker="re-aim declaration(s) were invalidated by repair")
    check("re-aim invalidation is separate from unmappable citations", "0 need a human" in result.stdout, True)
    check("repair moved the re-aim owner's source span",
          "src/dsp/LoudnessMatch.cpp:17-323" in owner.read_text(encoding="utf-8"), True)


def reviewed_content_controls(root):
    repo = fixture(root / "reviewed-content")
    source = repo / "src/dsp/ScopeBuffer.h"
    prefix = source.read_bytes()
    if not prefix.endswith(b"\n"):
        prefix += b"\n"
    first = len(prefix.splitlines()) + 1
    def contents(interior):
        return (prefix + b"// reviewed top\n" + interior + b"\n// reviewed bottom\n"
                + b"// reviewed neighbor\n// repair insertion point\n// repair target\n")
    older = contents(b"// earlier interior")
    old = contents(b"// old interior")
    new = contents(b"// new interior")
    source.write_bytes(older)
    citation = f"src/dsp/ScopeBuffer.h:{first}-{first + 2}, {first + 3}"
    neighbor = f"src/dsp/ScopeBuffer.h:{first + 5}"
    anchors = [(first, first + 2), (first + 3, None)]
    doc = repo / "docs/a-reviewed.md"
    other = repo / "docs/b-reviewed.md"
    initial = (f"Evidence: `{citation}`\nAgain: `{citation}`\n"
               f"Neighbor: `{neighbor}`\n").encode("ascii")
    doc.write_bytes(initial)
    other.write_bytes(f"Evidence: `{citation}`\n".encode("ascii"))
    older_base = commit(repo, "Earlier content")
    source.write_bytes(old)
    base = commit(repo, "Reviewed content baseline")
    (repo / "docs/unrelated.md").write_bytes(b"Unrelated baseline commit.\n")
    same_content_base = commit(repo, "Unrelated baseline change")
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    source.write_bytes(new)
    other.write_bytes(b"The separate claim was removed.\n")
    cli(repo, "--check", base, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    cli(repo, "--fix", base, expected=2, marker="UNMAPPABLE docs/a-reviewed.md")
    check("unapproved content does not rewrite the citation", doc.read_bytes(), initial)
    new_base = commit(repo, "Changed content for baseline advancement")

    def fingerprint(data):
        return subject.cited_content_sha256(subject.decode_git_text(data).split("\n"), anchors)
    check("logical newlines have the same reviewed content identity",
          fingerprint(subject.decode_git_text(old).replace("\n", "\r\n").encode("utf-8")),
          fingerprint(old))
    check("an incomplete range has no content fingerprint",
          subject.cited_content_sha256(["one"], [(1, 2)]), None)
    check("range framing distinguishes identical lines with different boundaries",
          subject.cited_content_sha256(["one", "two"], [(1, 2)]) !=
          subject.cited_content_sha256(["one", "two"], [(1, None), (2, None)]), True)
    check("range framing distinguishes order",
          subject.cited_content_sha256(["one", "two"], [(1, None), (2, None)]) !=
          subject.cited_content_sha256(["one", "two"], [(2, None), (1, None)]), True)
    check("range framing distinguishes equal content at different bounds",
          subject.cited_content_sha256(["same", "same"], [(1, None)]) !=
          subject.cited_content_sha256(["same", "same"], [(2, None)]), True)
    check("range framing distinguishes a single anchor from a one-line range",
          subject.cited_content_sha256(["same"], [(1, None)]) !=
          subject.cited_content_sha256(["same"], [(1, 1)]), True)
    check("range framing distinguishes empty lines",
          subject.cited_content_sha256(["one", "", "two"], [(1, 3)]) !=
          subject.cited_content_sha256(["one", "two"], [(1, 2)]), True)
    record = {"document": "docs/a-reviewed.md", "citation": citation,
              "source": "src/dsp/ScopeBuffer.h", "anchors": anchors,
              "base_revision": base, "old_sha256": fingerprint(old),
              "new_sha256": fingerprint(new), "rationale": "Synthetic independent review"}
    check("content fingerprints distinguish an interior change", record["old_sha256"] != record["new_sha256"], True)
    checker_source = subject.read(str(CHECKER))
    checker = root / "reviewed-content-checker.py"
    def install(*entries):
        checker.write_bytes(subject.fixture_checker_source(checker_source, entries).encode("utf-8"))
    install(record)
    cli(repo, "--check", base, checker=checker, marker="ACCEPTED reviewed content docs/a-reviewed.md")
    cli(repo, "--check", same_content_base, checker=checker, marker="ACCEPTED reviewed content docs/a-reviewed.md")
    cli(repo, "--check", new_base, checker=checker, marker="INACTIVE reviewed content entry")
    older_result = cli(repo, "--check", older_base, checker=checker, expected=1,
                       marker="UNMAPPABLE docs/a-reviewed.md")
    check("a different old state leaves the declaration inactive",
          "INACTIVE reviewed content entry" in older_result.stdout, True)

    doc.write_bytes(initial + f"Added: `{neighbor}`\n".encode("ascii"))
    cli(repo, "--check", base, checker=checker, marker="ACCEPTED reviewed content docs/a-reviewed.md")
    doc.write_bytes(initial.replace(f"Again: `{citation}`\n".encode("ascii"), b"", 1))
    removed = cli(repo, "--check", base, checker=checker, marker="ACCEPTED reviewed content docs/a-reviewed.md")
    check("removed citation remains explicitly outside judgment", "beyond what this run can judge" in removed.stdout, True)
    doc.write_bytes(initial)

    different_spelling = citation.replace(", ", ",")
    doc.write_bytes(initial.replace(citation.encode("ascii"), different_spelling.encode("ascii")))
    cli(repo, "--check", base, checker=checker, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    doc.write_bytes(initial)

    source.write_bytes(contents(b"// subsequent interior"))
    later = cli(repo, "--check", base, checker=checker, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    check("a subsequent edit reports a content mismatch", "MISMATCH reviewed content entry" in later.stdout, True)
    cli(repo, "--fix", base, checker=checker, expected=2, marker="UNMAPPABLE docs/a-reviewed.md")
    source.write_bytes(new)
    reversed_record = dict(record, base_revision=new_base, old_sha256=fingerprint(new), new_sha256=fingerprint(old))
    install(reversed_record)
    cli(repo, "--check", base, checker=checker, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    wrong_doc = dict(record, document="docs/b-reviewed.md")
    install(wrong_doc)
    cli(repo, "--check", base, checker=checker, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    install(dict(record, anchors=[(first, first + 1)]))
    cli(repo, "--check", base, checker=checker, expected=2, marker="citation, source, and ordered anchors disagree")
    install(dict(record, source="src/dsp/SoloMonitor.cpp"))
    cli(repo, "--check", base, checker=checker, expected=2, marker="citation, source, and ordered anchors disagree")
    install(dict(record, rationale=""))
    cli(repo, "--check", base, checker=checker, expected=2, marker="invalid identity, provenance, digest, or rationale")
    install(record, dict(record, new_sha256="0" * 64))
    cli(repo, "--check", base, checker=checker, expected=2, marker="duplicate or conflicting transition")
    install(record)
    source.write_bytes(prefix)
    cli(repo, "--check", base, checker=checker, expected=1, marker="UNMAPPABLE docs/a-reviewed.md")
    source.unlink()
    cli(repo, "--check", base, checker=checker, expected=2, marker="reviewed citation source src/dsp/ScopeBuffer.h is unavailable")
    source.write_bytes(new)

    adr = repo / "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md"
    adr_bytes = adr.read_bytes()
    adr.write_bytes(adr_bytes.replace(b"(`soloMonitor.process`)", b"(`soloMonitor.missingForReview`)", 1))
    cli(repo, "--check", base, checker=checker, expected=2, marker="soloMonitor.missingForReview")
    cli(repo, "--fix", base, checker=checker, expected=2, marker="soloMonitor.missingForReview")
    adr.write_bytes(adr_bytes)
    cmake = repo / "CMakeLists.txt"
    cmake_bytes = cmake.read_bytes()
    check("version guard fixture target is unique", cmake_bytes.count(b"project(Anamorph VERSION"), 1)
    cmake.write_bytes(cmake_bytes.replace(b"project(Anamorph VERSION", b"project(Other VERSION", 1))
    cli(repo, "--check", base, checker=checker, expected=2, marker="VERSIONED_LINES")
    cli(repo, "--fix", base, checker=checker, expected=2, marker="VERSIONED_LINES")
    cmake.write_bytes(cmake_bytes)

    insertion = b"// ordinary safe insertion\n"
    source.write_bytes(new.replace(b"// repair target\n", insertion + b"// repair target\n", 1))
    cli(repo, "--check", base, checker=checker, expected=1, marker="DRIFTED docs/a-reviewed.md")
    cli(repo, "--fix", base, checker=checker, marker="verifying the resulting tree")
    expected = initial.replace(f"`{neighbor}`".encode("ascii"),
                               f"`src/dsp/ScopeBuffer.h:{first + 6}`".encode("ascii"), 1)
    check("approved content and ordinary repair preserve other bytes", doc.read_bytes(), expected)
    cli(repo, "--check", base, checker=checker, marker="ACCEPTED reviewed content docs/a-reviewed.md")
    cli(repo, "--fix", base, checker=checker, marker="verifying the resulting tree")
    check("reviewed-content repair is idempotent", doc.read_bytes(), expected)
    print("check-citations: reviewed-content transition CLI controls passed.")


def out_of_range_controls(root, *, make_fixture=fixture, make_commit=commit):
    repo = make_fixture(root / "out-of-range")
    doc = repo / "docs/a-out-of-range.md"
    original = (b"Missing source range: `src/dsp/ScopeBuffer.h:900000-900001`.\n"
                b"Valid neighbor: `src/dsp/ScopeBuffer.h:10`.\n")
    doc.write_bytes(original)
    base = make_commit(repo, "Incomplete range baseline")
    source = repo / "src/dsp/ScopeBuffer.h"
    shifted = b"// inserted fixture line\n" + source.read_bytes()
    source.write_bytes(shifted)
    variants = (("paired", original),
                ("added", original + b"Added: `src/dsp/ScopeBuffer.h:1`.\n"),
                ("removed", original.splitlines(keepends=True)[0]))
    for name, content in variants:
        doc.write_bytes(content)
        cli(repo, "--check", base, expected=1, marker="UNMAPPABLE docs/a-out-of-range.md")
        cli(repo, "--fix", base, expected=2, marker="UNMAPPABLE docs/a-out-of-range.md")
        expected = content.replace(b"src/dsp/ScopeBuffer.h:10`", b"src/dsp/ScopeBuffer.h:11`")
        check(f"{name} incomplete range is not rewritten and valid neighbor moves", doc.read_bytes(), expected)
        check(f"{name} repair preserves source bytes", source.read_bytes(), shifted)
    print("check-citations: out-of-range source controls passed.")


def moving_base_controls(root, *, make_fixture=fixture, make_commit=commit):
    repo = make_fixture(root / "moving-base")
    doc = repo / "docs/a-moving-base.md"
    original = b"Anchor: `src/dsp/ScopeBuffer.h:10`.\n"
    doc.write_bytes(original)
    base = make_commit(repo, "Original symbolic base")
    source = repo / "src/dsp/ScopeBuffer.h"
    shifted = b"// inserted fixture line\n" + source.read_bytes()
    source.write_bytes(shifted)
    later = make_commit(repo, "Later symbolic base")
    git(repo, "update-ref", "refs/heads/moving", base)
    hook = repo / "moving-hook"
    hook.mkdir()
    (hook / "sitecustomize.py").write_text('''import os, subprocess
original = subprocess.Popen
class MoveBase(original):
 def __init__(self, args, *a, **kw):
  if isinstance(args, (tuple, list)) and len(args) > 2 and os.fsdecode(args[0]).endswith("git") and args[1] == "diff" and "-U0" in args:
   try:
    with open(os.environ["MOVING_MARKER"], "x") as marker: marker.write("observed")
   except FileExistsError: pass
   else:
    p = original(["git", "update-ref", "refs/heads/moving", os.environ["MOVING_NEXT"]], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.communicate()
    if p.returncode: raise RuntimeError("cannot move synthetic base")
  super().__init__(args, *a, **kw)
subprocess.Popen = MoveBase
''', encoding="ascii")
    env = dict(ENV, PYTHONPATH=hook.name, MOVING_MARKER="moving-hook/observed",
               MOVING_NEXT=later)
    cli(repo, "--fix", "refs/heads/moving", env=env, marker="verifying the resulting tree")
    check("symbolic base moved during mapping", git(repo, "rev-parse", "refs/heads/moving"), later)
    check("symbolic base movement was exercised", (hook / "observed").is_file(), True)
    expected = original.replace(b":10`", b":11`")
    check("repair remains bound to the initial symbolic base", doc.read_bytes(), expected)
    check("symbolic base repair preserves source bytes", source.read_bytes(), shifted)
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    cli(repo, "--fix", base, marker="verifying the resulting tree")
    check("symbolic base repair is idempotent", doc.read_bytes(), expected)
    print("check-citations: moving symbolic-base controls passed.")


def new_reviewed_document_controls(root, *, make_fixture=fixture, make_commit=commit, seeded=False):
    repo = make_fixture(root / "new-reviewed-document")
    base = git(repo, "rev-parse", "HEAD") if seeded else make_commit(repo, "Baseline without reviewed document")
    source = repo / "src/dsp/ScopeBuffer.h"
    doc = repo / "docs/a-new-reviewed.md"
    citation = "src/dsp/ScopeBuffer.h:10"
    document = f"Evidence: `{citation}`\n".encode("ascii")
    doc.write_bytes(document)
    provenance = make_commit(repo, "Provenance containing reviewed document")
    lines = subject.decode_git_text(source.read_bytes()).split("\n")
    changed = list(lines)
    changed[9] += " synthetic change"
    anchors = [(10, None)]
    record = {"document": "docs/a-new-reviewed.md", "citation": citation,
              "source": "src/dsp/ScopeBuffer.h", "anchors": anchors,
              "base_revision": provenance,
              "old_sha256": subject.cited_content_sha256(lines, anchors),
              "new_sha256": subject.cited_content_sha256(changed, anchors),
              "rationale": "Synthetic new document control"}
    checker = root / "new-reviewed-checker.py"
    checker.write_bytes(subject.fixture_checker_source(subject.read(str(CHECKER)), (record,)).encode("utf-8"))
    hook = repo / "reviewed-hook"
    hook.mkdir()
    (hook / "sitecustomize.py").write_text('''import os, subprocess
original = subprocess.Popen
class TraceReviewed(original):
 def __init__(self, args, *a, **kw):
  env = kw.get("env") or {}
  if (isinstance(args, (tuple, list)) and len(args) > 2 and os.fsdecode(args[0]).endswith("git")
      and args[1] == "show" and os.fsdecode(args[2]) == os.environ["REVIEWED_SHOW"]
      and env.get("GIT_NO_REPLACE_OBJECTS") == "1"):
   try:
    with open("reviewed-hook/observed", "x") as marker: marker.write("observed")
   except FileExistsError: pass
  super().__init__(args, *a, **kw)
subprocess.Popen = TraceReviewed
''', encoding="ascii")
    env = dict(ENV, PYTHONPATH=hook.name,
               REVIEWED_SHOW=f"{base}:docs/a-new-reviewed.md")
    cli(repo, "--check", base, checker=checker, env=env,
        marker="anchor(s) still point at the same text")
    check("new reviewed document reaches unreplaced baseline lookup",
          (hook / "observed").is_file(), True)
    check("new reviewed document stays intact", doc.read_bytes(), document)
    print("check-citations: new reviewed-document controls passed.")


def schedule_variant_cases(cases, variants, run_variant):
    """Run each repository's cases in order, with at most two active tasks."""
    if not cases:
        return
    ready = deque((variant, content, 0) for variant, content in variants)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        pending = {}
        while ready or pending:
            while ready and len(pending) < 2:
                variant, content, index = ready.popleft()
                future = pool.submit(run_variant, cases[index], variant, content)
                pending[future] = (variant, content, index)
            done, _ = concurrent.futures.wait(pending, return_when=concurrent.futures.FIRST_COMPLETED)
            failures = []
            for future in done:
                variant, content, index = pending.pop(future)
                try:
                    future.result()
                except BaseException as error:
                    failures.append(error)
                else:
                    if index + 1 < len(cases):
                        ready.append((variant, content, index + 1))
            if failures:
                # Do not dispatch more work after a failure. Observe any
                # remaining worker exception before returning to the caller.
                for future in pending:
                    try:
                        future.result()
                    except BaseException as error:
                        failures.append(error)
                if len(failures) > 1:
                    details = "; ".join(repr(error) for error in failures)
                    raise RuntimeError(f"multiple scheduler worker failures: {details}") from failures[0]
                raise failures[0]


def scheduler_controls():
    """Discriminate a per-case barrier without relying on elapsed time."""
    lock = threading.Lock()
    release = threading.Event()
    slow_started = threading.Event()
    starts = []
    finishes = []
    active = set()
    peak = 0
    overlap = []
    advanced_while_slow = []

    def task(case, variant, _content):
        nonlocal peak
        with lock:
            if variant in active:
                overlap.append(variant)
            active.add(variant)
            peak = max(peak, len(active))
            starts.append((case, variant))
        try:
            if (case, variant) == (0, "slow"):
                slow_started.set()
                if not release.wait(10):
                    raise AssertionError("later case did not advance while another repository was busy")
            elif case == 1:
                if not slow_started.wait(10):
                    raise AssertionError("slow repository did not start")
                with lock:
                    advanced_while_slow.append("slow" in active)
                release.set()
        finally:
            with lock:
                finishes.append((case, variant))
                active.discard(variant)

    cases = (0, 1, 2)
    variants = (("slow", None), ("fast", None), ("other", None))
    schedule_variant_cases(cases, variants, task)
    expected = {(case, variant) for case in cases for variant, _ in variants}
    check("scheduler starts every task exactly once", len(starts) == len(expected) and set(starts) == expected, True)
    check("scheduler completes every task exactly once", len(finishes) == len(expected) and set(finishes) == expected, True)
    check("scheduler respects the two-worker bound", peak <= 2, True)
    check("scheduler never overlaps a repository", overlap, [])
    check("a later case starts while an unrelated repository remains busy", any(advanced_while_slow), True)
    for variant, _ in variants:
        check(f"{variant} repository case order", [case for case, name in starts if name == variant], list(cases))

    for failure in (RuntimeError("injected worker failure"),
                    subprocess.TimeoutExpired("injected worker timeout", 1)):
        def failing_task(case, variant, _content):
            if case == 0 and variant == "slow":
                raise failure
        caught = None
        try:
            schedule_variant_cases(cases, variants, failing_task)
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            caught = error
        check(f"scheduler propagates {type(failure).__name__}", caught is failure, True)

    failure_barrier = threading.Barrier(2)
    failed_run_starts = []

    def two_failures(case, variant, _content):
        with lock:
            failed_run_starts.append((case, variant))
        failure_barrier.wait(timeout=10)
        raise AssertionError(f"injected {variant} failure")

    try:
        schedule_variant_cases((0, 1), (("first", None), ("second", None)), two_failures)
    except RuntimeError as error:
        message = str(error)
    else:
        message = ""
    check("scheduler reports both simultaneous worker failures",
          "injected first failure" in message and "injected second failure" in message, True)
    check("scheduler stops dispatching after a worker failure",
          sorted(failed_run_starts), [(0, "first"), (0, "second")])

    # Keep one repository queued while a second worker is still running.
    # Observe Future.result(), so the release occurs only after the scheduler
    # has actually collected the first failure, not merely after a task exits.
    failure_observed = threading.Event()
    busy_started = threading.Event()
    busy_finished = threading.Event()
    queued_failure = RuntimeError("injected queued-work failure")
    submissions = []
    queued_starts = []
    original_executor = concurrent.futures.ThreadPoolExecutor

    class TracingExecutor(original_executor):
        def submit(self, fn, case, variant, content):
            with lock:
                submissions.append((case, variant, failure_observed.is_set()))
            future = super().submit(fn, case, variant, content)
            original_result = future.result

            def traced_result(*args, **kwargs):
                try:
                    return original_result(*args, **kwargs)
                except BaseException as error:
                    if error is queued_failure:
                        failure_observed.set()
                    raise

            future.result = traced_result
            return future

    def queued_task(case, variant, _content):
        if variant == "fail":
            if not busy_started.wait(10):
                raise AssertionError("in-flight worker did not start")
            raise queued_failure
        if variant == "busy":
            busy_started.set()
            if not failure_observed.wait(10):
                raise AssertionError("scheduler did not observe the worker failure")
            busy_finished.set()
            return
        with lock:
            queued_starts.append((case, variant))

    caught = None
    try:
        concurrent.futures.ThreadPoolExecutor = TracingExecutor
        try:
            schedule_variant_cases((0, 1),
                                   (("fail", None), ("busy", None), ("queued", None)),
                                   queued_task)
        except BaseException as error:
            caught = error
    finally:
        concurrent.futures.ThreadPoolExecutor = original_executor
    check("scheduler does not dispatch queued work after observed failure",
          submissions, [(0, "fail", False), (0, "busy", False)])
    check("queued-work failure reaches the caller", caught is queued_failure, True)
    check("scheduler observes the failure before releasing the in-flight task",
          failure_observed.is_set(), True)
    check("successful in-flight work drains after the failure", busy_finished.is_set(), True)
    check("queued work never starts after the failure", queued_starts, [])
    print("check-citations: queued-work fail-fast control passed.")
    print("check-citations: bounded scheduler controls passed.")


def reviewed_base_diagnostic_controls(root):
    """Exercise incomplete and replaced comparison views through the real CLI."""
    repo = fixture(root / "reviewed-base-diagnostics")
    source = repo / "src/dsp/ScopeBuffer.h"
    prefix = source.read_bytes()
    if not prefix.endswith(b"\n"):
        prefix += b"\n"
    first = len(prefix.splitlines()) + 1
    anchors = [(first, first + 2)]
    citation = f"src/dsp/ScopeBuffer.h:{first}-{first + 2}"
    doc = repo / "docs/a-reviewed-base.md"
    original = (f"Evidence: `{citation}`\n"
                "Neighbor: `src/dsp/ScopeBuffer.h:1`\n").encode("ascii")
    complete = prefix + b"// top\n// reviewed old\n// bottom\n"
    changed = prefix + b"// top\n// reviewed new\n// bottom\n"
    short = prefix + b"// short top\n"
    other_short = prefix + b"// different short top\n"

    def snapshot(source_bytes, doc_bytes, label):
        if source_bytes is None:
            source.unlink(missing_ok=True)
        else:
            source.write_bytes(source_bytes)
        if doc_bytes is None:
            doc.unlink(missing_ok=True)
        else:
            doc.write_bytes(doc_bytes)
        return commit(repo, label)

    provenance = snapshot(complete, original, "Complete immutable provenance")
    changed_rev = snapshot(changed, original, "Complete changed comparison view")
    short_rev = snapshot(short, original, "Incomplete comparison view")
    other_short_rev = snapshot(other_short, original, "Different incomplete view")
    missing_source = snapshot(None, original, "Missing comparison source")
    missing_doc = snapshot(complete, None, "Missing comparison document")
    missing_claim = snapshot(complete, b"Neighbor: `src/dsp/ScopeBuffer.h:1`\n",
                             "Missing comparison citation")

    def digest(data):
        return subject.cited_content_sha256(subject.decode_git_text(data).split("\n"), anchors)

    record = {"document": "docs/a-reviewed-base.md", "citation": citation,
              "source": "src/dsp/ScopeBuffer.h", "anchors": anchors,
              "base_revision": provenance, "old_sha256": digest(complete),
              "new_sha256": digest(changed), "rationale": "Synthetic diagnostic control"}
    checker = root / "reviewed-base-diagnostics-checker.py"
    checker.write_bytes(subject.fixture_checker_source(subject.read(str(CHECKER)), (record,)).encode("utf-8"))
    # Each replacement is scoped to the comparison base, never the provenance.
    # The additions and removals reach the count-mismatch branch when the
    # baseline document contains the reviewed claim in both views.
    cases = (
        ("unchanged", provenance, None, complete, 0, "anchor(s) still point at the same text"),
        ("approved", provenance, None, changed, 0, "ACCEPTED reviewed content docs/a-reviewed-base.md"),
        ("both incomplete", short_rev, None, changed, 2, "incomplete or invalid in ordinary and unreplaced"),
        ("ordinary incomplete", provenance, short_rev, changed, 2, "incomplete or invalid in ordinary"),
        ("unreplaced incomplete", short_rev, provenance, changed, 2, "incomplete or invalid in unreplaced"),
        ("different incomplete", short_rev, other_short_rev, changed, 2,
         "available cited content differs between Git views"),
        ("complete mismatch", provenance, changed_rev, changed, 2,
         "reviewed citation baseline differs from unreplaced Git objects"),
        ("ordinary source missing", provenance, missing_source, changed, 2,
         "unavailable in ordinary Git baseline"),
        ("unreplaced source missing", missing_source, provenance, changed, 2,
         "baseline source is missing in unreplaced Git view"),
        ("ordinary document missing", provenance, missing_doc, changed, 2,
         "ordinary baseline document missing"),
        ("unreplaced document missing", missing_doc, provenance, changed, 2,
         "unreplaced baseline document missing"),
        ("ordinary citation missing", provenance, missing_claim, changed, 2,
         "ordinary baseline citation missing"),
        ("unreplaced citation missing", missing_claim, provenance, changed, 2,
         "unreplaced baseline citation missing"),
    )
    variants = (("paired", original),
                ("added", original + b"Added: `src/dsp/ScopeBuffer.h:2`\n"),
                ("removed", original.splitlines(keepends=True)[0]))
    # Each variant owns its repository, index, replacement refs and document.
    # Two bounded workers retain every CLI case without serial Windows timeouts.
    variant_repos = {}
    for variant, _content in variants:
        target = root / f"reviewed-base-{variant}"
        command(["git", "clone", "--quiet", "--shared", str(repo), str(target)], root)
        variant_repos[variant] = target
    check("reviewed-baseline variants own distinct Git directories",
          len({(path / ".git").resolve() for path in variant_repos.values()}), len(variants))

    task_lock = threading.Lock()
    started = []
    completed = []
    invocations = []
    active = set()

    def run_variant(case, variant, content):
        label, base, replacement, current, expected, marker = case
        repo = variant_repos[variant]
        source = repo / "src/dsp/ScopeBuffer.h"
        doc = repo / "docs/a-reviewed-base.md"
        replacements = repo / ".git/refs/replace"
        with task_lock:
            if variant in active:
                raise AssertionError(f"overlapping tasks in {variant} repository")
            active.add(variant)
            started.append((label, variant))
        installed = False
        try:
            check(f"{label} {variant} starts without replacement refs",
                  not replacements.exists() or not any(replacements.iterdir()), True)
            if replacement is not None:
                git(repo, "replace", "-f", base, replacement)
                installed = True
            source.write_bytes(current)
            doc.write_bytes(content)
            if "document missing" not in label and "citation missing" not in label:
                old_doc = git(repo, "show", f"{base}:docs/a-reviewed-base.md")
                old_count = sum(c[1] == record["source"] for c in subject.citations(old_doc))
                new_count = sum(c[1] == record["source"] for c in subject.citations(content.decode("ascii")))
                check(f"{label} {variant} selects the intended comparison path",
                      old_count == new_count, variant == "paired")
            for mode in ("--check", "--fix"):
                result = cli(repo, mode, base, checker=checker, expected=expected, marker=marker)
                with task_lock:
                    invocations.append((label, variant, mode))
                if "incomplete" in label:
                    check(f"{label} {variant} does not falsely report replacement mismatch",
                          "baseline differs from unreplaced Git objects" in result.stderr, False)
                check(f"{label} {variant} {mode} preserves document bytes", doc.read_bytes(), content)
                check(f"{label} {variant} {mode} preserves source bytes", source.read_bytes(), current)
        finally:
            try:
                if installed:
                    git(repo, "replace", "-d", base)
                check(f"{label} {variant} cleans replacement refs",
                      not replacements.exists() or not any(replacements.iterdir()), True)
            finally:
                with task_lock:
                    active.remove(variant)
        with task_lock:
            completed.append((label, variant))

    schedule_variant_cases(cases, variants, run_variant)
    expected_tasks = [(case[0], variant) for case in cases for variant, _ in variants]
    expected_calls = [(label, variant, mode) for label, variant in expected_tasks
                      for mode in ("--check", "--fix")]
    check("reviewed-baseline tasks start exactly once", sorted(started), sorted(expected_tasks))
    check("reviewed-baseline tasks complete exactly once", sorted(completed), sorted(expected_tasks))
    check("reviewed-baseline CLI calls execute exactly once", sorted(invocations), sorted(expected_calls))
    for variant, _ in variants:
        check(f"{variant} reviewed-baseline case order",
              [label for label, name in started if name == variant], [case[0] for case in cases])
        check(f"{variant} has no Git replacement refs after the matrix",
              git(variant_repos[variant], "replace", "-l"), "")
    print("check-citations: reviewed-baseline diagnostic CLI controls passed.")


def live_table_fixture_controls(root):
    global CHECKER
    repo = fixture(root / "live-table-fixture")
    base = commit(repo, "Live table fixture baseline")
    poisoned = repo / "poisoned-checker.py"
    source = subject.read(str(CHECKER))
    poisoned.write_bytes(subject.fixture_checker_source(source, ({"synthetic": "invalid"},)).encode("utf-8"))
    cli(repo, "--check", base, checker=poisoned, expected=2,
        marker="REVIEWED_CONTENT_TRANSITIONS entry 0")
    previous_checker, previous_cwd = CHECKER, os.getcwd()
    try:
        os.chdir(repo)
        CHECKER = Path("poisoned-checker.py")
        check("fixture checker path is relative to its repository", CHECKER.is_absolute(), False)
        cli(repo.resolve(), "--check", base, marker="anchor(s) still point at the same text")
    finally:
        CHECKER = previous_checker
        os.chdir(previous_cwd)
    print("check-citations: live-table fixture isolation controls passed.")


def replacement_object_controls(root):
    repo = fixture(root / "replacement-objects")
    source = repo / "src/dsp/ScopeBuffer.h"
    prefix = source.read_bytes()
    if not prefix.endswith(b"\n"):
        prefix += b"\n"
    first = len(prefix.splitlines()) + 1
    def contents(value):
        return prefix + b"// replacement top\n// " + value + b"\n// replacement bottom\n"
    actual, replacement, current = (contents(b"actual old"), contents(b"replaced old"),
                                    contents(b"current new"))
    anchors = [(first, first + 2)]
    citation = f"src/dsp/ScopeBuffer.h:{first}-{first + 2}"
    doc = repo / "docs/a-replacement.md"
    original_doc = (f"Evidence: `{citation}`\n"
                    f"Neighbor: `src/dsp/ScopeBuffer.h:{first}`\n").encode("ascii")
    doc.write_bytes(original_doc)
    source.write_bytes(actual)
    base = commit(repo, "Actual baseline")
    source.write_bytes(replacement)
    replacement_commit = commit(repo, "Replacement baseline")
    source.write_bytes(current)
    git(repo, "replace", base, replacement_commit)
    def digest(data):
        return subject.cited_content_sha256(subject.decode_git_text(data).split("\n"), anchors)
    record = {"document": "docs/a-replacement.md", "citation": citation,
              "source": "src/dsp/ScopeBuffer.h", "anchors": anchors,
              "base_revision": base, "old_sha256": digest(replacement),
              "new_sha256": digest(current), "rationale": "Synthetic replacement control"}
    checker_source = subject.read(str(CHECKER))
    checker = root / "replacement-checker.py"
    def install(entry):
        checker.write_bytes(subject.fixture_checker_source(checker_source, (entry,)).encode("utf-8"))
    install(record)
    cli(repo, "--check", base, checker=checker, expected=2,
        marker="old digest does not match complete provenance content")
    cli(repo, "--fix", base, checker=checker, expected=2,
        marker="old digest does not match complete provenance content")
    check("untrusted provenance leaves the document bytes intact", doc.read_bytes(), original_doc)
    genuine = dict(record, base_revision=replacement_commit)
    install(genuine)
    cli(repo, "--check", replacement_commit, checker=checker,
        marker="ACCEPTED reviewed content docs/a-replacement.md")
    cli(repo, "--check", base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    cli(repo, "--fix", base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    check("replacement-base rejection leaves the document bytes intact", doc.read_bytes(), original_doc)
    source.write_bytes(replacement)
    cli(repo, "--check", base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    cli(repo, "--check", base, marker="anchor(s) still point at the same text")
    source.write_bytes(current)
    doc.write_bytes(original_doc + f"Added: `{citation}`\n".encode("ascii"))
    cli(repo, "--check", base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    doc.write_bytes(original_doc.splitlines(keepends=True)[0])
    cli(repo, "--check", base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    doc.write_bytes(original_doc)
    cli(repo, "--check", base, expected=1, marker="UNMAPPABLE docs/a-replacement.md")

    other = fixture(root / "replacement-document")
    other_source = other / "src/dsp/ScopeBuffer.h"
    other_doc = other / "docs/a-replacement.md"
    other_source.write_bytes(replacement)
    other_doc.write_bytes(b"No source citation in the actual baseline.\n")
    other_base = commit(other, "Actual document baseline")
    other_doc.write_bytes(original_doc)
    other_replacement = commit(other, "Replacement document baseline")
    other_source.write_bytes(current)
    git(other, "replace", other_base, other_replacement)
    install(dict(record, base_revision=other_replacement))
    cli(other, "--check", other_base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")

    hidden = fixture(root / "replacement-hidden-document")
    hidden_source = hidden / "src/dsp/ScopeBuffer.h"
    hidden_doc = hidden / "docs/a-replacement.md"
    hidden_source.write_bytes(actual)
    hidden_doc.write_bytes(original_doc)
    hidden_base = commit(hidden, "Real baseline with reviewed citation")
    hidden_doc.write_bytes(b"Replacement hides the citation.\n")
    hidden_commit = commit(hidden, "Replacement hides the reviewed citation")
    hidden_doc.unlink()
    missing_commit = commit(hidden, "Replacement removes the baseline document")
    hidden_doc.write_bytes(original_doc.splitlines(keepends=True)[0])
    shortened_commit = commit(hidden, "Replacement removes a same-path neighbor")
    hidden_doc.write_bytes(b"".join(reversed(original_doc.splitlines(keepends=True))))
    reordered_commit = commit(hidden, "Replacement reorders same-path citations")
    hidden_doc.write_bytes(b"Unrelated replacement prose.\n" + original_doc)
    prose_commit = commit(hidden, "Replacement changes unrelated prose")
    hidden_source.write_bytes(current)
    hidden_doc.write_bytes(original_doc)
    install(dict(record, base_revision=hidden_base, old_sha256=digest(actual)))
    for replaced in (hidden_commit, missing_commit, shortened_commit, reordered_commit):
        git(hidden, "replace", "-f", hidden_base, replaced)
        cli(hidden, "--check", hidden_base, checker=checker, expected=2,
            marker="reviewed citation baseline differs from unreplaced Git objects")
    cli(hidden, "--fix", hidden_base, checker=checker, expected=2,
        marker="reviewed citation baseline differs from unreplaced Git objects")
    check("hidden reviewed citation leaves document bytes intact", hidden_doc.read_bytes(), original_doc)
    git(hidden, "replace", "-f", hidden_base, prose_commit)
    cli(hidden, "--check", hidden_base, checker=checker,
        marker="ACCEPTED reviewed content docs/a-replacement.md")

    blob_repo = fixture(root / "replacement-blob")
    blob_source = blob_repo / "src/dsp/ScopeBuffer.h"
    blob_doc = blob_repo / "docs/a-replacement.md"
    blob_source.write_bytes(actual)
    blob_doc.write_bytes(original_doc)
    blob_base = commit(blob_repo, "Actual blob baseline")
    old_blob = git(blob_repo, "rev-parse", blob_base + ":src/dsp/ScopeBuffer.h")
    blob_source.write_bytes(replacement)
    new_blob = git(blob_repo, "hash-object", "-w", "src/dsp/ScopeBuffer.h")
    git(blob_repo, "replace", old_blob, new_blob)
    blob_source.write_bytes(current)
    install(dict(record, base_revision=blob_base))
    cli(blob_repo, "--check", blob_base, checker=checker, expected=2,
        marker="old digest does not match complete provenance content")
    check("replacement blob leaves the document bytes intact", blob_doc.read_bytes(), original_doc)
    print("check-citations: immutable reviewed-content Git object controls passed.")


def reviewed_reorder_controls(root, *, make_fixture=fixture, make_commit=commit):
    repo = make_fixture(root / "reviewed-reorder")
    source = repo / "src/dsp/ScopeBuffer.h"
    prefix = source.read_bytes()
    if not prefix.endswith(b"\n"):
        prefix += b"\n"
    first = len(prefix.splitlines()) + 1
    actual = prefix + b"// alpha\n// beta\n"
    swapped = prefix + b"// beta\n// alpha\n"
    unrelated = actual + b"// unrelated replacement prose\n"
    a = f"src/dsp/ScopeBuffer.h:{first}"
    b = f"src/dsp/ScopeBuffer.h:{first + 1}"
    doc = repo / "docs/a-reviewed-reorder.md"
    ordered = f"A: `{a}`\nB: `{b}`\n".encode("ascii")
    reordered = f"B: `{b}`\nA: `{a}`\n".encode("ascii")
    source.write_bytes(actual)
    doc.write_bytes(ordered)
    base = make_commit(repo, "Immutable reviewed order")
    source.write_bytes(swapped)
    replacement = make_commit(repo, "Replacement source swaps reviewed text")
    source.write_bytes(unrelated)
    unrelated_commit = make_commit(repo, "Replacement changes unrelated text")
    source.write_bytes(actual)
    doc.write_bytes(reordered)
    anchors = [(first, None)]
    def digest(data):
        return subject.cited_content_sha256(subject.decode_git_text(data).split("\n"), anchors)
    record = {"document": "docs/a-reviewed-reorder.md", "citation": a,
              "source": "src/dsp/ScopeBuffer.h", "anchors": anchors,
              "base_revision": base, "old_sha256": digest(actual),
              "new_sha256": digest(swapped), "rationale": "Synthetic reorder control"}
    checker = root / "reviewed-reorder-checker.py"
    checker.write_bytes(subject.fixture_checker_source(subject.read(str(CHECKER)), (record,)).encode("utf-8"))
    git(repo, "replace", "-f", base, replacement)
    for mode in ("--check", "--fix"):
        cli(repo, mode, base, checker=checker, expected=2,
            marker="reviewed citation baseline differs from unreplaced Git objects")
        check(f"reordered reviewed {mode} preserves document", doc.read_bytes(), reordered)
        check(f"reordered reviewed {mode} preserves source", source.read_bytes(), actual)
    # A removed reviewed claim does not extend the guard to unrelated claims.
    doc.write_bytes(f"B: `{b}`\n".encode("ascii"))
    removed = cli(repo, "--check", base, checker=checker, expected=1,
                  marker="docs/a-reviewed-reorder.md")
    check("removed reviewed claim does not trigger replacement guard",
          "reviewed citation baseline differs from unreplaced" in removed.stderr, False)
    # A replacement outside the reviewed range remains allowed by the guard.
    doc.write_bytes(ordered)
    git(repo, "replace", "-f", base, unrelated_commit)
    cli(repo, "--check", base, checker=checker, marker="anchor(s) still point at the same text")
    check("unrelated replacement preserves document", doc.read_bytes(), ordered)
    check("unrelated replacement preserves source", source.read_bytes(), actual)
    git(repo, "replace", "-d", base)
    print("check-citations: reordered reviewed-source controls passed.")


def isolated_review_controls(root):
    """Run independent review fixtures with bounded repository ownership."""
    controls = (("range", out_of_range_controls),
                ("moving", moving_base_controls),
                ("new-reviewed", new_reviewed_document_controls),
                ("reorder", reviewed_reorder_controls))
    # Seed once, then keep each clone's index, refs and writes independent.
    # Serialize fixture setup and commits, not the citation CLI checks: on a
    # Windows runner two simultaneous large `git add` operations timed out.
    seed = fixture(root / "review-control-seed")
    commit(seed, "Review control fixture seed")
    setup_lock = threading.Lock()
    names = sorted(set(subject.TRACKED) | set(subject.GLOSS_CHECKED_DOCS))

    def fixture_digest(repo):
        digest = hashlib.sha256()
        for name in names:
            path = repo / name
            digest.update(name.encode("utf-8") + b"\0")
            if path.is_file():
                data = path.read_bytes()
                digest.update(len(data).to_bytes(8, "big") + data)
            else:
                digest.update(b"missing\0")
        return digest.hexdigest()

    seed_digest = fixture_digest(seed)

    def clone_fixture(path):
        with setup_lock:
            check("review fixture clone holds setup lock", setup_lock.locked(), True)
            command(["git", "clone", "--quiet", "--shared", str(seed), str(path)], root)
            check("review fixture clone preserves selected bytes", fixture_digest(path), seed_digest)
            check("review fixture clone owns its Git directory", (path / ".git").is_dir(), True)
        return path

    def serialized_commit(repo, message):
        with setup_lock:
            check("review fixture commit holds setup lock", setup_lock.locked(), True)
            return commit(repo, message)

    started, completed = [], []
    lock = threading.Lock()

    def run_control(_case, name, control):
        parent = root / ("isolated-" + name)
        parent.mkdir()
        with lock:
            started.append(name)
        options = {"make_fixture": clone_fixture, "make_commit": serialized_commit}
        if control is new_reviewed_document_controls:
            options["seeded"] = True
        control(parent, **options)
        with lock:
            completed.append(name)

    schedule_variant_cases((0,), controls, run_control)
    expected = sorted(name for name, _control in controls)
    check("isolated review controls start exactly once", sorted(started), expected)
    check("isolated review controls finish exactly once", sorted(completed), expected)
    print("check-citations: isolated review controls executed once.")


def main():
    with tempfile.TemporaryDirectory(prefix="anamorph-citation-integrity-") as temporary:
        root = Path(temporary)
        scheduler_controls()
        path_controls(root)
        byte_repair_controls(root)
        state_fixture(root, "state-later-lf", later=True, cr=False)
        state_fixture(root, "state-later-cr", later=True, cr=True)
        state_fixture(root, "state-early", later=False, cr=False)
        gloss_repair_controls(root, "lf")
        gloss_repair_controls(root, "crlf")
        reviewed_content_controls(root)
        isolated_review_controls(root)
        reviewed_base_diagnostic_controls(root)
        live_table_fixture_controls(root)
        replacement_object_controls(root)
        misaimed_reaim_controls(root)
        invalidated_reaim_controls(root)
    print(f"check-citations: integrity integration passed ({CASES} checks).")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, subprocess.SubprocessError) as error:
        print(f"check-citations: integrity integration FAILED: {error}", file=sys.stderr)
        sys.exit(1)
