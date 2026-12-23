"""Identify the actual recovery path in the retained sanitizer stack."""
from pathlib import Path
import re
import subprocess
import sys

binary = Path(sys.argv[1])
log = Path(sys.argv[2]).read_text()
frames = "\n".join(line for line in log.splitlines() if re.match(r"\s+#\d+\s", line))
expected = ("diagnosticRecoveryCanary", "LR4Xover::recover", "AnamorphEngine::process")
if not all(symbol in frames for symbol in expected):
    offsets = re.findall(r"\(" + re.escape(str(binary)) + r"\+(0x[0-9a-f]+)\)", frames)
    if offsets:
        frames += "\n" + subprocess.check_output(
            ["addr2line", "-C", "-f", "-i", "-e", str(binary), *offsets], text=True,
            timeout=30)
print(frames)
cursor = 0
for symbol in expected:
    found = frames.find(symbol, cursor)
    if found == -1:
        raise SystemExit("The detector report did not identify the expected recovery stack")
    cursor = found + len(symbol)
