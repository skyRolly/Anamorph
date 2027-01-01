"""Read selected Mach-O evidence. No product code runs in this observer."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import shlex
import struct

import audit_macos_symbols as audit

ARCH = ('arm64', 'x86_64')
FORMATS = {'vst3': 'VST3', 'au': 'AU', 'standalone': 'Standalone'}
COMMON = {'processBlock': ('AnamorphAudioProcessor12processBlock', 'PluginProcessor.cpp'),
          'paint': ('AnamorphAudioProcessorEditor5paint', 'PluginEditor.cpp'),
          'writeUserPreset': ('PresetManager15writeUserPreset', 'PresetManager.cpp')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def units(data):
    if data[:4] == b'\xca\xfe\xba\xbe':
        for arch, (start, n) in audit.universal(data).items():
            yield arch, memoryview(data)[start:start+n]
    else:
        require(data[:4] == b'\xcf\xfa\xed\xfe', 'expected 64-bit Mach-O')
        cpu, = struct.unpack_from('<I', data, 4)
        arch, = [k for k, v in audit.CPU.items() if v == cpu]
        yield arch, memoryview(data)


def external_address(records):
    # N_FUN (0x24) and local N_SECT (0x0e) entries in an unstripped
    # image can name the same function. Only N_SECT | N_EXT is exported.
    external = [v for t, v in records if t == 0x0f]
    require(len(external) == 1, 'expected exactly one defined external symbol')
    require(all(v == external[0] for t, v in records if t == 0x24), 'N_FUN address mismatch')
    return external[0]


def read_symbols(data, fmt, arch):
    kind = audit.MH_EXECUTE if fmt == 'standalone' else audit.MH_BUNDLE
    image = audit.describe(data, arch, kind)
    n, = struct.unpack_from('<I', data, 16)
    pos, syms, section = 32, None, None
    for _ in range(n):
        cmd, size = struct.unpack_from('<II', data, pos)
        if cmd == 2:
            require(syms is None, 'ambiguous symtab')
            syms = struct.unpack_from('<4I', data, pos + 8)
        if cmd == 0x19:
            count, = struct.unpack_from('<I', data, pos + 64)
            for j in range(count):
                sec, seg, addr, length, off = struct.unpack_from('<16s16sQQI', data, pos + 72 + j * 80)
                if (sec.rstrip(b'\0'), seg.rstrip(b'\0')) == (b'__text', b'__TEXT'):
                    require(section is None and off + length <= len(data), 'invalid text section')
                    section = {'sha256': sha(data[off:off+length]), 'size': length}
        pos += size
    require(syms and section, 'no symbols or text')
    off, count, strings, length = syms
    require(off + count*16 <= len(data) and strings + length <= len(data), 'symtab bounds')
    table = bytes(data[strings:strings+length])
    osos, addrs, common = [], {}, {k: set() for k in COMMON}
    wrappers = {k: [] for k in audit.EXPORTS[fmt]}
    low, high = image['text']
    for j in range(count):
        index, what, _, _, value = struct.unpack_from('<IBBHQ', data, off + 16*j)
        if not (what == 0x66 or ((what & 0xee == 0xe or what == 0x24) and low <= value < high)):
            continue
        end = table.find(b'\0', index)
        require(0 <= index <= end, 'invalid nlist name')
        name = table[index:end].decode(errors='replace')
        if what == 0x66:  # N_OSO directly from the linked image, not dsymutil output
            if '/lto-objects/' in name or '/unique/' in name:
                osos.append((name, value))
        elif name in audit.EXPORTS[fmt]:
            wrappers[name].append((what, value))
        else:
            for label, (token, _) in COMMON.items():
                if name.startswith('__ZN') and token in name and not any(t in name for t in ('.cold', '$_', 'lambda')):
                    common[label].add((len(name), value))
    for name, records in wrappers.items():
        addrs[name] = external_address(records)
    if fmt == 'standalone':
        addrs['LC_MAIN'] = image['LC_MAIN']
    for label, candidates in common.items():
        if candidates:
            addrs[label] = min(candidates)[1]
    if 'control' in image:
        addrs['control'] = image['control']
    return {'slice': image['slice_sha256'], 'uuid': image['uuid'], 'text': section,
            'wrapper_nlists': wrappers, 'oso': sorted(set(osos)), 'addresses': addrs}


def link_command(lines, fmt):
    tail = audit.MAC[fmt][0]
    links = []
    for line in lines:
        if '-object_path_lto' not in line or tail not in line:
            continue
        args = shlex.split(line)
        for i, token in enumerate(args[:-1]):
            if token != '-o' or not args[i + 1].endswith(tail):
                continue
            start = max((k + 1 for k, a in enumerate(args[:i]) if a == '&&'), default=0)
            end = next((k for k in range(i, len(args)) if args[k] == '&&'), len(args))
            cmd = args[start:end]
            if cmd and re.match(r'^\[\d+/\d+\]$', cmd[0]):
                cmd = cmd[1:]
            links.append(cmd)
    require(len(links) == 1, 'expected exactly one format link')
    cmd = links[0]
    require(Path(cmd[0]).name in ('clang++', 'c++', 'clang', 'cc'), 'unexpected linker driver')
    require(any(f == '-flto' or f.startswith('-flto=') for f in cmd), 'expected LTO')
    require(sorted(cmd[i+1] for i, t in enumerate(cmd) if t == '-arch') == sorted(ARCH), 'not universal')
    return cmd


def variant(cmd, paths, dest):
    require(set(paths) == set(ARCH) and len(set(paths.values())) == 2, 'object paths must differ')
    require(all(',' not in str(p) for p in paths.values()), 'cannot encode comma')
    old, = [i for i, s in enumerate(cmd) if s.startswith('-Wl,-object_path_lto,')]
    out, = [i for i, s in enumerate(cmd) if s == '-o']
    result = cmd.copy()
    result[out+1] = str(dest)
    result[old:old+1] = [x for a in ARCH for x in ('-Xarch_'+a, '-Wl,-object_path_lto,'+str(paths[a]))]
    return result


def driver_routes(trace):
    routes = {}
    for line in trace.splitlines():
        if '-object_path_lto' not in line or '-arch' not in line:
            continue
        parts = shlex.split(line)
        if '-arch' not in parts or '-object_path_lto' not in parts:
            continue
        require(parts.count('-object_path_lto') == 1, 'duplicate ld option')
        arch = parts[parts.index('-arch')+1]
        require(arch in ARCH and arch not in routes, 'unexpected duplicate architecture')
        routes[arch] = parts[parts.index('-object_path_lto')+1]
    require(set(routes) == set(ARCH), 'missing ld routes')
    return routes


def inspect_binding(refs, files, arch, saved=None):
    faults = []
    if len(refs) != 1:
        return ['map-cardinality']
    name, seconds = refs[0]
    obj = files.get(name)
    if obj is None:
        return ['missing-object']
    if obj['arches'] != [arch]:
        faults.append('wrong-cpu')
    if seconds and obj['mtime_ns']//10**9 != seconds:
        faults.append('map-time')
    if saved is not None and obj != saved.get(name):
        faults.append('changed-since-link')
    return faults


def surface(fmt, image_uuid, debug_uuid, section_bytes, roots, lines):
    faults = []
    if not image_uuid or image_uuid != debug_uuid:
        faults.append('uuid')
    if not section_bytes.get('__debug_info') or not section_bytes.get('__debug_line'):
        faults.append('empty-dwarf')
    clients = {f for f in roots if f.startswith('juce_audio_plugin_client_')}
    if not clients or clients.difference(audit.WRAPPERS[fmt]):
        faults.append('client-root')
    for name in audit.EXPORTS[fmt] or ('LC_MAIN',):
        hit = lines.get(name, {})
        if not hit.get('line') or hit.get('source') in (None, '??', '?'):
            faults.append('entry:'+name)
        elif hit['source'].startswith('juce_audio_plugin_client_') and hit['source'] not in audit.WRAPPERS[fmt]:
            faults.append('wrong-client:'+name)
    for label, (_, expected) in COMMON.items():
        hit = lines.get(label, {})
        if hit.get('source') != expected or not hit.get('line'):
            faults.append('shared:'+label)
    return faults
