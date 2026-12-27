"""Inert ZIP/LLVM controls for audit_macos_symbols.py, including under python -O."""
from __future__ import annotations

import contextlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

import audit_macos_symbols as audit

# Distinct addresses and identities even for the same format in two CPU slices.
ARCHES = {'arm64': 0x0100000C, 'x86_64': 0x01000007}
FORMATS = ('vst3', 'au', 'standalone')
ROOT = {'vst3': 'juce_audio_plugin_client_VST3.mm', 'au': 'juce_audio_plugin_client_AU_1.mm',
        'standalone': 'juce_audio_plugin_client_Standalone.cpp'}
EXPORTS = {'vst3': ('_GetPluginFactory', '_bundleEntry', '_bundleExit'),
           'au': ('_AnamorphAUFactory', '_JuceAUFactory')}


def number(fmt, arch):
    return 1 + 2 * FORMATS.index(fmt) + list(ARCHES).index(arch)


def segment(name, base, sections, file_offset=0):
    data = struct.pack('<II16s4Q4I', 0x19, 72 + 80 * len(sections), name,
                       base, 0, file_offset, 0, 0, 0, len(sections), 0)
    for section in sections:
        data += struct.pack('<16s16sQQI28x', section, name, base, 64, 0)
    return data


def fixture(fmt, debug, fault):
    parts = {}
    for arch, cpu in ARCHES.items():
        defect = fault if (fmt, arch) == ('au', 'arm64') else None
        if defect == 'missing' and debug:
            continue
        ident = number(fmt, arch)
        base = 4096 * ident
        uid = uuid.UUID(int=ident + (100 if debug and defect == 'mismatch' else 0))
        commands = [struct.pack('<II16s', 0x1B, 24, uid.bytes)]
        extra = b''
        kind = 10 if debug else 2 if fmt == 'standalone' else 8
        if debug:
            # The dSYM's __TEXT file offset is independent of the linked image.
            commands.append(segment(b'__TEXT', base, [b'__text'], file_offset=64))
            names = [b'__debug_info', b'__debug_line']
            if defect == 'absent':
                names = []
            if defect == 'no-line-section':
                names.pop()
            commands.append(segment(b'__DWARF', 0, names))
        else:
            commands.append(segment(b'__TEXT', base, [b'__text']))
            if fmt == 'standalone':
                commands.append(struct.pack('<IIQQ', 0x80000028, 24, 10, 0))
            extra = bytes([1, 2, 3, 4, 5, 6, 7, 8, 0])
            commands.append(struct.pack('<4I', 0x26, 16, 32 + sum(map(len, commands)) + 16, len(extra)))
        body = b''.join(commands)
        parts[cpu] = struct.pack('<8I', 0xFEEDFACF, cpu, 0, kind, len(commands), len(body), 0, 0) + body + extra
    table = struct.pack('>II', 0xCAFEBABE, len(parts))
    payload = b''
    for cpu, part in parts.items():
        table += struct.pack('>5I', cpu, 0, 8 + len(parts) * 20 + len(payload), len(part), 0)
        payload += part
    return table + payload


