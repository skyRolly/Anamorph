#!/usr/bin/env python3
"""Offline location probes for Anamorph's universal macOS Actions artifacts."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import tempfile
import uuid
import zipfile
from contextlib import suppress
from pathlib import Path

from audit_juce_binary_debug import MAC, file_hash, unique_member, uuid_records

# zipfile raises RuntimeError for unavailable codecs and encrypted members.
# Corrupt streams can also surface errors from the optional codecs themselves.
MEMBER_READ_ERRORS = (RuntimeError, OSError, EOFError)
with suppress(ImportError):
    import zlib
    MEMBER_READ_ERRORS += (zlib.error,)
with suppress(ImportError):
    import lzma
    MEMBER_READ_ERRORS += (lzma.LZMAError,)
with suppress(ImportError):
    from compression import zstd
    MEMBER_READ_ERRORS += (zstd.ZstdError,)

CPU = {'arm64': 0x0100000C, 'x86_64': 0x01000007}
MH_EXECUTE, MH_BUNDLE, MH_DSYM = 2, 8, 10
EXPORTS = {
    'vst3': ('_GetPluginFactory', '_bundleEntry', '_bundleExit'),
    'au': ('_AnamorphAUFactory', '_JuceAUFactory'),
    'standalone': (),
}
WRAPPERS = {
    'vst3': ('juce_audio_plugin_client_VST3.mm', 'juce_audio_plugin_client_VST3.cpp'),
    'au': ('juce_audio_plugin_client_AU_1.mm', 'juce_audio_plugin_client_AU_2.mm'),
    'standalone': ('juce_audio_plugin_client_Standalone.cpp',),
}


def universal(data: bytes) -> dict[str, tuple[int, int]]:
    """Only the big-endian FAT32 container with our two 64-bit CPUs is in scope."""
    magic, count = struct.unpack_from('>II', data)
    if magic != 0xCAFEBABE or count not in (1, 2):
        raise ValueError('expected universal Mach-O')
    slices = {}
    for i in range(count):
        cpu, _, offset, size, _ = struct.unpack_from('>5I', data, 8 + i * 20)
        arch = next((key for key in CPU if CPU[key] == cpu), None)
        if not arch or arch in slices or offset < 8 + count * 20 or offset + size > len(data):
            raise ValueError('invalid or ambiguous slice table')
        if any(offset < start + length and start < offset + size for start, length in slices.values()):
            raise ValueError('overlapping slices')
        slices[arch] = (offset, size)
    return slices


def function_starts(encoded: memoryview, base: int) -> list[int]:
    # LC_FUNCTION_STARTS holds unsigned LEB128 deltas from the image's __TEXT.
    starts = []
    delta = shift = 0
    for byte in encoded:
        delta |= (byte & 127) << shift
        if byte & 128:
            shift += 7
            if shift >= 64:
                raise ValueError('invalid function-start delta')
        elif not delta:
            return starts
        else:
            base += delta
            starts.append(base)
            delta = shift = 0
    raise ValueError('unterminated function starts')


def describe(data: memoryview, arch: str, kind: int) -> dict:
    # Read just the load commands needed to bind identities and choose PCs
    # independently of the dSYM. LLVM decodes DWARF and the image export list.
    magic, cpu, _, filetype, count, length = struct.unpack_from('<6I', data)
    if (magic, cpu, filetype) != (0xFEEDFACF, CPU[arch], kind) or length > len(data) - 32:
        raise ValueError('wrong Mach-O slice or file type')
    fields = {}
    sections = {}
    offset = 32
    for _ in range(count):
        cmd, size = struct.unpack_from('<II', data, offset)
        if size < 8 or offset + size > 32 + length:
            raise ValueError('invalid load command')
        raw = data[offset:offset + size]
        offset += size
        if cmd == 0x19:  # LC_SEGMENT_64
            name, address, _, file_offset = struct.unpack_from('<16sQQQ', raw, 8)
            n, = struct.unpack_from('<I', raw, 64)
            if size != 72 + 80 * n:
                raise ValueError('invalid section table')
            if kind != MH_DSYM and name.rstrip(b'\0') == b'__TEXT':
                if file_offset or 'base' in fields:
                    raise ValueError('unexpected __TEXT segment')
                fields['base'] = address
            for j in range(n):
                section, seg, addr, extent, pos = struct.unpack_from('<16s16sQQI', raw, 72 + 80 * j)
                if seg.rstrip(b'\0') == b'__DWARF':
                    key = section.rstrip(b'\0').decode('ascii')
                    if key in sections or pos + extent > len(data):
                        raise ValueError('invalid DWARF section')
                    sections[key] = extent
                if section.rstrip(b'\0') == b'__text' and seg.rstrip(b'\0') == b'__TEXT':
                    fields['text'] = (addr, addr + extent)
        elif cmd in (0x1B, 0x26, 0x80000028):  # LC_UUID, LC_FUNCTION_STARTS, LC_MAIN
            if cmd in fields:
                raise ValueError('duplicate load command')
            if size != (16 if cmd == 0x26 else 24):
                raise ValueError('invalid load command size')
            fields[cmd] = raw
    if offset != 32 + length or 0x1B not in fields:
        raise ValueError('missing or malformed LC_UUID')
    result = {'slice_sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
              'uuid': str(uuid.UUID(bytes=bytes(fields[0x1B][8:]))).upper(), 'sections': sections}
    if kind != MH_DSYM:
        if 'base' not in fields or 'text' not in fields:
            raise ValueError('missing image text')
        result['text'] = fields['text']
        if 0x26 in fields:
            pos, size = struct.unpack_from('<II', fields[0x26], 8)
            if pos + size > len(data):
                raise ValueError('invalid function starts')
            starts = function_starts(data[pos:pos + size], fields['base'])
            result['function_count'] = len(starts)
            if starts:
                result['control'] = starts[3 * len(starts) // 4]
        if 0x80000028 in fields:
            entry, = struct.unpack_from('<Q', fields[0x80000028], 8)
            result['LC_MAIN'] = fields['base'] + entry
    return result


def prepare(archive: zipfile.ZipFile, member: str, path: Path, kind: int) -> dict:
    # Never extract archive paths, attributes or executable permissions.
    entry = unique_member(archive, member)
    with archive.open(entry) as src, path.open('xb') as dest:
        shutil.copyfileobj(src, dest)
    data = path.read_bytes()
    common = {'member': member, 'sha256': hashlib.sha256(data).hexdigest()}
    slices = universal(data)
    info = {}
    for arch in CPU:
        part = info[arch] = common.copy()
        if arch not in slices:
            part['error'] = 'missing architecture'
            continue
        start, size = slices[arch]
        try:
            part.update(describe(memoryview(data)[start:start + size], arch, kind))
        except (struct.error, ValueError) as exc:
            part['error'] = str(exc)
    ids = [item['uuid'] for item in info.values() if 'uuid' in item]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate slice UUID')
    return info


def invoke(tools: Path, cell: dict, path: Path, *args: str, tool='llvm-dwarfdump') -> bytes:
    arch = cell['architecture']
    argv = [tool, f'--arch={arch}', *args, path.name]
    call = {'argv': argv}
    cell['calls'].append(call)
    # Keep the random temporary path out of LLVM output and its digest.
    result = subprocess.run([tools / tool, *argv[1:]], cwd=path.parent, capture_output=True, timeout=120)
    data = result.stdout
    call.update(status=result.returncode, stdout_sha256=hashlib.sha256(data).hexdigest())
    if result.stderr:
        call['stderr'] = result.stderr.decode(errors='replace')
    if tool == 'llvm-dwarfdump' and '--uuid' not in args:
        spelling = 'arm64' if arch == 'arm64' else '64-bit x86-64'
        header = f'{path.name}({arch}):\tfile format Mach-O {spelling}\n'.encode()
        if not data.startswith(header):
            raise RuntimeError('unexpected LLVM slice header')
        # LLVM emits only the file header and exits 1 for an unmapped PC.
        # An error, diagnostic or partial result is not evidence of a miss.
        if (args[0].startswith('--lookup=') and result.returncode == 1 and not result.stderr
                and data.strip() == header.strip()):
            return b''
    if result.returncode:
        raise RuntimeError(f'{tool} failed with status {result.returncode}')
    return data


def compilation_units(data: bytes) -> list[str | None]:
    # --recurse-depth=0 prints just the roots, including unnamed optimized units.
    if b'.debug_info contents:' not in data:
        raise RuntimeError('missing .debug_info dump')
    units = re.split(rb'(?m)^0x[0-9a-f]+: Compile Unit: ', data)[1:]
    if len(units) != data.count(b'DW_TAG_compile_unit'):
        raise RuntimeError('inconsistent compile unit headers')
    names = []
    for unit in units:
        if unit.count(b'DW_TAG_compile_unit') != 1:
            raise RuntimeError('unreadable compile unit')
        name = re.search(rb'\bDW_AT_name\s+\("([^"]+)"\)', unit)
        names.append(name[1].decode(errors='replace') if name else None)
    return names


def line_counts(data: bytes) -> dict:
    if b'.debug_line contents:' not in data:
        raise RuntimeError('missing .debug_line dump')
    total = source = 0
    for line in io.BytesIO(data):
        if line.startswith(b'0x'):
            fields = line.split()
            if len(fields) < 7 or not fields[1].isdigit() or not re.fullmatch(rb'0x[0-9a-fA-F]+', fields[0]):
                raise RuntimeError('invalid line table row')
            total += 1
            if int(fields[1]) > 0 and b'end_sequence' not in fields:
                source += 1
    return {'rows': total, 'positive_nonterminal_rows': source}


def lookup(data: bytes, fmt: str) -> dict:
    if not data:
        return {'result': 'unmapped'}
    lines = re.findall(rb"(?m)^Line info: file '([^']+)', line ([0-9]+), column ([0-9]+)", data)
    if len(lines) != data.count(b'Line info:') or len(lines) > 1 or (not lines and b'DW_TAG_' not in data):
        raise RuntimeError('ambiguous or unrecognized lookup output')
    if not lines:
        return {'result': 'no-line'}
    name, line, column = lines[0]
    source = Path(name.decode(errors='replace')).name
    result = 'mapped' if int(line) > 0 and source not in ('', '?', '??') else 'no-line'
    if source.startswith('juce_audio_plugin_client_') and source not in WRAPPERS[fmt]:
        result = 'wrong-wrapper'
    return {'result': result, 'source': source, 'line': int(line), 'column': int(column)}


def probe(tools: Path, root: Path, cell: dict) -> None:
    fmt, arch = cell['format'], cell['architecture']
    image, debug = root / 'image', root / 'symbols'
    for path in (image, debug):
        part = cell[path.name]
        if 'unavailable' in part:
            raise RuntimeError(f"{path.name}: {part['unavailable']}")
        if 'error' in part:
            raise ValueError(f"{path.name}: {part['error']}")
        ids = uuid_records(invoke(tools, cell, path, '--uuid').decode())
        if ids != {arch: part['uuid']}:
            raise ValueError('UUID output does not identify the selected slice')
    if cell['image']['uuid'] != cell['symbols']['uuid']:
        raise ValueError('image and dSYM UUIDs differ')
    cell['identity'] = 'matched'

    addresses = {}
    if EXPORTS[fmt]:
        table = invoke(tools, cell, image, '--defined-only', tool='llvm-nm')
        for addr, symbol in re.findall(rb'(?m)^([0-9A-Fa-f]+) T (\S+)$', table):
            name = symbol.decode(errors='replace')
            if name in EXPORTS[fmt]:
                if name in addresses:
                    raise ValueError(f'ambiguous export {name}')
                addresses[name] = int(addr, 16)
            elif any(name in names for names in EXPORTS.values()):
                raise ValueError(f'wrong-format export {name}')
    elif 'LC_MAIN' in cell['image']:
        addresses['LC_MAIN'] = cell['image']['LC_MAIN']
    if 'control' in cell['image']:
        addresses['control'] = cell['image']['control']
    needed = (*EXPORTS[fmt], 'control') if EXPORTS[fmt] else ('LC_MAIN', 'control')
    low, high = cell['image']['text']
    if any(not low <= addr < high for addr in addresses.values()):
        raise ValueError('probe address outside image text')

    roots = compilation_units(invoke(tools, cell, debug, '--debug-info', '--recurse-depth=0'))
    cell['compile_units'] = len(roots)
    cell['root_names'] = roots
    names = (Path(s).name for s in roots if s)
    wrappers = sorted({s for s in names if s.startswith('juce_audio_plugin_client_')})
    cell['wrappers'] = {'expected': WRAPPERS[fmt], 'observed': wrappers,
                        'unexpected': sorted(set(wrappers) - set(WRAPPERS[fmt]))}
    cell['lines'] = line_counts(invoke(tools, cell, debug, '--debug-line'))
    mappings = cell['lookups'] = {}
    for key in needed:
        if key not in addresses:
            mappings[key] = {'result': 'no-address'}
            continue
        pc = hex(addresses[key])
        mappings[key] = {'address': pc}
        mappings[key].update(lookup(invoke(tools, cell, debug, '--lookup=' + pc), fmt))

    sections = cell['symbols']['sections']
    info, lines = sections.get('__debug_info'), sections.get('__debug_line')
    cell['gaps'] = [reason for reason, missing in (
        ('no-debug-info', not info), ('no-debug-line', not lines),
        ('no-readable-units', not roots), ('no-source-rows', not cell['lines']['positive_nonterminal_rows']),
        ('unexpected-wrapper', cell['wrappers']['unexpected']), ('no-wrapper-observed', not wrappers),
        ('unresolved-probe', any(result['result'] != 'mapped' for result in mappings.values())),
    ) if missing]
    if not info and not lines:
        cell['status'] = 'absent'
    elif cell['gaps']:
        cell['status'] = 'partial'
    else:
        cell['status'] = 'demonstrated-locations'


def audit(images: Path, symbols: Path, tools: Path, image_digest: str, symbol_digest: str) -> dict:
    report = {'archives': {}, 'tools': {}, 'cells': [], 'limits': [
        'Locations are samples, never a completeness or release verdict.',
        'Optimization and inlining can remove wrapper names and individual source lines.',
        'The control is function start floor(3*N/4), indexed from zero in each image.',
    ]}
    for key, path, digest in [('image', images, image_digest), ('symbols', symbols, symbol_digest)]:
        measured = file_hash(path)
        if measured != digest.lower():
            raise ValueError(f'{key} archive SHA-256 mismatch')
        report['archives'][key] = {'name': path.name, 'sha256': measured}
    for name in ('llvm-nm', 'llvm-dwarfdump'):
        path = tools / name
        version = subprocess.run([path, '--version'], capture_output=True, check=True, timeout=15)
        if b'LLVM version' not in version.stdout:
            raise ValueError(f'unrecognized {name} version')
        report['tools'][name] = {'version': version.stdout.decode().strip(), 'sha256': file_hash(path),
                                 'stderr': version.stderr.decode(errors='replace')}
    with zipfile.ZipFile(images) as z, zipfile.ZipFile(symbols) as d:
        for fmt, (image, debug) in MAC.items():
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                members = {}
                kind = MH_EXECUTE if fmt == 'standalone' else MH_BUNDLE
                for key, archive, name, filetype in [('image', z, image, kind), ('symbols', d, debug, MH_DSYM)]:
                    try:
                        members[key] = prepare(archive, name, root / key, filetype)
                    except MEMBER_READ_ERRORS as exc:
                        reason = f'{type(exc).__name__}: {exc}'
                        members[key] = {arch: {'member': name, 'unavailable': reason} for arch in CPU}
                    except (ValueError, struct.error, zipfile.BadZipFile) as exc:
                        members[key] = {arch: {'member': name, 'error': str(exc)} for arch in CPU}
                for arch in CPU:
                    cell = {'format': fmt, 'architecture': arch, 'calls': [], 'identity': 'unverified',
                            'image': members['image'][arch], 'symbols': members['symbols'][arch]}
                    report['cells'].append(cell)
                    try:
                        probe(tools, root, cell)
                    except ValueError as exc:
                        cell.update(status='invalid-identity', error=str(exc))
                    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
                        cell.update(status='indeterminate', error=str(exc))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--mac', type=Path)
    parser.add_argument('--mac-debug', type=Path)
    parser.add_argument('--mac-sha256', help='expected Actions ZIP digest, hex')
    parser.add_argument('--mac-debug-sha256', help='expected debug ZIP digest, hex')
    parser.add_argument('--tools', type=Path, help='directory containing llvm-dwarfdump and llvm-nm')
    parser.add_argument('--output', type=Path, help='new private JSON file')
    args = parser.parse_args()
    inputs = [args.mac, args.mac_debug, args.mac_sha256, args.mac_debug_sha256, args.tools, args.output]
    if args.self_test:
        from test_macos_symbols import self_test
        self_test()
        if not any(inputs):
            return 0
    if not all(inputs):
        parser.error('supply both archives, expected SHA-256 values, tools and output')
    try:
        report = audit(args.mac, args.mac_debug, args.tools.resolve(), args.mac_sha256, args.mac_debug_sha256)
        with args.output.open('x', encoding='utf-8') as out:
            json.dump(report, out, indent=2)
            out.write('\n')
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f'audit failed: {exc}\n')
    for cell in report['cells']:
        print(cell['format'], cell['architecture'], cell['status'], cell.get('error', ''))
    return int(any(c['status'] in ('indeterminate', 'invalid-identity') for c in report['cells']))


if __name__ == '__main__':
    raise SystemExit(main())
