"""Check one full DSP or State process's output, independently of its exit code."""
import re


DSP = b"=== Anamorph DSP self-tests ==="
STATE = b"Anamorph state-compatibility self-tests"
PRESET = b"State test 8: preset save -> reload round-trip + exclusions"
PASSED = b"ALL TESTS PASSED"
EXPECTED = {
    "dsp": (DSP, b"failures", PASSED),
    "state": (STATE, PRESET, b"failure(s)"),
}
SUMMARY = re.compile(rb"[1-9][0-9]* checks, 0 (failures|failure\(s\))")
# Catch malformed or prefixed verdicts too. State intentionally reports
# "gate (b) manifest edited: 2 checks, 1 failed" inside a negative test.
RESULT = re.compile(rb"^\s*[+-]?\d+\s+checks\s*,|checks\s*,\s*[+-]?\d+\s+failure")


class SuiteCompletion:
    def __init__(self, suite):
        self.expected = EXPECTED[suite]
        self.index = 0
        self.error = None

    def observe(self, raw):
        """Observe a single binary line. The caller keeps draining after errors."""
        if self.error:
            return
        if b"[FAIL]" in raw or b"TESTS FAILED" in raw:
            self.error = "explicit failed check or suite"
            return

        line = raw[:-2] if raw.endswith(b"\r\n") else raw[:-1]
        if RESULT.search(raw):
            match = SUMMARY.fullmatch(line)
            marker = match.group(1) if match else None
        elif any(token in raw for token in (DSP, STATE, b"State test 8:", PASSED)):
            marker = line
        else:
            return

        if not raw.endswith(b"\n") or marker is None:
            self.error = "malformed or truncated suite result"
        elif self.index == len(self.expected) or marker != self.expected[self.index]:
            self.error = "unexpected or out-of-order suite result"
        else:
            self.index += 1

    def problem(self):
        if self.error:
            return self.error
        if self.index != len(self.expected):
            return "missing " + self.expected[self.index].decode("ascii")
        return None
