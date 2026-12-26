"""Check generated source, header, compiler and link inputs before attribution."""
from hashlib import sha256
import json
from pathlib import Path
import shlex
import sys


def require(condition, message):
    if not condition:
        raise SystemExit(message)


build = Path(sys.argv[1])
profile, juce_pin = sys.argv[2:4]
require(profile in {"production", "diagnostic"}, "unknown source profile")
deps, link = [Path(p).read_text() for p in sys.argv[4:]]
entries = json.loads((build / "compile_commands.json").read_text())
macro = "-DANAMORPH_LR4_DIAGNOSTIC=1"
diagnostic = profile == "diagnostic"
crossover = {"MonoMaker.cpp", "MultibandWidth.cpp", "SoloMonitor.cpp"}
core = crossover | {"AnamorphEngine.cpp", "dsp_tests.cpp"}
test_commands = {}
shipping_commands = {}
effective_receipts = set()
for entry in entries:
    path = Path(entry["file"])
    if path.name not in core:
        continue
    command = entry["command"]
    args = shlex.split(command)
    if "CMakeFiles/Anamorph.dir/" in command and path.name in crossover:
        require(path.parent.name == "lr4_production" and macro not in args, "shipping crossover selection differs")
        shipping_commands[path.name] = str(path)
    if "CMakeFiles/AnamorphTests.dir/" not in command:
        continue
    require(path.name not in test_commands, f"duplicate test source for {path.name}")
    if path.name in crossover:
        require(path.parent.name == ("dsp" if diagnostic else "lr4_production"),
                f"wrong crossover implementation {path}")
    require((macro in args) == diagnostic, f"wrong test target macro for {path.name}")
    require(all(flag in args for flag in ("-fsanitize=realtime", "-DANAMORPH_RTSAN_LANE=1",
                                        "-fno-omit-frame-pointer", "-ffp-contract=off")),
            f"instrumentation or FP flags missing for {path.name}")
    for arg in args:
        path_arg = arg[2:] if arg.startswith("-I") else arg
        if path_arg.startswith("/") and path_arg.endswith("/juce-src/modules"):
            effective_receipts.add(Path(path_arg).parent / "anamorph-effective-juce.txt")
    test_commands[path.name] = {"source": str(path), "command": command,
                                "source_sha256": sha256(path.read_bytes()).hexdigest()}

require(set(test_commands) == core, "an expected test source is missing")
require(set(shipping_commands) == crossover, "an expected shipping source is missing from generated commands")
require(len(effective_receipts) == 1, "expected one effective JUCE receipt")
(receipt,) = effective_receipts
identity = receipt.read_text().splitlines()
require(identity == [juce_pin,
                     "7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d",
                     "2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6"],
        "wrong Linux effective JUCE identity")
test_dependencies = [part for part in deps.split("\n\n")
                     if part.startswith("CMakeFiles/AnamorphTests.dir/")]
header = "/src/dsp/" + ("" if diagnostic else "lr4_production/") + "LR4Xover.h"
require(any(line.strip().endswith(header) for part in test_dependencies for line in part.splitlines()),
        "Ninja dependencies did not record the selected crossover header")
if diagnostic:
    require(not any("/src/dsp/lr4_production/LR4Xover.h" in part for part in test_dependencies),
            "diagnostic test depends on production LR4 header")
require("-fsanitize=realtime" in shlex.split(link), "RTSan missing from actual link command")
require("AnamorphTests_artefacts/RelWithDebInfo/AnamorphTests" in link, "unexpected link output")
for name in crossover:
    path = ("" if diagnostic else "lr4_production/") + name
    require(f"CMakeFiles/AnamorphTests.dir/src/dsp/{path}.o" in link,
            f"link did not use the selected {name}")
print(json.dumps({"profile": profile, "test_commands": test_commands,
                  "generated_shipping_sources": shipping_commands, "test_header": header,
                  "juce_receipt_path": str(receipt), "effective_juce": identity}, indent=2))
