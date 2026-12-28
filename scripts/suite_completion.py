"""Check one DSP, State or Win32 replay process's output, independently of its exit code."""
import argparse
from pathlib import Path
import re
import subprocess
import sys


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
RESULT = re.compile(rb"^\s*[+-]?\d+\s+checks\b|checks\s*,\s*[+-]?\d+\s+failure")


class SuiteCompletion:
    def __init__(self, suite):
        self.expected = EXPECTED[suite]
        self.index = 0
        self.error = None

    def observe(self, raw):
        """Observe a single binary line. The caller keeps draining after errors."""
        if self.error:
            return
        if b"[FAIL]" in raw or b"TESTS FAIL" in raw:
            self.error = "explicit failed check or suite"
            return

        line = raw[:-2] if raw.endswith(b"\r\n") else raw[:-1]
        if RESULT.search(raw):
            match = SUMMARY.fullmatch(line)
            marker = match.group(1) if match else None
        elif any(token in raw for token in (DSP, STATE, b"State test 8:", b"ALL TESTS ")):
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


class ReplayCompletion:
    """The Win32 probe writes a single verdict to stdout. Diagnostics use stderr."""
    result = re.compile(rb"[1-9][0-9]* checks, 0 failures in test-owned Win32 replay; "
                        rb"constructed messages, 48 kHz/128, no audio device\r?\n")

    def __init__(self):
        self.seen = False
        self.error = None

    def observe(self, raw):
        if self.seen:
            self.error = "duplicate or unexpected Win32 replay output"
        elif not self.result.fullmatch(raw):
            self.error = "malformed or truncated Win32 replay result"
        self.seen = True

    def problem(self):
        return self.error if self.seen else "missing Win32 replay result"


def check_stream(suite, stream):
    """Forward one child's bytes, including diagnostics after a failure."""
    result = ReplayCompletion() if suite == "replay" else SuiteCompletion(suite)
    for raw in stream:
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        result.observe(raw)
    error = result.problem()
    if error:
        print(f"{suite} completion: {error}", file=sys.stderr)
    return int(error is not None)


def run_checked(suite, command):
    """Own the child and its binary stdout together. Leave stderr live."""
    try:
        child = subprocess.Popen(command, stdout=subprocess.PIPE)
    except OSError as error:
        print(f"{suite} launch failed: {error} ({command[0]})", file=sys.stderr)
        return 1

    with child:
        completion = check_stream(suite, child.stdout)
    # Windows reports a DWORD. Return the same bits as a signed process exit.
    code = child.returncode
    if code > 0x7fffffff:
        code -= 1 << 32
    return code or completion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=(*EXPECTED, "replay"))
    parser.add_argument("path", help="One child log, - for stdin, or the executable with --run")
    parser.add_argument("--run", action="store_true", help="Launch Windows DSP or the Win32 replay")
    args = parser.parse_args()
    if args.run:
        path = Path(args.path)
        if path.is_absolute():
            if args.suite == "dsp" and path.name.lower() == "anamorphtests.exe":
                return run_checked(args.suite, [args.path])
            if args.suite == "replay" and path.name.lower() == "anamorphstatetests.exe":
                return run_checked(args.suite, [args.path, "--editor-windows-return-key-probe"])
        parser.error("--run requires the full Windows executable path for DSP or replay")
    if args.path == "-":
        return check_stream(args.suite, sys.stdin.buffer)
    with open(args.path, "rb") as stream:
        return check_stream(args.suite, stream)


if __name__ == "__main__":
    sys.exit(main())
