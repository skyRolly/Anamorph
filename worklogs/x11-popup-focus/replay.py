"""Link the diagnostic against an isolated Release State-test build."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess

BASELINE = "e1607daff23bdd2bb9840cd1c63a4dd5655d9d15"
JUCE = "654bdbc7a9db0dae90849b44abe91f339e9f0768"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build", type=Path, help="configured and built AnamorphStateTests Ninja directory")
parser.add_argument("output", type=Path, help="output executable in an existing scratch directory")
parser.add_argument("--original", action="store_true", help="compile the retained historical diagnostic")
args = parser.parse_args()

build = args.build.resolve()
out = args.output.resolve()
cache = (build / "CMakeCache.txt").read_text()

def cmake_value(name):
    return re.search(rf"^{name}:[^=\n]+=(.+)$", cache, re.MULTILINE).group(1)

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

root = Path(cmake_value("CMAKE_HOME_DIRECTORY"))
if git(root, "rev-parse", "HEAD") != BASELINE or git(root, "status", "--porcelain", "--untracked-files=no"):
    parser.error("build from the exact clean baseline")
if cmake_value("CMAKE_BUILD_TYPE") != "Release":
    parser.error("use the documented Release configuration")
if git(Path(cmake_value("ANAMORPH_JUCE_PATH")), "rev-parse", "HEAD") != JUCE:
    parser.error("use the exact pinned JUCE checkout via ANAMORPH_JUCE_PATH")

entries = json.loads((build / "compile_commands.json").read_text())
entry = next(e for e in entries if e["file"] == str(root / "tests/state_tests.cpp"))
command = shlex.split(entry["command"])
old_object = command[command.index("-o") + 1]
new_object = out.with_suffix(".main.o")
evidence = Path(__file__).resolve().parent
source = evidence / ("original/GuiFocus.cpp" if args.original else "followup/FocusedPopup.cpp")
command[command.index("-o") + 1] = str(new_object)
command[command.index("-c") + 1] = str(source)
command.extend(("-O2", "-iquote", str(root / "tests")))

commands = subprocess.check_output([cmake_value("CMAKE_MAKE_PROGRAM"), "-C", str(build),
                                    "-t", "commands", "AnamorphStateTests"], text=True)
link = next(shlex.split(part) for line in reversed(commands.splitlines()) for part in line.split(" && ")
            if " -o AnamorphStateTests_artefacts/" in part)
link[link.index(old_object)] = str(new_object)
link[link.index("-o") + 1] = str(out)
link = [arg for arg in link if not arg.startswith("-Wl,--dependency-file=")]

out.with_suffix(".commands.json").write_text(json.dumps([command, link], indent=2) + "\n")
subprocess.run(command, cwd=build, check=True)
subprocess.run(link, cwd=build, check=True)
