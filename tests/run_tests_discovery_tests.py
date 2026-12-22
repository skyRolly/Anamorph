#!/usr/bin/env python3
"""Exercise the POSIX suite launcher's discovery with test-owned stubs."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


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
        (self.root / "tests/state_isolation_tests.py").write_text(
            "import subprocess, sys\nraise SystemExit(subprocess.run(sys.argv[3:]).returncode)\n",
            encoding="ascii")
        for binary in ("AnamorphTests", "AnamorphStateTests"):
            path = self.build / binary
            path.write_text(f"#!/bin/sh\nprintf 'started {binary}\\n'\n", encoding="ascii")
            path.chmod(0o700)

    def run_gate(self, **changes):
        environment = os.environ.copy()
        environment.pop("ANAMORPH_TEST_RUNNER", None)
        environment.update(changes)
        return subprocess.run(["bash", str(self.launcher)], env=environment, text=True,
                              capture_output=True, check=False)

    def assert_stopped(self, result, diagnostic):
        self.assertEqual(result.returncode, 1, result)
        self.assertIn(diagnostic, result.stderr)
        self.assertNotIn("started Anamorph", result.stdout)

    def test_unique_executables_run_in_order(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("started ")],
                         ["started AnamorphTests", "started AnamorphStateTests"])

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
