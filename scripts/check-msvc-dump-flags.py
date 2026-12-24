#!/usr/bin/env python3
"""Verify the Windows A/B dump target's recorded compiler and linker inputs."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path, PureWindowsPath
import struct
import subprocess
import sys
import tempfile


RELEASE = PureWindowsPath("AnamorphDspDump.dir/Release")
EXE = PureWindowsPath("AnamorphDspDump_artefacts/Release/AnamorphDspDump.exe")
# Keep this set with AnamorphDSP and AnamorphDspDump in CMakeLists.txt.
FIRST_PARTY = frozenset(PureWindowsPath(name) for name in (
    "tests/dsp_dump.cpp", "src/dsp/AnamorphEngine.cpp", "src/dsp/HaasProcessor.cpp",
    "src/dsp/VelvetNoise.cpp", "src/dsp/ChorusEngine.cpp", "src/dsp/LoudnessMatch.cpp",
    "src/dsp/lr4_production/MonoMaker.cpp", "src/dsp/lr4_production/MultibandWidth.cpp",
    "src/dsp/lr4_production/SoloMonitor.cpp",
))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def path_in_build(value, base=None):
    path = PureWindowsPath(value.removeprefix("\\\\?\\"))
    if not path.is_absolute() and not path.anchor and base is not None:
        path = base / path
    require(path.is_absolute() and ".." not in path.parts, f"unbound path in command record: {value}")
    return path


def tokens(command):
    """Read the tracked command's Windows double quotes and escaped quotes."""
    args = []
    value = []
    quoted = False
    active = False
    i = 0
    while i < len(command):
        char = command[i]
        if char.isspace() and not quoted:
            if active:
                args.append("".join(value))
                value, active = [], False
            i += 1
            continue
        active = True
        if char == "\\":
            start = i
            while i < len(command) and command[i] == "\\":
                i += 1
            count = i - start
            if i < len(command) and command[i] == '"':
                value.append("\\" * (count // 2))
                if count % 2:
                    value.append('"')
                else:
                    quoted = not quoted
                i += 1
            else:
                value.append("\\" * count)
            continue
        if char == '"':
            require(i + 1 == len(command) or command[i + 1] != '"', "ambiguous adjacent quotes")
            quoted = not quoted
        else:
            value.append(char)
        i += 1
    require(not quoted, "unclosed quote in command record")
    if active:
        args.append("".join(value))
    require(args and not any(arg.startswith("@") for arg in args), "empty command or opaque response file")
    return args


def options(args, prefix):
    return [arg[len(prefix) + 1:] for arg in args
            if arg.startswith(("/", "-")) and arg[1:].lower().startswith(prefix)]


def records(raw):
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    groups = {}
    current = None
    for line in raw.decode(encoding).splitlines():
        if line.startswith("^"):
            paths = line[1:].split("|")
            current = tuple(path_in_build(path) for path in paths)
            require(len(current) == len(set(current)) and current not in groups, "duplicate command key")
            groups[current] = []
        else:
            require(current is not None and line.strip(), "invalid tracking log structure")
            groups[current].append(line)
    require(groups and all(groups.values()), "tracking log has no complete record")
    return groups


def source_key(source, home, build):
    if source.is_relative_to(build):
        parts = source.relative_to(build).parts
        require(len(parts) > 3 and parts[0].lower().startswith("juce-windows-") and
                tuple(part.lower() for part in parts[1:3]) == ("juce-src", "modules"),
                f"unrecognized generated compilation input: {source}")
        return PureWindowsPath(*parts)
    require(source.is_relative_to(home), f"compilation input lies outside this checkout: {source}")
    file = source.relative_to(home)
    require(file in FIRST_PARTY, f"unexpected first-party dump input: {file}")
    return file


def compiler_evidence(raw, home, build, profile):
    found = {}
    objects = set()
    for group, lines in records(raw).items():
        require(len(lines) == 1, "multiple command lines for one compiler key")
        args = tokens(lines[0])
        files = [source_key(path, home, build) for path in group]
        # CL options are case-sensitive. Refuse uncertain spellings even if
        # other records in the same build contain the expected option.
        arch_options = [arg for arg in args if arg[:6].lower() in ("/arch:", "-arch:")]
        require(arch_options == (["/arch:AVX2"] if profile == "B" else []),
                f"profile {profile} unexpected /arch or /fp for {files}")
        arch = options(args, "arch:")
        fp = options(args, "fp:")
        require(not fp, f"profile {profile} unexpected /arch or /fp for {files}")
        outputs = options(args, "fo")
        require(len(outputs) == 1 and outputs[0], "missing or conflicting compiler object path")
        output = path_in_build(outputs[0], build)
        is_directory = outputs[0].endswith(("\\", "/"))
        require(is_directory or len(files) == 1, "cannot associate multiple sources with one object")
        for source in files:
            obj = output / source.with_suffix(".obj").name if is_directory else output
            require(obj.parent == build / RELEASE and obj.suffix.lower() == ".obj",
                    f"compile writes outside the selected Release target: {obj}")
            require(source not in found and obj not in objects, "ambiguous source or object evidence")
            objects.add(obj)
            found[source] = {"source": source.as_posix().lower(), "object": obj.name.lower(), "arch": arch, "fp": fp}
    require(FIRST_PARTY <= found.keys(), "first-party Release target source closure is incomplete")
    return found, objects


def linker_evidence(command, written, build, objects):
    links, writes = records(command), records(written)
    require(len(links) == 1 and links.keys() == writes.keys(), "link command and write records do not match")
    key, lines = next(iter(links.items()))
    args = tokens(" ".join(lines))
    target = build / EXE
    out = options(args, "out:")
    machine = [value.lower() for value in options(args, "machine:")]
    require(len(out) == 1 and path_in_build(out[0], build) == target and set(machine) == {"x64"},
            "link does not name the selected Release x64 executable")
    writes_exes = [path_in_build(path, build) for path in writes[key] if path.lower().endswith(".exe")]
    require(writes_exes == [target], "the selected executable is absent or ambiguous in link write evidence")
    linked = [path_in_build(arg, build) for arg in args if arg.lower().endswith((".obj", ".res"))]
    require(len(linked) == len(key) and set(linked) == set(key), "link arguments and recorded input paths differ")
    require({obj for obj in linked if obj.suffix.lower() == ".obj"} == objects,
            "linked objects do not match the verified compiler inputs")


def read_cache(cache, home, build, profile):
    wanted = {"CMAKE_HOME_DIRECTORY", "CMAKE_CACHEFILE_DIR", "CMAKE_GENERATOR", "CMAKE_GENERATOR_PLATFORM",
              "ANAMORPH_BUILD_DSPDUMP", "ANAMORPH_LR4_DIAGNOSTIC_TOOLS", "ANAMORPH_X86_ISA_BASELINE"}
    result = {}
    for line in cache.splitlines():
        key, sep, entry = line.partition(":")
        if sep and key in wanted:
            _, equal, value = entry.partition("=")
            require(equal and key not in result, f"invalid cache record for {key}")
            result[key] = value
    require(result.keys() == wanted, "incomplete build/configuration cache")
    require(path_in_build(result["CMAKE_HOME_DIRECTORY"]) == home and
            path_in_build(result["CMAKE_CACHEFILE_DIR"]) == build, "cache names a different checkout or build")
    require(result["CMAKE_GENERATOR"].startswith("Visual Studio ") and
            result["CMAKE_GENERATOR_PLATFORM"].lower() in ("", "x64"), "unsupported target generator or platform")
    baseline = "OFF" if profile == "A" else "ON"
    require(result["ANAMORPH_BUILD_DSPDUMP"] == "ON" and result["ANAMORPH_LR4_DIAGNOSTIC_TOOLS"] == "OFF" and
            result["ANAMORPH_X86_ISA_BASELINE"] == baseline, "configured target selectors disagree with the A/B profile")


def verify_pe(exe):
    with exe.open("rb") as binary:
        header = binary.read(64)
        require(len(header) == 64 and header[:2] == b"MZ", "missing DOS header")
        offset, = struct.unpack_from("<I", header, 60)
        require(64 <= offset <= exe.stat().st_size - 26, "invalid PE header location")
        binary.seek(offset)
        pe = binary.read(26)
    require(pe[:6] == b"PE\0\0\x64\x86" and pe[24:26] == b"\x0b\x02", "expected x64 PE32+ executable")


def tracking_file(directory, pattern):
    matches = sorted(directory.glob(pattern))
    require(len(matches) == 1 and matches[0].resolve(strict=True) == matches[0], f"missing or ambiguous {pattern}")
    return matches[0]


def inspect(directory, home, build, profile):
    require(directory.resolve(strict=True) == directory, "build points outside its configured directory")
    cache = directory / "CMakeCache.txt"
    read_cache(cache.read_text(encoding="utf-8-sig"), home, build, profile)
    target_logs = directory.joinpath(*RELEASE.parts, "AnamorphDspDump.tlog")
    compile_log = tracking_file(target_logs, "CL.command.*.tlog")
    link_log = tracking_file(target_logs, "link.command.*.tlog")
    written_log = tracking_file(target_logs, "link.write.*.tlog")
    sources, objects = compiler_evidence(compile_log.read_bytes(), home, build, profile)
    linker_evidence(link_log.read_bytes(), written_log.read_bytes(), build, objects)
    for obj in objects:
        file = directory.joinpath(*obj.relative_to(build).parts)
        require(file.is_file() and file.resolve(strict=True) == file, f"linked target object not at {file}")
    exe = directory.joinpath(*EXE.parts)
    require(exe.resolve(strict=True) == exe, "dump executable points to another location")
    verify_pe(exe)
    return {"profile": profile, "path": exe.relative_to(directory.parent).as_posix(), "machine": "8664", "sha256": digest(exe),
            "sources": [sources[key] for key in sorted(sources)],
            "evidence_sha256": {str(path.relative_to(directory)): digest(path)
                                for path in (cache, compile_log, link_log, written_log)}}


def fixture(directory, home, build, profile):
    target = directory.joinpath(*RELEASE.parts)
    logs = target / "AnamorphDspDump.tlog"
    logs.mkdir(parents=True)
    cache = directory / "CMakeCache.txt"
    def write_cache(build_root):
        selectors = {"CMAKE_HOME_DIRECTORY": home, "CMAKE_CACHEFILE_DIR": build_root,
                     "CMAKE_GENERATOR": "Visual Studio fixture", "CMAKE_GENERATOR_PLATFORM": "x64",
                     "ANAMORPH_BUILD_DSPDUMP": "ON", "ANAMORPH_LR4_DIAGNOSTIC_TOOLS": "OFF",
                     "ANAMORPH_X86_ISA_BASELINE": "ON" if profile == "B" else "OFF"}
        cache.write_text("".join(f"{key}:INTERNAL={value}\n" for key, value in selectors.items()), encoding="utf-8")
    write_cache(build)
    flags = ["/arch:AVX2"] if profile == "B" else []
    command = subprocess.list2cmdline(["/c", f"/Fo{build / RELEASE}\\", '/DUSER_NOTE="/arch:SSE2"', *flags])
    leaves = sorted(FIRST_PARTY)
    rows = [f"^{home / leaf}\n{command}\n" for leaf in leaves]
    cl = logs / "CL.command.1.tlog"
    cl.write_text("".join(rows), encoding="utf-16")
    objects = [build / RELEASE / leaf.with_suffix(".obj").name for leaf in leaves]
    for obj in objects:
        (target / obj.name).touch()
    key = "^" + "|".join(map(str, objects))
    links = logs / "link.command.1.tlog"
    links.write_text(key + "\n" + subprocess.list2cmdline([f"/OUT:{build / EXE}", "/MACHINE:X64", "/machine:x64",
                                                           *map(str, objects)]) + "\n", encoding="utf-16")
    writes = logs / "link.write.1.tlog"
    writes.write_text(f"{key}\n{build / EXE}\n", encoding="utf-16")
    exe = directory.joinpath(*EXE.parts)
    exe.parent.mkdir(parents=True)
    pe = bytearray(90)
    pe[:2] = b"MZ"
    struct.pack_into("<I4sH", pe, 60, 64, b"PE\0\0", 0x8664)
    struct.pack_into("<H", pe, 88, 0x20B)
    exe.write_bytes(pe)
    return {"cl": cl, "links": links, "writes": writes, "rows": rows, "exe": exe,
            "write_cache": write_cache, "build": build}


def self_test():
    def rejected(check, reason):
        try:
            check()
        except ValueError as error:
            require(reason in str(error), f"fixture failed for a different reason: {error}")
        else:
            raise ValueError(f"fixture failed to detect {reason}")

    with tempfile.TemporaryDirectory(prefix="anamorph-msvc-evidence-") as temp:
        root = Path(temp).resolve()
        home = PureWindowsPath("C:/owned checkout [probe]")
        for profile in ("A", "B"):
            directory = root / f"build-{profile.lower()}"
            build = home / directory.name
            data = fixture(directory, home, build, profile)
            check = lambda: inspect(directory, home, build, profile)
            require(len(check()["sources"]) == len(FIRST_PARTY), "complete target was refused")
            original = data["cl"].read_bytes()
            rows = data["rows"]
            # Contradict one file only. The rest still have the expected flag.
            wrong = rows[0].replace(" /arch:AVX2", "") if profile == "B" else rows[0].rstrip() + " /arch:AVX2\n"
            data["cl"].write_text(wrong + "".join(rows[1:]), encoding="utf-16")
            rejected(check, "unexpected /arch or /fp")
            data["cl"].write_bytes(original)
            if profile == "A":
                continue
            for spelling in ("/ARCH:AVX2", "/arch:avx2"):
                wrong = rows[0].replace("/arch:AVX2", spelling)
                data["cl"].write_text(wrong + "".join(rows[1:]), encoding="utf-16")
                rejected(check, "unexpected /arch or /fp")
            for flag, reason in (("/arch:SSE2", "unexpected /arch or /fp"), ("/fp:contract", "unexpected /arch or /fp"),
                                 ('@"alternate command.rsp"', "opaque response file")):
                data["cl"].write_text(rows[0].rstrip() + " " + flag + "\n" + "".join(rows[1:]), encoding="utf-16")
                rejected(check, reason)
            data["cl"].write_text("".join(rows[1:]), encoding="utf-16")
            rejected(check, "source closure is incomplete")
            data["cl"].write_text("".join(rows) + rows[0], encoding="utf-16")
            rejected(check, "duplicate command key")
            data["cl"].unlink()
            for name, decoy in (
                ("Unrelated.vcxproj", "<AdditionalOptions>/arch:AVX2</AdditionalOptions>"),
                ("AnamorphDspDump.vcxproj", "<ClCompile Condition=\"'$(Configuration)|$(Platform)' == 'Debug|x64'\">/arch:AVX2</ClCompile>"),
                ("AnamorphDspDump.vcxproj", "<ClCompile Condition=\"'$(Configuration)|$(Platform)' == 'Release|ARM64'\">/arch:AVX2</ClCompile>"),
                ("AnamorphDspDump.vcxproj", "<!-- /arch:AVX2 -->"),
            ):
                project = directory / name
                project.write_text(f"<Project>{decoy}</Project>")
                rejected(check, "missing or ambiguous CL.command.*.tlog")
                project.unlink()
            data["cl"].write_bytes(original)
            second = data["cl"].with_name("CL.command.2.tlog")
            second.write_bytes(original)
            rejected(check, "missing or ambiguous CL.command.*.tlog")
            second.unlink()
            data["write_cache"](home / "older-build")
            rejected(check, "cache names a different checkout or build")
            data["write_cache"](build)
            original = data["links"].read_text(encoding="utf-16")
            data["links"].write_text(original.replace(str(build / EXE), str(home / EXE)), encoding="utf-16")
            rejected(check, "link does not name the selected Release x64 executable")
            key, link_args = original.splitlines()
            data["links"].write_text(key + "\n" + subprocess.list2cmdline(tokens(link_args)[:-1]) + "\n", encoding="utf-16")
            rejected(check, "link arguments and recorded input paths differ")
            data["links"].write_text(original, encoding="utf-16")
            pe = data["exe"].read_bytes()
            wrong_machine = pe[:68] + b"\x64\xaa" + pe[70:]
            data["exe"].write_bytes(wrong_machine)
            rejected(check, "expected x64 PE32+")
            data["exe"].write_bytes(pe)
            check()
    print("MSVC dump evidence self-test passed for Release A/B, decoys and contradictory inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
            return 0
        require(sys.platform == "win32", "this evidence check requires the Windows build runner")
        require(not any(os.environ.get(variable) for variable in ("CL", "_CL_", "LINK", "_LINK_")),
                "ambient MSVC driver options are not represented by the tracked commands")
        require(not args.report.exists(), "build evidence report already exists")
        cwd = Path.cwd().resolve()
        home = PureWindowsPath(str(cwd))
        builds = [inspect(cwd / f"build-{profile.lower()}", home, home / f"build-{profile.lower()}", profile)
                  for profile in ("A", "B")]
        require([row["source"] for row in builds[0]["sources"]] == [row["source"] for row in builds[1]["sources"]],
                "the two target builds compiled different source sets")
        with args.report.open("x", encoding="utf-8") as output:
            json.dump({"schema_version": 1, "builds": builds}, output, indent=2)
            output.write("\n")
        print(f"Verified Release x64 dump target commands for {len(builds[0]['sources'])} sources in A and B")
        return 0
    except (OSError, ValueError) as error:
        print(f"MSVC dump build evidence unavailable: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