class AuditTests(unittest.TestCase):
    def llvm(self, argv, **kwargs):
        status, stderr = 0, b''
        if '--version' in argv:
            return subprocess.CompletedProcess(argv, 0, b'LLVM version 19.1.7', b'')
        path = kwargs['cwd'] / argv[-1]
        self.assertIn(argv[-1], ('image', 'symbols'))
        arch = argv[1].split('=')[1]
        fmt = self.files[path.read_bytes()]
        ident = number(fmt, arch)
        fault = self.fault if (fmt, arch) == ('au', 'arm64') else None
        base = 4096 * ident
        spelling = 'arm64' if arch == 'arm64' else '64-bit x86-64'
        out = f'{path.name}({arch}):\tfile format Mach-O {spelling}\n'
        if '--uuid' in argv:
            value = str(uuid.UUID(int=ident + (100 if path.name == 'symbols' and fault == 'mismatch' else 0)))
            if fault == 'bad-uuid':
                value = '-' * 36
            out = f'UUID: {value} ({arch}) {path.name}\n'
        elif '--defined-only' in argv:
            self.assertEqual(path.name, 'image')
            out = ''.join(f'{base + i + 10:016x} T {name}\n' for i, name in enumerate(EXPORTS[fmt]))
            if fault == 'wrong-export':
                out = f'{base + 10:016x} T _GetPluginFactory\n'
            if fault == 'duplicate-export':
                out += out
        elif '--debug-info' in argv:
            out += '.debug_info contents:\n'
            if fault not in ('absent', 'zero'):
                name = ROOT['standalone'] if fault == 'foreign' else ROOT[fmt]
                if fault == 'inlined':
                    name = 'juce_core.cpp'
                out += f'0x00: Compile Unit: length = 0x10\n0x0b: DW_TAG_compile_unit\n DW_AT_name ("/source/{name}")\n'
            if fault == 'warning':
                stderr = b'warning: sample warning'
        elif '--debug-line' in argv:
            out += '.debug_line contents:\n'
            if fault not in ('absent', 'no-line-section', 'zero-rows'):
                out += f'0x{base:x} 42 0 1 0 0 0 is_stmt\n0x{base + 55:x} 42 0 1 0 0 0 end_sequence\n'
            if fault == 'failed':
                status = 23
            if fault == 'startup':
                raise FileNotFoundError('missing tool')
            if fault == 'timeout':
                raise subprocess.TimeoutExpired(argv, 120)
            if fault == 'incomplete':
                out = out.replace('.debug_line contents:', '')
        else:
            self.assertEqual(path.name, 'symbols')
            if fault in ('miss', 'absent', 'error'):
                status = 1
                if fault == 'error':
                    stderr = b'read error'
            else:
                source = 'inline.h' if fault in ('optimized', 'inlined') else ROOT[fmt]
                if fault == 'foreign-location':
                    source = ROOT['standalone']
                line = 0 if fault == 'line-zero' else 42
                out += f"Line info: file '{source}', line {line}, column 0, start file 'inline.h', start line 7\n"
                if fault == 'ambiguous-lookup':
                    out += 'Line info: truncated'
        return subprocess.CompletedProcess(argv, status, out.encode(), stderr)

    def run_case(self, fault=''):
        self.fault = fault
        self.files = {}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = root / 'report.json'
            argv = ['audit', '--tools', str(root), '--output', str(report)]
            for tool in ('llvm-dwarfdump', 'llvm-nm'):
                (root / tool).write_bytes(b'inert')
            for index, option in enumerate(('--mac', '--mac-debug')):
                path = root / f'{index}.zip'
                with zipfile.ZipFile(path, 'w') as z:
                    for fmt in FORMATS:
                        source = 'vst3' if fault == 'swapped' and index and fmt == 'au' else fmt
                        member = audit.MAC[fmt][index]
                        data = fixture(source, index, fault)
                        self.files[data] = source
                        z.writestr(member, data)
                        if fault == 'duplicate' and index and fmt == 'au':
                            with warnings.catch_warnings():
                                warnings.simplefilter('ignore', UserWarning)
                                z.writestr(member, data)
                if fault == 'unsupported' and index:
                    # Set an unsupported method in both ZIP headers for just the AU dSYM.
                    data = bytearray(path.read_bytes())
                    name = audit.MAC['au'][index].encode()
                    local, central = data.index(name) - 30, data.rindex(name) - 46
                    self.assertEqual(data[local:local + 4], b'PK\x03\x04')
                    self.assertEqual(data[central:central + 4], b'PK\x01\x02')
                    for offset in (local + 8, central + 10):
                        struct.pack_into('<H', data, offset, 98)
                    path.write_bytes(data)
                digest = '0' * 64 if fault == 'digest' else audit.file_hash(path)
                argv += [option, str(path), option + '-sha256', digest]
            with patch.object(sys, 'argv', argv), patch.object(subprocess, 'run', self.llvm), \
                    contextlib.redirect_stdout(io.StringIO()):
                if fault == 'digest':
                    with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                        audit.main()
                    self.assertEqual(exc.exception.code, 1)
                    self.assertFalse(report.exists())
                    return
                result = audit.main()
            cells = json.loads(report.read_text())['cells']
            self.assertEqual(len(cells), 6)
            return result, {(c['format'], c['architecture']): c for c in cells}

    def test_known_locations(self):
        result, cells = self.run_case()
        self.assertEqual(result, 0)
        for (fmt, arch), cell in cells.items():
            self.assertEqual(cell['status'], 'demonstrated-locations')
            base = 4096 * number(fmt, arch)
            queries = cell['lookups']
            expected = EXPORTS.get(fmt, ('LC_MAIN',))
            self.assertEqual(set(queries), {*expected, 'control'})
            for i, key in enumerate(expected):
                self.assertEqual(queries[key]['address'], hex(base + 10 + i))
            self.assertEqual(queries['control']['address'], hex(base + 28))
            self.assertEqual(cell['lines'], {'rows': 2, 'positive_nonterminal_rows': 1})
            self.assertEqual(cell['root_names'], ['/source/' + ROOT[fmt]])

    def test_cell_isolation(self):
        for status, cases in [
            ('invalid-identity', ('duplicate', 'swapped', 'missing', 'mismatch', 'bad-uuid',
                                  'wrong-export', 'duplicate-export')),
            ('absent', ('absent',)),
            ('partial', ('zero', 'zero-rows', 'no-line-section', 'foreign', 'foreign-location',
                         'miss', 'line-zero', 'inlined')),
            ('indeterminate', ('failed', 'startup', 'error', 'timeout', 'incomplete', 'ambiguous-lookup')),
            ('demonstrated-locations', ('optimized', 'warning')),
        ]:
            for case in cases:
                with self.subTest(case=case):
                    result, cells = self.run_case(case)
                    self.assertEqual(result, int(status in ('invalid-identity', 'indeterminate')))
                    target = cells['au', 'arm64']
                    self.assertEqual(target['status'], status)
                    for key, cell in cells.items():
                        if key[0] != 'au' or (key[1] != 'arm64' and case not in ('swapped', 'duplicate')):
                            self.assertEqual(cell['status'], 'demonstrated-locations')
                    if case == 'warning':
                        self.assertTrue(any('sample warning' in c.get('stderr', '') for c in target['calls']))
                    if case == 'foreign':
                        self.assertEqual(target['wrappers']['unexpected'], [ROOT['standalone']])
                    if case == 'zero':
                        self.assertIn('no-readable-units', target['gaps'])
                        self.assertEqual(cells['au', 'x86_64']['compile_units'], 1)
                    if case == 'no-line-section':
                        self.assertIn('no-debug-line', target['gaps'])
                    if case == 'zero-rows':
                        self.assertIn('no-source-rows', target['gaps'])
                    if case == 'foreign-location':
                        self.assertEqual(target['lookups']['_JuceAUFactory']['result'], 'wrong-wrapper')
                    if case == 'inlined':
                        self.assertEqual(target['lookups']['_JuceAUFactory']['result'], 'mapped')

    def test_unreadable_member(self):
        result, cells = self.run_case('unsupported')
        self.assertEqual(result, 1)
        for (fmt, _), cell in cells.items():
            if fmt == 'au':
                self.assertEqual(cell['status'], 'indeterminate')
                self.assertEqual(cell['identity'], 'unverified')
                self.assertIn('symbols:', cell['error'])
                self.assertNotIn('lookups', cell)
            else:
                self.assertEqual(cell['status'], 'demonstrated-locations')
                self.assertEqual(cell['lookups']['control']['result'], 'mapped')

    def test_digest(self):
        self.run_case('digest')


def self_test():
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(AuditTests))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == '__main__':
    self_test()
