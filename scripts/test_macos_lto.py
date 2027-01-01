"""Synthetic link-map and DWARF negatives. No native code is loaded."""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import uuid

import check_macos_lto as gate
import test_macos_symbols as fixtures


def binary(root, fmt, fault):
    slices = []
    for cpu, code in fixtures.ARCHES.items():
        defect = fault if (fmt, cpu) == ('au', 'arm64') else ''
        base = fixtures.number(fmt, cpu) * 4096
        path = root / 'lto-objects' / f'Release-Anamorph_{gate.TARGETS[fmt]}-{cpu}.o'
        path.parent.mkdir(exist_ok=True)
        actual = fixtures.ARCHES['x86_64'] if defect == 'cpu' else code
        path.write_bytes(struct.pack('<8I', 0xFEEDFACF, actual, 0, 1, 0, 0, 0, 0))
        stamp = path.stat().st_mtime_ns // 10**9
        refs = [(str(path), 0x66, stamp)]
        if defect == 'shared':
            refs = [(str(path.with_name('lto.o')), 0x66, stamp)]
        if defect == 'duplicate':
            refs.append((str(path.with_name('extra.o')), 0x66, stamp))
        if defect == 'stale':
            refs = [(str(path), 0x66, stamp - 2)]
        for i, name in enumerate(fixtures.EXPORTS.get(fmt, ())):
            # A debug N_FUN record is not a second exported definition.
            refs.extend([(name, 0x24, base + i), (name, 0x0f, base + i)])
        for i, (token, _) in enumerate(gate.SHARED.values()):
            refs.append(('__ZN' + token, 0x0e, base + 20 + i))
        if defect == 'missing-pc':
            refs.pop()
        names = records = b''
        for name, kind, value in refs:
            records += struct.pack('<IBBHQ', len(names), kind, 1, 0, value)
            names += name.encode() + b'\0'
        uid = uuid.UUID(int=fixtures.number(fmt, cpu))
        commands = [struct.pack('<II16s', 0x1B, 24, uid.bytes),
                    fixtures.segment(b'__TEXT', base, [b'__text'])]
        if fmt == 'standalone':
            commands.append(struct.pack('<IIQQ', 0x80000028, 24, 10, 0))
        offset = 32 + sum(map(len, commands)) + 24
        commands.append(struct.pack('<6I', 2, 24, offset, len(refs), offset + len(records), len(names)))
        data = struct.pack('<8I', 0xFEEDFACF, code, 0, 2 if fmt == 'standalone' else 8,
                           len(commands), offset - 32, 0, 0) + b''.join(commands) + records + names
        slices.append((code, data))
    table, body = struct.pack('>II', 0xCAFEBABE, 2), b''
    for code, data in slices:
        table += struct.pack('>5I', code, 0, 48 + len(body), len(data), 0)
        body += data
    return table + body


class Coverage(unittest.TestCase):
    def exercise(self, fault=''):
        def dwarf(path, args):
            uid = uuid.UUID(bytes=path.read_bytes()[40:56]).int
            fmt = fixtures.FORMATS[(uid - 1) // 2]
            wrapper = fixtures.ROOT[fmt]
            if args[0] == '--debug-info':
                root = fixtures.ROOT['au'] if fault == 'client' else wrapper
                return ('.debug_info contents:\n0x00: Compile Unit: test\n'
                        f'DW_TAG_compile_unit\nDW_AT_name ("{root}")\n').encode()
            pc = int(args[0].split('=')[1], 16) - uid * 4096
            source = wrapper if pc < 20 else list(gate.SHARED.values())[pc - 20][1]
            if fault == 'location' and pc == 20:
                source = 'unrelated.cpp'
            if fault == 'unmapped' and pc == 0:
                return b''
            return f"Line info: file '{source}', line 1, column 2\n".encode()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for fmt, (app, debug) in gate.macho.MAC.items():
                raw = binary(root, fmt, fault)
                for dest, data in (
                        (root / 'Anamorph_artefacts/Release' / gate.TARGETS[fmt] / app, raw),
                        (root / 'Anamorph-macOS' / app, raw),
                        (root / 'Anamorph-macOS-debug' / debug, fixtures.fixture(fmt, True, fault))):
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
            records = gate.capture(root)
            path = Path(records['au/arm64']['path'])
            if fault == 'missing-object':
                path.unlink()
            if fault == 'same-second':
                when = path.stat().st_mtime_ns
                path.write_bytes(path.read_bytes() + b'!')
                os.utime(path, ns=(when, when))
            with patch.object(gate, 'dwarf', side_effect=dwarf), contextlib.redirect_stdout(io.StringIO()):
                gate.verify(root, records)

    def test_six_slices(self):
        self.exercise()

    def test_rejections(self):
        for defect, reason in (('shared', 'wrong N_OSO'), ('duplicate', 'one LTO binding'),
                               ('cpu', 'CPU'), ('stale', 'stale object'), ('same-second', 'object changed'),
                               ('missing-object', 'missing or indirect'), ('missing-pc', 'missing or ambiguous'),
                               ('missing', 'both architectures'), ('mismatch', 'UUID mismatch'),
                               ('absent', 'empty DWARF'), ('no-line-section', 'empty DWARF'),
                               ('client', 'client'), ('location', 'processBlock'), ('unmapped', 'GetPluginFactory')):
            with self.subTest(defect=defect), self.assertRaisesRegex(ValueError, reason):
                self.exercise(defect)


if __name__ == '__main__':
    unittest.main()
