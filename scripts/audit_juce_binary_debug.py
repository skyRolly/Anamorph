#!/usr/bin/env python3
"""Inspect matched Linux split-debug and macOS dSYM artifacts without rebuilding."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import warnings
import zipfile
from datetime import datetime, timezone
from pathlib import Path

LINUX = {
    'vst3': ('Anamorph.vst3/Contents/x86_64-linux/Anamorph.so', 'Anamorph.vst3.so.debug'),
    'standalone': ('Anamorph', 'Anamorph.standalone.debug'),
}
MAC = {
    'vst3': ('Anamorph.vst3/Contents/MacOS/Anamorph', 'Anamorph.vst3.dSYM/Contents/Resources/DWARF/Anamorph'),
    'au': ('Anamorph.component/Contents/MacOS/Anamorph', 'Anamorph.component.dSYM/Contents/Resources/DWARF/Anamorph'),
    'standalone': ('Anamorph.app/Contents/MacOS/Anamorph', 'Anamorph.app.dSYM/Contents/Resources/DWARF/Anamorph'),
}
WITNESSES = {
    'LunaSVG': r'lunasvg::', 'PlutoVG': r'^_?juce_plutovg_',
    'stb_truetype': r'^_?stbtt_', 'stb_image': r'^_?stbi_',
    'stb_image_write': r'^_?(stbi_write|stbiw_)', 'FreeType': r'PVG_FT_',
    'FLAC': r'FLAC__', 'Ogg': r'ogg_sync_init', 'Vorbis': r'vorbis_synthesis',
    'JPEG': r'jcopy_block_row', 'PNG': r'png_create_read_struct',
    'SheenBidi': r'SBAlgorithmCreate', 'HarfBuzz': r'hb_buffer_create',
    'zlib': r'deflateInit2_',
}
DISABLED = {'MP3': r'MP3AudioFormat', 'Opus': r'OpusAudioFormat|opus_decoder_create',
            'WebP': r'WebPDecode|WebPEncode'}
TOOL_WARNINGS: list[dict[str, str]] = []


def unique_member(archive: zipfile.ZipFile, member: str) -> zipfile.ZipInfo:
    matches = [entry for entry in archive.infolist() if entry.filename == member and not entry.is_dir()]
    if len(matches) != 1:
        raise ValueError(f'missing or ambiguous ZIP member: {member}')
    return matches[0]


def member_hash(archive: Path, member: str) -> str:
    digest = hashlib.sha256()
    with zipfile.ZipFile(archive) as z:
        source = z.open(unique_member(z, member))
        with source:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(block)
    return digest.hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def invoke(archive: Path, member: str, command: list[str], target: Path | None = None) -> str:
    with zipfile.ZipFile(archive) as z:
        unique_member(z, member)
    producer = subprocess.Popen(['unzip', '-p', str(archive), member], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    if producer.stdout is None:
        raise RuntimeError('cannot open ZIP member stream')
    # Keep the downstream output in memory for identity records only; symbol
    # dumps go to a file so large debug information is never buffered here.
    output_file = target.open('wb') if target else None
    try:
        try:
            consumer = subprocess.Popen(command + ['-'], stdin=producer.stdout,
                                        stdout=output_file or subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError:
            producer.stdout.close()
            producer.terminate()
            producer.communicate()
            raise
        producer.stdout.close()
        output, stderr = consumer.communicate()
        _, producer_error = producer.communicate()
    finally:
        if output_file:
            output_file.close()
    if producer.returncode or consumer.returncode:
        raise RuntimeError(f'ZIP/tool failure {producer.returncode}/{consumer.returncode}: '
                           f'{producer_error[:300]!r} {stderr[:300]!r}')
    if stderr:
        TOOL_WARNINGS.append({'member': member, 'tool': command[0],
                              'stderr': stderr.decode('utf-8', errors='replace')[:4000]})
    return (output or b'').decode('utf-8', errors='replace')


def uuid_records(text: str) -> dict[str, str]:
    # Parse every record. Searching only for well-formed substrings can hide
    # a malformed third slice behind two otherwise valid UUIDs.
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r'UUID:\s*([0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})'
                             r'\s*\((arm64|x86_64)\)(?:\s+.*)?', line.strip())
        if not match or line.count('UUID:') != 1:
            raise ValueError('malformed Mach-O UUID record')
        value, arch = match.groups()
        value = value.upper()
        if arch in result or value in result.values() or value == '00000000-0000-0000-0000-000000000000':
            raise ValueError('ambiguous or empty Mach-O slice identity')
        result[arch] = value
    return result


def uuid_set(text: str) -> dict[str, str]:
    result = uuid_records(text)
    if set(result) != {'arm64', 'x86_64'}:
        raise ValueError('missing or unexpected Mach-O slice UUIDs')
    return result


def build_id(text: str) -> str:
    matches = re.findall(r'Build ID:\s*([0-9a-fA-F]+)', text)
    if len(matches) != 1:
        raise ValueError('missing or ambiguous ELF build ID')
    return matches[0].lower()


def require_equal(left: object, right: object) -> None:
    if left != right:
        raise ValueError('image and debug identifiers differ')


def inventory(text: str) -> dict[str, dict[str, object]]:
    counts = {key: {'count': 0, 'example': None} for key in (*WITNESSES, *DISABLED)}
    for line in text.splitlines():
        match = re.match(r'^\s*[0-9a-fA-F]+\s+([tTwW])\s+(.+)$', line)
        if not match:
            continue
        symbol = match.group(2)
        for label, pattern in (WITNESSES | DISABLED).items():
            if re.search(pattern, symbol, re.I):
                item = counts[label]
                item['count'] += 1
                if item['example'] is None:
                    item['example'] = symbol
    return counts


def self_test() -> None:
    a = 'AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA'
    b = 'BBBBBBBB-BBBB-BBBB-BBBB-BBBBBBBBBBBB'
    valid = f'UUID: {a} (arm64) file\nUUID: {b} (x86_64) file\n'
    for good in (valid, f'  UUID: {b.lower()} (x86_64) -\r\nUUID:\t{a} (arm64) file with spaces\r\n'):
        if uuid_set(good) != {'arm64': a, 'x86_64': b}:
            raise AssertionError('valid UUID set rejected')
    for bad in (valid.replace(a, '-' * 36), valid + 'UUID: malformed (arm64) file\n',
                valid.rstrip() + ' UUID: malformed', valid.replace(a, a.replace('-', 'A')),
                valid.replace(a, b.lower()), valid.replace(a, a.replace('A', '0')),
                valid + valid, valid.splitlines()[0], valid.replace('arm64', 'x86_64'),
                valid.replace('x86_64', 'i386'), valid.replace(' (arm64)', '\n(arm64)')):
        try:
            uuid_set(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid Mach-O identity accepted: {bad!r}')
    for left, right in (({'arm64': 'A'}, {'arm64': 'B'}), ('abc', 'def')):
        try:
            require_equal(left, right)
        except ValueError:
            pass
        else:
            raise AssertionError('mismatched debug identity accepted')
    for bad in ('', 'Build ID: a\nBuild ID: b\n'):
        try:
            build_id(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('missing or duplicate build ID accepted')
    if build_id('Build ID: AABB\n') != 'aabb':
        raise AssertionError('valid build ID rejected')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as z:
        z.writestr('member', 'one')
    with zipfile.ZipFile(buffer) as z:
        if unique_member(z, 'member').filename != 'member':
            raise AssertionError('valid ZIP member rejected')
        try:
            unique_member(z, 'missing')
        except ValueError:
            pass
        else:
            raise AssertionError('missing ZIP member accepted')
    duplicate = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        with zipfile.ZipFile(duplicate, 'w') as z:
            z.writestr('member', 'one')
            z.writestr('member', 'two')
    with zipfile.ZipFile(duplicate) as z:
        try:
            unique_member(z, 'member')
        except ValueError:
            pass
        else:
            raise AssertionError('duplicate ZIP member accepted')
    rows = inventory('00000010 t stbtt_InitFont\n00000020 d stbi_data\n00000030 T WebPDecode\n')
    if rows['stb_truetype']['count'] != 1 or rows['stb_image']['count'] != 0 or rows['WebP']['count'] != 1:
        raise AssertionError('code symbol filtering failed')
    print('debug inventory self-test: identity, ZIP-member and code-symbol controls passed')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--linux', type=Path)
    parser.add_argument('--linux-debug', type=Path)
    parser.add_argument('--mac', type=Path)
    parser.add_argument('--mac-debug', type=Path)
    parser.add_argument('--tools', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    inputs = (args.linux, args.linux_debug, args.mac, args.mac_debug, args.tools, args.output)
    if not any(inputs):
        if not args.self_test:
            parser.error('use --self-test and/or supply all archive, tool and output paths')
        return 0
    if (bool(args.linux) != bool(args.linux_debug) or bool(args.mac) != bool(args.mac_debug)
            or not (args.linux or args.mac) or not args.tools or not args.output):
        parser.error('supply --tools, --output and at least one complete image/debug archive pair')
    linux = args.linux.resolve(strict=True) if args.linux else None
    linux_debug = args.linux_debug.resolve(strict=True) if args.linux_debug else None
    mac = args.mac.resolve(strict=True) if args.mac else None
    mac_debug = args.mac_debug.resolve(strict=True) if args.mac_debug else None
    tools = args.tools.resolve(strict=True)
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    nm, dwarfdump, readobj = (str(tools / name) for name in ('llvm-nm', 'llvm-dwarfdump', 'llvm-readobj'))
    report = {'observed_utc': datetime.now(timezone.utc).isoformat(),
              'archives': {str(p): file_hash(p) for p in (linux, linux_debug, mac, mac_debug) if p},
              'tools': {name: file_hash(tools / name) for name in ('llvm-nm', 'llvm-dwarfdump', 'llvm-readobj')},
              'linux': {}, 'macos': {},
              'limitations': ['Names present in matched debug data identify selected linked code only.',
                              'Absent names do not prove exclusion after LTO, inlining or stripping.',
                              'These historical artifacts are not a 0.11.0 candidate or native-host acceptance.']}
    for fmt, (image, debug) in (LINUX.items() if linux and linux_debug else ()):
        image_id = build_id(invoke(linux, image, [readobj, '--notes']))
        debug_id = build_id(invoke(linux_debug, debug, [readobj, '--notes']))
        require_equal(image_id, debug_id)
        dest = out / f'linux-{fmt}-symbols.txt'
        invoke(linux_debug, debug, [nm, '-a', '--defined-only', '--demangle'], dest)
        report['linux'][fmt] = {'image_sha256': member_hash(linux, image),
                                'debug_sha256': member_hash(linux_debug, debug),
                                'build_id': image_id,
                                'symbols': inventory(dest.read_text(errors='replace'))}
    for fmt, (image, debug) in (MAC.items() if mac and mac_debug else ()):
        image_id = uuid_set(invoke(mac, image, [dwarfdump, '--uuid']))
        debug_id = uuid_set(invoke(mac_debug, debug, [dwarfdump, '--uuid']))
        require_equal(image_id, debug_id)
        item = {'image_sha256': member_hash(mac, image), 'debug_sha256': member_hash(mac_debug, debug),
                'uuids': image_id, 'architectures': {}}
        for arch in ('arm64', 'x86_64'):
            dest = out / f'macos-{fmt}-{arch}-symbols.txt'
            invoke(mac_debug, debug, [nm, '-a', '--defined-only', '--demangle', f'--arch={arch}'], dest)
            item['architectures'][arch] = inventory(dest.read_text(errors='replace'))
        report['macos'][fmt] = item
    report['tool_warnings'] = TOOL_WARNINGS
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
