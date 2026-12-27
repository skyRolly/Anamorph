#!/usr/bin/env python3
"""Exercise the POSIX suite launcher's discovery with test-owned stubs."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


DSP = b"=== Anamorph DSP self-tests ===\n19 checks, 0 failures\nALL TESTS PASSED\n"


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="anamorph-test-discovery-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.build = self.root / "build"
        self.build.mkdir()
        (self.root / "scripts").mkdir()
        (self.root / "tests").mkdir()
        self.launcher = self.root / "scripts/run-tests.sh"
        shutil.copyfile(ROOT / "scripts/run-tests.sh", self.launcher)
        checker = ROOT / "scripts/suite_completion.py"
        shutil.copyfile(checker, self.launcher.with_name(checker.name))
        (self.root / "tests/state_isolation_tests.py").write_text(
            "import subprocess, sys\nraise SystemExit(subprocess.run(sys.argv[3:]).returncode)\n",
            encoding="ascii")
        for binary in ("AnamorphTests", "AnamorphStateTests"):
            path = self.build / binary
            body = f"#!/bin/sh\nprintf 'started {binary}\\n'\n"
            if binary == "AnamorphTests":
                self.payload = self.build / "output"
                self.payload.write_bytes(DSP)
                body += """cat "$(dirname "$0")/output"
printf '%s\\n' "$fixture_stderr" >&2
exit "$fixture_exit"
"""
            path.write_text(body, encoding="ascii")
            path.chmod(0o700)

    def run_gate(self, **changes):
        environment = os.environ.copy()
        environment.pop("ANAMORPH_TEST_RUNNER", None)
        environment.update(fixture_exit="0", fixture_stderr="fixture diagnostic")
        environment.update(changes)
        return subprocess.run(["bash", str(self.launcher)], cwd=self.root, env=environment, text=True,
                              capture_output=True, check=False, timeout=15)

    def assert_stopped(self, result, diagnostic):
        self.assertEqual(result.returncode, 1, result)
        self.assertIn(diagnostic, result.stderr)
        self.assertNotIn("started Anamorph", result.stdout)

    def test_unique_executables_run_in_order(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("started ")],
                         ["started AnamorphTests", "started AnamorphStateTests"])

    def test_runner_prefix_and_crlf(self):
        self.payload.write_bytes(DSP.replace(b"\n", b"\r\n"))
        prefix = self.root / "prefix"
        prefix.write_text('#!/bin/sh\necho "$1 $(basename "$2")"\nexec "$2"\n', encoding="ascii")
        prefix.chmod(0o700)
        result = self.run_gate(ANAMORPH_TEST_RUNNER="prefix prefixed",
                               PATH=str(self.root) + os.pathsep + os.environ["PATH"])
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("prefixed ")],
                         ["prefixed AnamorphTests", "prefixed AnamorphStateTests"])
        self.assertIn("fixture diagnostic", result.stdout)

    def test_invalid_dsp_never_starts_state(self):
        banner, count, passed = DSP.splitlines(keepends=True)
        for payload in (b"", b"Anamorph state-compatibility self-tests\n19 checks, 0 failure(s)\n",
                        count, count + passed, banner + count, DSP[:-1], DSP.replace(b"19", b"0"),
                        banner + passed + count, DSP + count, DSP + passed, DSP + b"  [FAIL] after\n",
                        b"TESTS FAILED\n" + DSP, DSP + b"18 checks, 1 failures\n"):
            with self.subTest(payload=payload):
                self.payload.write_bytes(payload)
                result = self.run_gate()
                self.assertEqual(result.returncode, 1, result)
                self.assertIn("dsp completion:", result.stderr)
                self.assertIn("started AnamorphTests", result.stdout)
                self.assertIn("fixture diagnostic", result.stdout)
                self.assertNotIn("started AnamorphStateTests", result.stdout)

    def test_failed_check_on_stderr(self):
        result = self.run_gate(fixture_stderr="[FAIL] last check")
        self.assertEqual(result.returncode, 1, result)
        self.assertIn("[FAIL] last check", result.stdout)
        self.assertNotIn("started AnamorphStateTests", result.stdout)

    def test_native_exit_takes_precedence(self):
        for status in (23, 127):
            for payload in (b"", DSP):
                with self.subTest(status=status, payload=payload):
                    self.payload.write_bytes(payload)
                    result = self.run_gate(fixture_exit=str(status))
                    self.assertEqual(result.returncode, status, result)
                    self.assertIn("started AnamorphTests", result.stdout)
                    self.assertNotIn("started AnamorphStateTests", result.stdout)

    def test_missing_runner_preserves_shell_status(self):
        # Under errexit a missing path can return 1 in Bash 3.2 and 127 in
        # newer Bash. Measure this shell directly, without the output checker.
        missing = "./missing-runner"
        reference = subprocess.run(
            ["bash", "-c", 'set -euo pipefail; "$1" "$2"', "direct",
             missing, str(self.build / "AnamorphTests")],
            cwd=self.root, text=True, capture_output=True, check=False, timeout=15)
        self.assertGreater(reference.returncode, 0, reference)
        self.assertIn(missing, reference.stderr)

        failed = self.run_gate(ANAMORPH_TEST_RUNNER=missing)
        self.assertEqual(failed.returncode, reference.returncode, failed)
        self.assertIn(missing, failed.stdout.partition("\n")[2])
        self.assertIn("dsp completion:", failed.stderr)
        self.assertNotIn("started Anamorph", failed.stdout)

    def test_missing_build_stops_before_launch(self):
        self.build.rename(self.root / "not-build")
        self.assert_stopped(self.run_gate(), "build first")

    def test_missing_state_suite_stops_before_dsp(self):
        (self.build / "AnamorphStateTests").unlink()
        self.assert_stopped(self.run_gate(), "AnamorphStateTests not found")

    def test_ambiguous_state_suite_stops_before_dsp(self):
        other = self.build / "other"
        other.mkdir()
        shutil.copyfile(self.build / "AnamorphStateTests", other / "AnamorphStateTests")
        self.assert_stopped(self.run_gate(), "AnamorphStateTests is ambiguous")

    def test_partial_find_results_stop_before_either_suite(self):
        tools = self.root / "tools"
        tools.mkdir()
        find = tools / "find"
        # Emit real results, then simulate a failed directory traversal. This
        # works independently of platform permission bits and effective UID.
        find.write_text("""#!/bin/sh
"$ANAMORPH_FIXTURE_FIND" "$@" || exit $?
if [ "$5" = "$ANAMORPH_FIXTURE_FAILED_SEARCH" ]; then
    printf 'fixture: incomplete enumeration\\n' >&2
    exit 23
fi
""", encoding="ascii")
        find.chmod(0o700)
        real_find = shutil.which("find")
        self.assertIsNotNone(real_find)
        for binary in ("AnamorphTests", "AnamorphStateTests"):
            with self.subTest(binary=binary):
                result = self.run_gate(PATH=str(tools) + os.pathsep + os.environ["PATH"],
                                       ANAMORPH_FIXTURE_FIND=real_find,
                                       ANAMORPH_FIXTURE_FAILED_SEARCH=binary)
                self.assert_stopped(result, "fixture: incomplete enumeration")
                self.assertIn(f"{binary} search did not complete", result.stderr)


if __name__ == "__main__":
    unittest.main()
