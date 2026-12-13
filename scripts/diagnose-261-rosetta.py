"""Controlled Test 69 comparison on actual Rosetta and native Intel hosts."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time


BASE = "50bcc6ea2a752ef872f8ec234935ad8d37e7d667"
JUCE = "654bdbc7a9db0dae90849b44abe91f339e9f0768"
PATCH = Path("cmake/patches/juce-9.0.6-darwin-ordered-confirmation.patch")
DSP = "AnamorphTests"
STATE = "AnamorphStateTests"
ARCH = ["/usr/bin/arch", "-x86_64"]
VARIANTS = ("baseline", "diagnostic")
CACHE = "ccache-macos-universal-48943901753"


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="ascii")


def manifest(root):
    files = sorted(path for path in root.rglob("*") if path.is_file() and path != root / "SHA256SUMS")
    if any(path.is_symlink() for path in files):
        raise ValueError("Unexpected symlink in evidence")
    return "".join(f"{sha(path)}  {path.relative_to(root).as_posix()}\n" for path in files)


class Campaign:
    def __init__(self, evidence, deadline):
        self.evidence = evidence
        self.deadline = time.monotonic() + deadline
        self.results = []

    def run(self, name, command, cwd, *, limit=30, env=None):
        command = [str(arg) for arg in command]
        env = env or {}
        base = self.evidence / name
        base.parent.mkdir(parents=True, exist_ok=True)
        seconds = max(0, min(limit, self.deadline - time.monotonic()))
        receipt = dict(command=command, cwd=str(cwd), environment=env, start_utc=utc(), timeout_seconds=seconds)
        current_env = os.environ.copy()
        receipt["environment_cleared"] = ["ANAMORPH_TESTS_NO_FTZ", "ANAMORPH_MATCH_REPREPARE_DUMP"]
        for variable in receipt["environment_cleared"]:
            current_env.pop(variable, None)
        current_env.update(env)
        process = None
        print(shlex.join(command), flush=True)
        try:
            with base.with_suffix(".stdout").open("wb") as out, base.with_suffix(".stderr").open("wb") as err:
                if seconds == 0:
                    receipt["not_executed"] = "campaign deadline reached"
                    return None
                process = subprocess.Popen(command, cwd=cwd, env=current_env, stdout=out, stderr=err, start_new_session=True)
                try:
                    process.wait(timeout=seconds)
                except subprocess.TimeoutExpired:
                    receipt["timed_out"] = True
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait(timeout=5)
        finally:
            receipt.update(end_utc=utc(), exit=process.returncode if process else None)
            write_json(base.with_suffix(".json"), receipt)
        return None if receipt.get("timed_out") else receipt["exit"]

    def require(self, name, command, cwd, *, limit=30):
        if self.run(name, command, cwd, limit=limit) != 0:
            raise ValueError(f"Required command failed: {name}")
        return (self.evidence / name).with_suffix(".stdout").read_bytes().strip()

    def host(self, intel):
        cwd = self.evidence
        translated = ["/usr/sbin/sysctl", "-n", "sysctl.proc_translated"]
        self.require("host/system", ["/usr/bin/uname", "-a"], cwd)
        self.require("host/os", ["/usr/bin/sw_vers"], cwd)
        self.run("host/cpu", ["/usr/sbin/sysctl", "hw.model", "hw.machine", "hw.physicalcpu", "hw.logicalcpu"], cwd)
        self.run("host/cpu-options", ["/usr/sbin/sysctl", "hw.optional.arm64", "machdep.cpu.brand_string"], cwd)
        write_json(cwd / "host/environment.json", {key: os.environ.get(key) for key in
                   ("ImageOS", "ImageVersion", "RUNNER_ARCH", "RUNNER_OS", "ROSETTA_ADVERTISE_AVX",
                    "ANAMORPH_DIAGNOSTIC_CACHE_HIT", "CCACHE_READONLY", "CCACHE_COMPILERCHECK")})
        machine = self.require("host/machine", ["/usr/bin/uname", "-m"], cwd)
        if machine != (b"x86_64" if intel else b"arm64"):
            raise ValueError("Wrong native host architecture")
        if intel:
            status = self.run("host/translation", translated, cwd)
            value = (cwd / "host/translation.stdout").read_bytes().strip()
            error = (cwd / "host/translation.stderr").read_bytes().lower()
            if not ((status == 0 and value == b"0") or (status == 1 and b"unknown oid" in error)):
                raise ValueError("Native Intel identity could not be established")
            return
        if self.require("host/translation", ARCH + translated, cwd) != b"1":
            raise ValueError("Actual Rosetta translation could not be established")
        commands = {"clang": ["/usr/bin/xcrun", "clang++", "--version"], "xcode": ["/usr/bin/xcodebuild", "-version"],
                    "sdk": ["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-version"],
                    "cmake": ["cmake", "--version"], "ninja": ["ninja", "--version"]}
        for name, cmd in commands.items():
            self.require(f"host/{name}", cmd, cwd)
        source = cwd / "host/avx2.c"
        source.write_text("#include <immintrin.h>\n"
                          "int main(void){__m256i a=_mm256_set1_epi32(1);a=_mm256_add_epi32(a,a);"
                          "return _mm256_extract_epi32(a,0)-2;}\n", encoding="ascii")
        program = source.with_suffix("")
        self.require("host/avx2-build", ["/usr/bin/cc", "-arch", "x86_64", "-march=haswell",
                                        "-O0", source, "-o", program], cwd)
        self.require("host/avx2-rosetta", ARCH + [program], cwd)

    def build(self, variant, source):
        out = self.evidence / variant
        commit = self.require(f"{variant}/revision", ["git", "rev-parse", "HEAD"], source).decode("ascii")
        tree = self.require(f"{variant}/tree", ["git", "rev-parse", "HEAD^{tree}"], source).decode("ascii")
        if self.require(f"{variant}/status", ["git", "status", "--porcelain=v1"], source):
            raise ValueError(f"The {variant} checkout is dirty")
        if commit != (BASE if variant == "baseline" else os.environ.get("GITHUB_SHA")):
            raise ValueError(f"Unexpected {variant} source identity")
        if variant == "diagnostic":
            paths = set(self.require(f"{variant}/paths", ["git", "diff", "--name-only", BASE, "HEAD"],
                                     source).decode("ascii").splitlines())
            allowed = {"tests/dsp_tests.cpp", "tests/match_reprepare_diagnostic.h", "scripts/diagnose-261-rosetta.py",
                       ".github/workflows/build.yml", ".github/workflows/261-rosetta-diagnostic.yml",
                       "docs/DOCUMENTATION_COVERAGE.md", "docs/procedures/TESTING.md"}
            if not paths <= allowed or "tests/dsp_tests.cpp" not in paths:
                raise ValueError(f"Unexpected diagnostic source scope: {sorted(paths)}")
            self.require(f"{variant}/source-diff", ["git", "diff", "--binary", BASE, "HEAD"], source)
        cache_hit = os.environ.get("ANAMORPH_DIAGNOSTIC_CACHE_HIT") == "true"
        launcher = "ccache" if cache_hit and shutil.which("ccache") else ""
        build = source / "build"
        self.require(f"{variant}/configure", ["cmake", "-S", source, "-B", build, "-G", "Ninja",
                     "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64",
                     "-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
                     f"-DCMAKE_C_COMPILER_LAUNCHER={launcher}", f"-DCMAKE_CXX_COMPILER_LAUNCHER={launcher}",
                     "-DANAMORPH_BUILD_NUMBER=3132"], source, limit=600)
        for name in ("CMakeCache.txt", "compile_commands.json"):
            shutil.copyfile(build / name, out / name)
        commands = (out / "compile_commands.json").read_text(encoding="utf-8")
        if "-march=haswell" not in commands or "-ffp-contract=off" not in commands:
            raise ValueError("The configured x86_64 toolchain flags differ")
        receipts = list(build.glob("juce-darwin-*/juce-src/anamorph-effective-juce.txt"))
        if len(receipts) != 1:
            raise ValueError(f"Expected one effective JUCE receipt in {variant}")
        lines = receipts[0].read_text(encoding="ascii").splitlines()
        if len(lines) != 3 or lines[:2] != [JUCE, sha(source / PATCH)] or not re.fullmatch(r"[0-9a-f]{64}", lines[2]):
            raise ValueError(f"Unexpected prepared dependency in {variant}")
        shutil.copyfile(receipts[0], out / "anamorph-effective-juce.txt")
        self.require(f"{variant}/build", ["cmake", "--build", build, "--config", "Release", "--target", DSP, STATE,
                                         "--verbose"], source, limit=1300)
        identity = dict(commit=commit, tree=tree, dependency=lines, build_number=3132, compiler_cache=launcher,
                        requested_cache_key=CACHE, cache_hit=cache_hit, prepared_source=str(receipts[0].parent))
        for target in (DSP, STATE):
            binary = build / f"{target}_artefacts/Release/{target}"
            universal = out / f"{target}-universal"
            thin = out / f"{target}-x86_64"
            if set(self.require(f"{variant}/{target}-arches", ["lipo", "-archs", binary], source).split()) != {b"arm64", b"x86_64"}:
                raise ValueError(f"Expected a universal Mach-O: {binary}")
            shutil.copy2(binary, universal)
            self.require(f"{variant}/{target}-uuid", ["/usr/bin/dwarfdump", "--uuid", universal], source)
            self.require(f"{variant}/{target}-linked", ["/usr/bin/otool", "-L", universal], source)
            self.require(f"{variant}/{target}-slice", ["lipo", universal, "-thin", "x86_64", "-output", thin], source)
            identity[target] = dict(universal_sha256=sha(universal), x86_64_sha256=sha(thin), run_path=str(binary))
        write_json(out / "identity.json", identity)
        if launcher:
            self.run(f"{variant}/cache-stats", ["ccache", "--show-stats"], source)

    def exercise(self, variant, executable, source, *, intel, focused, arm=False):
        case = f"{variant}-{'focused' if focused else 'full-dsp' if intel or arm else 'full-dsp-state'}"
        if arm:
            case = f"arm64-{case}"
        for attempt in range(1, 2 if intel or arm or focused else 4):
            name = f"runs/{case}-{attempt}"
            env = {} if intel or arm else {"ROSETTA_ADVERTISE_AVX": "1"}
            dump = self.evidence / f"{name}-samples.bin"
            if variant == "diagnostic":
                env["ANAMORPH_MATCH_REPREPARE_DUMP"] = str(dump)
            command = (["/usr/bin/arch", "-arm64"] if arm else ARCH) + [executable]
            if focused:
                command.append("--match-reprepare")
            if not focused and not intel and not arm:
                command = ["bash", source / "scripts/run-tests.sh"]
                env["ANAMORPH_TEST_RUNNER"] = "arch -x86_64"
            result = self.run(name, command, source, env=env, limit=240)
            record = dict(case=case, attempt=attempt, exit=result, mode="native Intel" if intel else ("native arm64" if arm else "Rosetta"))
            output = (self.evidence / f"{name}.stdout").read_bytes()
            dsp_completed = bool(re.search(rb"(?m)^\d+ checks, \d+ failures\s*$", output))
            state_expected = not intel and not arm and not focused
            state_completed = (state_expected
                               and bool(re.search(rb"(?m)^\d+ checks, \d+ failure\(s\)\s*$", output))
                               and b"State filesystem isolation:" in output)
            record.update(dsp_completed=dsp_completed, state_expected=state_expected, state_completed=state_completed,
                          complete=dsp_completed and (not state_expected or state_completed))
            if variant == "diagnostic":
                record["capture"] = {}
                for file, size in ((dump, 385776), (Path(f"{dump}.input"), 2314240)):
                    record["capture"][file.name] = (
                        dict(bytes=file.stat().st_size, sha256=sha(file), complete=file.stat().st_size == size)
                        if file.is_file() else dict(complete=False, reason="no raw capture produced"))
                record["capture_complete"] = all(item["complete"] for item in record["capture"].values())
            self.results.append(record)
            if result != 0 or not record["complete"] or not record.get("capture_complete", True):
                break

    def replay(self, sources, inputs, intel):
        executables = {}
        for variant in VARIANTS:
            received = inputs / variant
            identity = json.loads((received / "identity.json").read_text(encoding="ascii"))
            for target in (DSP, STATE):
                binary = received / f"{target}-universal"
                thin = received / f"{target}-x86_64"
                record = identity[target]
                if sha(binary) != record["universal_sha256"] or sha(thin) != record["x86_64_sha256"]:
                    raise ValueError(f"Retained {variant} {target} identity mismatch")
                if not intel and sha(Path(record["run_path"])) != sha(binary):
                    raise ValueError(f"Retained {variant} {target} differs from the executable to be run")
            executable = received / f"{DSP}-universal"
            if intel:
                executable.chmod(executable.stat().st_mode | 0o100)
                extracted = self.evidence / f"{variant}-x86_64"
                self.require(f"{variant}/intel-slice", ["lipo", executable, "-thin", "x86_64", "-output", extracted],
                             self.evidence)
                if sha(extracted) != identity[DSP]["x86_64_sha256"]:
                    raise ValueError(f"The transferred {variant} binary selects different x86_64 bytes")
                write_json(self.evidence / f"{variant}-identity.json", identity)
            else:
                executable = Path(identity[DSP]["run_path"])
            executables[variant] = executable
        for variant, focused in (("baseline", False), ("diagnostic", False), ("diagnostic", True)):
            self.exercise(variant, executables[variant], sources[variant], intel=intel, focused=focused)
        if not intel:
            for variant in VARIANTS:
                self.exercise(variant, executables[variant], sources[variant], intel=False, focused=False, arm=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("rosetta", "intel"):
        command = sub.add_parser(mode)
        command.add_argument("--evidence", type=Path, required=True)
        for name in VARIANTS if mode == "rosetta" else ("inputs",):
            command.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True)
    intel = args.mode == "intel"
    campaign = Campaign(evidence, 12 * 60 if intel else 65 * 60)
    summary = dict(mode=args.mode, workflow_sha=os.environ.get("GITHUB_SHA"), run_id=os.environ.get("GITHUB_RUN_ID"),
                   run_attempt=os.environ.get("GITHUB_RUN_ATTEMPT"), start_utc=utc(), results=campaign.results)
    error = None
    try:
        if sys.platform != "darwin":
            raise ValueError("Actual macOS execution is required")
        campaign.host(intel)
        if intel:
            inputs = args.inputs.resolve(strict=True)
            if (inputs / "SHA256SUMS").read_text(encoding="ascii") != manifest(inputs):
                raise ValueError("Transferred evidence manifest does not match")
            shutil.copyfile(inputs / "SHA256SUMS", evidence / "rosetta-inputs.sha256")
            sources = {variant: evidence for variant in VARIANTS}
        else:
            sources = {variant: getattr(args, variant).resolve(strict=True) for variant in VARIANTS}
            for variant in VARIANTS:
                campaign.build(variant, sources[variant])
            inputs = evidence
        campaign.replay(sources, inputs, intel)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        error = str(exc)
        print(f"Rosetta investigation incomplete: {error}", file=sys.stderr)
    finally:
        summary.update(end_utc=utc(), error=error)
        write_json(evidence / "summary.json", summary)
        (evidence / "SHA256SUMS").write_text(manifest(evidence), encoding="ascii")
    return int(error is not None or any(result["exit"] != 0 or not result["complete"] or not result.get("capture_complete", True)
                                        for result in campaign.results))


if __name__ == "__main__":
    sys.exit(main())
