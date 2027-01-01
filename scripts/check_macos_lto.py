#!/usr/bin/env python3
"""Bind each universal Release image to its own LTO object and usable dSYM."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import audit_macos_symbols as macho

TARGETS = {'vst3': 'VST3', 'au': 'AU', 'standalone': 'Standalone'}
SHARED = {
    'processBlock': ('AnamorphAudioProcessor12processBlock', 'PluginProcessor.cpp'),
    'paint': ('AnamorphAudioProcessorEditor5paint', 'PluginEditor.cpp'),
    'writeUserPreset': ('PresetManager15writeUserPreset', 'PresetManager.cpp'),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def slices(path):
    raw = path.read_bytes()
    table = macho.universal(raw)
    require(table.keys() == macho.CPU.keys(), f'expected both architectures in {path}')
    return {cpu: memoryview(raw)[start:start + size] for cpu, (start, size) in table.items()}


def image(data, fmt, cpu):
    kind = macho.MH_EXECUTE if fmt == 'standalone' else macho.MH_BUNDLE
    result = macho.describe(data, cpu, kind)
    count, = struct.unpack_from('<I', data, 16)
    offset, symbols, text = 32, None, None
    for _ in range(count):
        cmd, size = struct.unpack_from('<II', data, offset)
        if cmd == 2:  # LC_SYMTAB
            require(symbols is None and size == 24, 'ambiguous symbol table')
            symbols = struct.unpack_from('<4I', data, offset + 8)
        if cmd == 0x19:  # LC_SEGMENT_64, bounds checked in describe()
            sections, = struct.unpack_from('<I', data, offset + 64)
            for j in range(sections):
                seg = struct.unpack_from('<16s16sQQI', data, offset + 72 + 80 * j)
                name, parent, _, length, start = seg
                if (name.rstrip(b'\0'), parent.rstrip(b'\0')) == (b'__text', b'__TEXT'):
                    require(text is None and length and start + length <= len(data), 'invalid text')
                    text = hashlib.sha256(data[start:start + length]).hexdigest()
        offset += size
    require(text and symbols, 'missing text or symbols')
    return result, text, symbols


def debug_map(data, fmt, desc, symbols):
    offset, count, start, length = symbols
    require(offset + 16 * count <= len(data) and start + length <= len(data), 'malformed symtab')
    names = bytes(data[start:start + length])
    low, high = desc['text']
    refs, addresses = set(), {}
    shared = {label: set() for label in SHARED}
    for i in range(count):
        idx, kind, _, _, value = struct.unpack_from('<IBBHQ', data, offset + 16 * i)
        if kind != 0x66 and not (kind in (0x0e, 0x0f, 0x24) and low <= value < high):
            continue
        end = names.find(b'\0', idx)
        require(0 <= idx <= end, 'invalid symbol name')
        name = names[idx:end].decode(errors='replace')
        if kind == 0x66:  # N_OSO can recur for several compilation units.
            if 'lto-objects' in Path(name).parts:
                refs.add((name, value))
        elif kind == 0x0f and name in macho.EXPORTS[fmt]:  # external N_SECT, never N_FUN
            require(name not in addresses, f'duplicate export {name}')
            addresses[name] = value
        elif name.startswith('__ZN') and not any(t in name for t in ('.cold', '$_', 'lambda')):
            for label, (token, _) in SHARED.items():
                if token in name:
                    shared[label].add(value)
    require(len(refs) == 1, f'expected one LTO binding, got {refs}')
    if fmt == 'standalone':
        addresses['LC_MAIN'] = desc['LC_MAIN']
    else:
        require(set(addresses) == set(macho.EXPORTS[fmt]), 'missing exported entry')
    for label, hits in shared.items():
        require(len(hits) == 1, f'{label} missing or ambiguous')
        addresses[label], = hits
    require(all(low <= pc < high for pc in addresses.values()), 'address outside text')
    return refs.pop(), addresses


def retained(path, cpu, timestamp):
    require(not path.is_symlink() and path.is_file() and path.resolve() == path,
            f'missing or indirect object {path}')
    stat = path.stat()
    require(stat.st_nlink == 1, f'shared object {path}')
    require(not timestamp or stat.st_mtime_ns // 10**9 == timestamp, f'stale object {path}')
    raw = path.read_bytes()
    magic, target, _, kind = struct.unpack_from('<4I', raw)
    require((magic, target, kind) == (0xFEEDFACF, macho.CPU[cpu], 1), f'wrong object CPU/type {path}')
    return dict(sha256=hashlib.sha256(raw).hexdigest(), mtime_ns=stat.st_mtime_ns,
                device=stat.st_dev, inode=stat.st_ino)


def capture(build):
    records = {}
    for fmt, suffix in TARGETS.items():
        binary = build / 'Anamorph_artefacts/Release' / suffix / macho.MAC[fmt][0]
        for cpu, data in slices(binary).items():
            desc, text, symbols = image(data, fmt, cpu)
            (name, stamp), pcs = debug_map(data, fmt, desc, symbols)
            obj = build / 'lto-objects' / f'Release-Anamorph_{suffix}-{cpu}.o'
            require(Path(name) == obj, f'{fmt}/{cpu} has wrong N_OSO {name}, expected {obj}')
            records[f'{fmt}/{cpu}'] = dict(uuid=desc['uuid'], text=text, addresses=pcs,
                path=name, stamp=stamp, retained=retained(obj, cpu, stamp))
    return records


def dwarf(binary, option):
    return subprocess.check_output(['xcrun', 'dwarfdump', *option, str(binary)], timeout=60)


def locations(thin, fmt, pcs):
    roots = macho.compilation_units(dwarf(thin, ['--debug-info', '--recurse-depth=0']))
    clients = {Path(name).name for name in roots if name and
               Path(name).name.startswith('juce_audio_plugin_client_')}
    allowed = set(macho.WRAPPERS[fmt])
    require(clients and clients <= allowed, f'wrong or missing {fmt} client {clients}')
    entries = macho.EXPORTS[fmt] or ('LC_MAIN',)
    require(set(pcs) == set(entries) | SHARED.keys(), 'incomplete address inventory')
    hits = {}
    for key, pc in pcs.items():
        hit = macho.lookup(dwarf(thin, ['--lookup=' + hex(pc)]), fmt)
        expected = {SHARED[key][1]} if key in SHARED else allowed
        require(hit['result'] == 'mapped' and hit['source'] in expected,
                f'{key} at {hex(pc)} did not map to {expected}, got {hit}')
        hits[key] = hit
    return hits


def verify(dist, records):
    require(records.keys() == {f'{f}/{a}' for f in TARGETS for a in macho.CPU}, 'incomplete link receipt')
    for fmt, (app, symbol) in macho.MAC.items():
        debug = slices(dist / 'Anamorph-macOS-debug' / symbol)
        for cpu, final in slices(dist / 'Anamorph-macOS' / app).items():
            key = f'{fmt}/{cpu}'
            print(f'Checking {key}', flush=True)
            cell = records[key]
            obj = retained(Path(cell['path']), cpu, cell['stamp'])
            require(obj == cell['retained'], f'{key} object changed since capture')
            desc, text, _ = image(final, fmt, cpu)
            dsym = macho.describe(debug[cpu], cpu, macho.MH_DSYM)
            require(cell['uuid'] == desc['uuid'] == dsym['uuid'], f'{key} UUID mismatch')
            require(text == cell['text'], f'{key} code changed during packaging')
            require(all(dsym['sections'].get(s) for s in ('__debug_info', '__debug_line')),
                    f'{key} empty DWARF')
            with tempfile.TemporaryDirectory() as directory:
                thin = Path(directory) / 'Anamorph'
                thin.write_bytes(debug[cpu])
                hits = locations(thin, fmt, cell['addresses'])
            print(json.dumps(dict(slice=key, uuid=desc['uuid'], text=text,
                                  object_sha256=obj['sha256'], dwarf=dsym['slice_sha256'],
                                  addresses=cell['addresses'], locations=hits), sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--capture', type=Path, metavar='BUILD')
    group.add_argument('--verify', type=Path, metavar='DIST')
    args = parser.parse_args()
    if args.capture:
        records = capture(args.capture.resolve())
        with args.receipt.open('x') as out:
            json.dump(records, out, sort_keys=True)
    else:
        verify(args.verify, json.loads(args.receipt.read_text()))


if __name__ == '__main__':
    main()
