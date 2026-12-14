#!/usr/bin/env python3
"""Verify exact observer instructions in a thin x86_64 Mach-O binary."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct

# SysV x86_64 ABI: lhs=xmm0, rhs=xmm1, Observation*=rdi. The fixed
# sequence stores these same registers, executes vucomiss, records ZF/PF/CF
# with setcc, then follows jne/jp and writes the resulting branch byte.
EXPECTED = bytes.fromhex(
    '0f ae 5f 08 c5 f9 7e 07 c5 f9 7e 4f 04 c5 f8 2e c1 '
    '0f 94 47 10 0f 9a 47 11 0f 92 47 12 75 08 7a 06 '
    'c6 47 13 01 eb 04 c6 47 13 00 0f ae 5f 0c')
SYMBOL = b'_anamorph_test61_phase2_compare'

def inspect(data: bytes) -> dict:
    if len(data) < 32:
        raise ValueError('truncated Mach-O header')
    magic, cpu, _, _, ncmds, sizeofcmds, _, _ = struct.unpack_from('<IiiIIIII', data, 0)
    if magic != 0xfeedfacf or cpu != 0x1000007:
        raise ValueError('expected thin little-endian x86_64 Mach-O')
    end = 32 + sizeofcmds
    if end > len(data):
        raise ValueError('truncated load commands')
    pos = 32
    sections = []
    symtab = None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', data, pos)
        if size < 8 or pos + size > end:
            raise ValueError('invalid Mach-O load command')
        if cmd == 0x19:
            nsects = struct.unpack_from('<I', data, pos + 64)[0]
            if 72 + 80*nsects > size:
                raise ValueError('truncated section table')
            for i in range(nsects):
                off = pos + 72 + 80*i
                sect, seg, addr, length, fileoff = struct.unpack_from('<16s16sQQI', data, off)
                sections.append((sect.rstrip(b'\0'), seg.rstrip(b'\0'), addr, length, fileoff))
        elif cmd == 0x2:
            symtab = struct.unpack_from('<IIII', data, pos + 8)
        pos += size
    if symtab is None:
        raise ValueError('missing symbol table')
    symoff, nsyms, stroff, strsize = symtab
    if symoff + nsyms*16 > len(data) or stroff + strsize > len(data):
        raise ValueError('truncated symbol table')
    strings = data[stroff:stroff+strsize]
    symbols = []
    for i in range(nsyms):
        strx, symbol_type, section_index, _, value = struct.unpack_from('<IBBHQ', data, symoff+16*i)
        if strx >= len(strings):
            raise ValueError('invalid symbol name offset')
        stop = strings.find(b'\0', strx)
        if stop < 0:
            raise ValueError('unterminated symbol')
        # A debug N_FUN stab can carry the same name/address as the real
        # section-defined symbol. It is not a second executable definition.
        if (strings[strx:stop] == SYMBOL and not (symbol_type & 0xe0)
                and (symbol_type & 0x0e) == 0x0e and section_index != 0):
            symbols.append(value)
    if len(symbols) != 1:
        raise ValueError(f'expected one observer symbol; found {len(symbols)}')
    value = symbols[0]
    matches = [(addr, length, fileoff) for sect, seg, addr, length, fileoff in sections
               if sect == b'__text' and seg == b'__TEXT' and addr <= value < addr + length]
    if len(matches) != 1:
        raise ValueError('observer symbol not in one __TEXT,__text section')
    addr, length, fileoff = matches[0]
    start = fileoff + value - addr
    limit = min(fileoff + length, start + 256, len(data))
    location = data.find(EXPECTED, start, limit)
    if location < 0:
        raise ValueError('expected same-register compare/flag/branch sequence absent')
    return {'symbol': SYMBOL.decode(), 'symbol_address': hex(value),
            'sequence_file_offset': hex(location), 'sequence_hex': EXPECTED.hex(),
            'binary_sha256': hashlib.sha256(data).hexdigest()}

def synthetic(sequence: bytes, duplicate_definition: bool = False) -> bytes:
    commands_size = 72 + 80 + 24
    code_off = 32 + commands_size
    symoff = code_off + len(sequence)
    strings = b'\0' + SYMBOL + b'\0'
    stroff = symoff + 32
    header = struct.pack('<IiiIIIII', 0xfeedfacf, 0x1000007, 3, 1, 2, commands_size, 0, 0)
    segment = struct.pack('<II16sQQQQiiII', 0x19, 152, b'__TEXT', 0x1000,
                          len(sequence), code_off, len(sequence), 7, 5, 1, 0)
    section = struct.pack('<16s16sQQIIIIIIII', b'__text', b'__TEXT', 0x1000,
                          len(sequence), code_off, 0, 0, 0, 0, 0, 0, 0)
    symcmd = struct.pack('<IIIIII', 2, 24, symoff, 2, stroff, len(strings))
    debug_symbol = struct.pack('<IBBHQ', 1, 0x0f if duplicate_definition else 0x24, 1, 0, 0x1000)
    symbol = struct.pack('<IBBHQ', 1, 0xf, 1, 0, 0x1000)
    return header + segment + section + symcmd + sequence + debug_symbol + symbol + strings

def self_test() -> None:
    assert inspect(synthetic(EXPECTED))['symbol_address'] == '0x1000'
    try:
        inspect(synthetic(EXPECTED, duplicate_definition=True))
    except ValueError:
        pass
    else:
        raise SystemExit('verifier accepted two real observer definitions')
    for index in (7, 20, 30):
        mutant = bytearray(EXPECTED)
        mutant[index] ^= 1
        try:
            inspect(synthetic(bytes(mutant)))
        except ValueError:
            continue
        raise SystemExit(f'verifier accepted mutation at {index}')
    print('MACHO_VERIFIER_PASS debug-symbol control, duplicate-definition rejection and three instruction mutations')

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--binary', type=Path)
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    if a.self_test:
        self_test()
    if a.binary:
        result = inspect(a.binary.read_bytes())
        result['path'] = str(a.binary.resolve())
        output = json.dumps(result, indent=2) + '\n'
        if a.output:
            a.output.write_text(output)
        print(output, end='')
    if not a.self_test and not a.binary:
        ap.error('choose --self-test or --binary')

if __name__ == '__main__':
    main()
