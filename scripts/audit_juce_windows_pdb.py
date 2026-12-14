#!/usr/bin/env python3
"""Inspect one Windows Release PE and its matching PDB; not a legal decision."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PIN = 'ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a'
ROOT = 'modules/juce_graphics/drawables/lunasvg/plutovg/source'
STB = ('plutovg-stb-truetype.h', 'plutovg-stb-image.h', 'plutovg-stb-image-write.h')
FREETYPE = ('plutovg-ft-math.c', 'plutovg-ft-raster.c', 'plutovg-ft-stroker.c')
SVG = 'svgtextelement.cpp'
PUBLICS = {
    'FLAC': r'^FLAC__stream_decoder_init_stream$',
    'Ogg': r'^ogg_sync_init$',
    'Vorbis': r'^vorbis_synthesis$',
    'JPEG': r'^jcopy_block_row$',
    'PNG': r'^png_create_read_struct$',
    'SheenBidi': r'^SBAlgorithmCreate$',
    'HarfBuzz': r'^hb_buffer_create$',
    'PlutoVG': r'^juce_plutovg_path_traverse$',
    'zlib': r'^deflateInit2_$',
}
MODULES = {
    'FLAC': ('juce_audio_formats_flac_2.obj', 'modules/juce_audio_formats/juce_audio_formats_flac_2.c'),
    'Ogg': ('juce_audio_formats_ogg.obj', 'modules/juce_audio_formats/juce_audio_formats_ogg.c'),
    'Vorbis': ('juce_audio_formats_vorbis.obj', 'modules/juce_audio_formats/juce_audio_formats_vorbis.c'),
    'JPEG': ('juce_graphics_libjpg_1.obj', 'modules/juce_graphics/juce_graphics_libjpg_1.c'),
    'PNG': ('juce_graphics_libpng.obj', 'modules/juce_graphics/juce_graphics_libpng.c'),
    'SheenBidi': ('juce_graphics_Sheenbidi.obj', 'modules/juce_graphics/juce_graphics_Sheenbidi.c'),
    'HarfBuzz': ('juce_graphics_Harfbuzz.obj', 'modules/juce_graphics/juce_graphics_Harfbuzz.cpp'),
    'PlutoVG': ('juce_graphics_lunasvg.obj', 'modules/juce_graphics/juce_graphics_lunasvg.c'),
    'zlib': ('juce_core_zlib.obj', 'modules/juce_core/juce_core_zlib.c'),
}
EXCLUDED_NAMES = (r'MP3AudioFormat', r'OpusAudioFormat', r'opus_decoder_create',
                  r'WebPDecode', r'WebPEncode')


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def run(command: list[str]) -> str:
    proc = subprocess.run(command, capture_output=True, text=True, errors='replace', check=False)
    if proc.returncode:
        raise RuntimeError(f'{command[0]} exited {proc.returncode}: {proc.stderr[:1000]}')
    return proc.stdout


def identity(codeview: str, summary: str) -> dict[str, str | int]:
    pe_guid = re.findall(r'PDBGUID:\s*\{([^}]+)\}', codeview)
    pe_age = re.findall(r'PDBAge:\s*(\d+)', codeview)
    pdb_guid = re.findall(r'^\s*GUID:\s*\{([^}]+)\}', summary, re.M)
    pdb_age = re.findall(r'^\s*Age:\s*(\d+)', summary, re.M)
    if any(len(values) != 1 for values in (pe_guid, pe_age, pdb_guid, pdb_age)):
        raise ValueError('missing or ambiguous PE or PDB identity')
    if pe_guid[0].upper() != pdb_guid[0].upper() or pe_age[0] != pdb_age[0]:
        raise ValueError('PE and PDB GUID/age do not match')
    return {'guid': pe_guid[0].upper(), 'age': int(pe_age[0])}


def text_section(sections: str) -> dict[str, int]:
    blocks = re.findall(r'Section \{(.*?)\n\s*\}', sections, re.S)
    for block in blocks:
        if re.search(r'^\s*Name:\s*\.text\s', block, re.M):
            def field(name: str) -> int:
                match = re.search(r'^\s*' + name + r':\s*(0x[0-9a-fA-F]+|\d+)', block, re.M)
                if not match:
                    raise ValueError(f'missing .text {name}')
                return int(match.group(1), 0)
            return {'number': field('Number'), 'virtual_size': field('VirtualSize'),
                    'raw_size': field('RawDataSize'), 'raw_offset': field('PointerToRawData')}
    raise ValueError('PE .text section missing')


def public_functions(publics: str, section: dict[str, int]) -> dict[str, dict | None]:
    records = re.findall(r'S_PUB32[^\n]*`([^`]+)`\s*\n\s*flags = ([^\n]*?), addr = (\d+):(\d+)', publics)
    found: dict[str, dict | None] = {}
    for label, pattern in PUBLICS.items():
        candidates = [(name, int(seg), int(off)) for name, flags, seg, off in records
                      if 'function' in flags and re.search(pattern, name, re.I)
                      and int(seg) == section['number'] and int(off) < min(section['virtual_size'], section['raw_size'])]
        found[label] = ({'name': candidates[0][0], 'section': candidates[0][1],
                         'offset': candidates[0][2]} if candidates else None)
    return found


def source_line_records(lines: str, section: dict[str, int], expected: dict[str, str]) -> dict[str, dict | None]:
    found: dict[str, dict | None] = {}
    for filename in expected:
        pattern = (r'(?im)^([^\n]*' + re.escape(filename) + r') \(SHA-256:\s*([A-F0-9]{64})\)\s*\n'
                   r'\s*([A-F0-9]{4}):([A-F0-9]+)-([A-F0-9]+), line/addr entries = (\d+)')
        valid = []
        for match in re.finditer(pattern, lines):
            name, source_hash, seg, start, end, count = match.groups()
            segment, first, last = int(seg, 16), int(start, 16), int(end, 16)
            if (source_hash.lower() == expected[filename].lower() and segment == section['number']
                    and 0 <= first < last <= min(section['virtual_size'], section['raw_size']) and int(count) > 0):
                valid.append({'source_path': name, 'source_sha256': source_hash.lower(),
                              'section': segment, 'offset_start': first, 'offset_end': last,
                              'line_entries': int(count)})
        found[filename] = valid[0] if valid else None
    return found


def source_file_records(files: str, expected: dict[str, str]) -> dict[str, bool]:
    found = {}
    for filename, expected_hash in expected.items():
        pattern = (r'(?im)^\s*-\s*\(SHA-256:\s*([A-F0-9]{64})\)\s+[^\n]*[\\/]'
                   + re.escape(filename) + r'\s*$')
        found[filename] = any(match.lower() == expected_hash.lower()
                              for match in re.findall(pattern, files))
    return found


def module_number(modules: str, filename: str) -> int:
    matches = re.findall(r'Mod\s+(\d+)\s*\|\s*`[^`]*[\\/]'
                         + re.escape(filename) + r'`', modules, re.I)
    if len(matches) != 1:
        raise ValueError(f'missing or ambiguous PDB module: {filename}')
    return int(matches[0])


def module_procedure(pdbutil: str, pdb: Path, mod: int, name: str,
                     expected: dict, section: dict[str, int]) -> dict:
    command = [pdbutil, 'dump', '--symbols', f'--modi={mod}', str(pdb)]
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.stdout is None:
        raise RuntimeError('cannot read PDB module symbols')
    digest_value = hashlib.sha256()
    size = 0
    prior = None
    witnesses = []
    for raw in proc.stdout:
        digest_value.update(raw)
        size += len(raw)
        line = raw.decode('utf-8', errors='replace').rstrip('\r\n')
        if prior is not None:
            match = re.search(r'addr = (\d+):(\d+), code size = (\d+)', line)
            if match:
                segment, start, length = map(int, match.groups())
                if (segment == section['number'] == expected['section'] and start == expected['offset']
                        and length > 0 and start + length <= min(section['virtual_size'], section['raw_size'])):
                    witnesses.append({'record': prior, 'location': line.strip(), 'code_size': length})
            prior = None
        if re.search(r'S_[GL]PROC32[^\n]*`' + re.escape(name) + r'`', line):
            prior = line.strip()
    error = proc.stderr.read() if proc.stderr else b''
    status = proc.wait()
    if status:
        raise RuntimeError(f'PDB module symbol dump exited {status}: {error[:1000]!r}')
    return {'dump_sha256': digest_value.hexdigest(), 'dump_bytes': size,
            'witnesses': witnesses, 'stderr': error.decode('utf-8', errors='replace')[:2000]}


def self_test() -> None:
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)

    good = 'PDBGUID: {ABCD}\nPDBAge: 1\n'
    summary = 'GUID: {ABCD}\nAge: 1\n'
    require(identity(good, summary)['age'] == 1, 'valid identity rejected')
    for wrong in ('GUID: {ABCE}\nAge: 1\n', 'GUID: {ABCD}\nAge: 2\n', summary + summary):
        try:
            identity(good, wrong)
        except ValueError:
            pass
        else:
            raise AssertionError('mismatched PDB accepted')
    section = {'number': 1, 'virtual_size': 100, 'raw_size': 100, 'raw_offset': 0}
    ok = 'S_PUB32 [size = 32] `ogg_sync_init`\n flags = function, addr = 0001:17\n'
    require(public_functions(ok, section)['Ogg']['offset'] == 17, 'valid code symbol rejected')
    require(public_functions(ok.replace('0001:17', '0001:101'), section)['Ogg'] is None, 'out-of-range symbol accepted')
    require(public_functions(ok.replace('flags = function', 'flags = none'), section)['Ogg'] is None, 'data symbol accepted')
    hashes = {name: 'a' * 64 for name in STB}
    line = f'X\\{STB[0]} (SHA-256: {"A" * 64})\n  0001:0010-0020, line/addr entries = 2\n'
    require(source_line_records(line, section, hashes)[STB[0]]['offset_start'] == 16, 'valid source range rejected')
    require(source_line_records(line.replace('A' * 64, 'B' * 64), section, hashes)[STB[0]] is None, 'wrong source hash accepted')
    require(source_line_records(line.replace('0010-0020', '0010-00FF'), section, hashes)[STB[0]] is None, 'out-of-range source accepted')
    source_file = f'- (SHA-256: {"A" * 64}) X\\{FREETYPE[0]}\n'
    require(source_file_records(source_file, {FREETYPE[0]: 'a' * 64})[FREETYPE[0]], 'valid source record rejected')
    require(not source_file_records(source_file, {FREETYPE[0]: 'b' * 64})[FREETYPE[0]], 'wrong file hash accepted')
    require(module_number('Mod 0017 | `x\\juce_graphics.obj`:', 'juce_graphics.obj') == 17,
            'valid module rejected')
    try:
        module_number('Mod 0017 | `x\\juce_graphics.obj`:\nMod 0018 | `y\\juce_graphics.obj`:', 'juce_graphics.obj')
    except ValueError:
        pass
    else:
        raise AssertionError('ambiguous modules accepted')
    print('pdb attribution self-test: GUID, age, code range, function flag and source hash controls passed')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--image', type=Path)
    parser.add_argument('--pdb', type=Path)
    parser.add_argument('--juce', type=Path)
    parser.add_argument('--pdbutil', default='llvm-pdbutil')
    parser.add_argument('--readobj', default='llvm-readobj')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    requested = (args.image, args.pdb, args.juce, args.output)
    if not any(requested):
        if not args.self_test:
            parser.error('use --self-test and/or all of --image, --pdb, --juce and --output')
        return 0
    if not all(requested):
        parser.error('supply all of --image, --pdb, --juce and --output')
    image, pdb, juce = (p.resolve(strict=True) for p in requested[:3])
    output = args.output.resolve()
    # An explicit clean checkout binds the PDB source checksums to the immutable pin.
    if run(['git', '-C', str(juce), 'rev-parse', 'HEAD']).strip() != PIN:
        raise ValueError('wrong JUCE pin')
    if run(['git', '-C', str(juce), 'status', '--porcelain=v1']).strip():
        raise ValueError('JUCE checkout is not clean')
    output.mkdir(parents=True, exist_ok=True)
    blobs = {
        'codeview': run([args.readobj, '--coff-debug-directory', str(image)]),
        'sections': run([args.readobj, '--sections', str(image)]),
        'summary': run([args.pdbutil, 'dump', '--summary', str(pdb)]),
        'modules': run([args.pdbutil, 'dump', '--modules', str(pdb)]),
        'publics': run([args.pdbutil, 'dump', '--publics', str(pdb)]),
    }
    matched = identity(blobs['codeview'], blobs['summary'])
    if 'Format: COFF-x86-64' not in blobs['codeview']:
        raise ValueError('expected a Windows x86-64 PE image')
    section = text_section(blobs['sections'])
    if section['raw_offset'] + section['raw_size'] > image.stat().st_size:
        raise ValueError('PE .text exceeds image size')
    mod = str(module_number(blobs['modules'], 'juce_graphics_lunasvg.obj'))
    blobs['stb_lines'] = run([args.pdbutil, 'dump', '-l', f'--modi={mod}', str(pdb)])
    blobs['stb_symbols'] = run([args.pdbutil, 'dump', '--symbols', f'--modi={mod}', str(pdb)])
    blobs['plutovg_files'] = run([args.pdbutil, 'dump', '--files', f'--modi={mod}', str(pdb)])
    graphics_mod = str(module_number(blobs['modules'], 'juce_graphics.obj'))
    blobs['svg_lines'] = run([args.pdbutil, 'dump', '-l', f'--modi={graphics_mod}', str(pdb)])
    expected = {name: digest(juce / ROOT / name) for name in STB}
    functions = public_functions(blobs['publics'], section)
    source_lines = source_line_records(blobs['stb_lines'], section, expected)
    svg_path = juce / 'modules/juce_graphics/drawables/lunasvg/source' / SVG
    source_lines.update(source_line_records(blobs['svg_lines'], section, {SVG: digest(svg_path)}))
    source_files = source_file_records(blobs['plutovg_files'],
                                       {name: digest(juce / ROOT / name) for name in FREETYPE})
    module_evidence = {}
    for label, (filename, relative_source) in MODULES.items():
        index = module_number(blobs['modules'], filename)
        source = juce / relative_source
        files = run([args.pdbutil, 'dump', '--files', f'--modi={index}', str(pdb)])
        blobs[f'module_{label}_files'] = files
        source_match = source_file_records(files, {source.name: digest(source)})[source.name]
        witness = (module_procedure(args.pdbutil, pdb, index, functions[label]['name'], functions[label], section)
                   if functions[label] else None)
        module_evidence[label] = {'module': index, 'source_path': relative_source,
                                  'source_sha256': digest(source), 'source_record_matches_pin': source_match,
                                  'procedure': witness}
    for name, content in blobs.items():
        (output / f'{name}.txt').write_text(content, encoding='utf-8')
    report = {
        'observed_utc': datetime.now(timezone.utc).isoformat(),
        'image_path': str(image), 'image_sha256': digest(image),
        'pdb_path': str(pdb), 'pdb_sha256': digest(pdb), 'juce_pin': PIN,
        'pdbutil_version': run([args.pdbutil, '--version']).splitlines()[0],
        'readobj_version': run([args.readobj, '--version']).splitlines()[0],
        'pe_pdb_identity': matched, 'text_section': section,
        'plutovg_module': int(mod), 'lunasvg_module': int(graphics_mod),
        'public_functions': functions, 'source_line_ranges': source_lines,
        'module_evidence': module_evidence,
        'freetype_source_file_records_match_pin': source_files,
        'plutovg_compile_record_mentions_ltcg': bool(re.search(r'flags = .*\bltcg\b', blobs['stb_symbols'])),
        'representative_excluded_public_names_observed': {
            name: bool(re.search(name, blobs['publics'], re.I)) for name in EXCLUDED_NAMES},
        'limitations': [
            'Matching PDB debug records and executable section ranges support the identified linked code only.',
            'A source file record establishes debug-source provenance, not survival of that file\'s code.',
            'Missing symbols or line records do not prove code is absent after optimization or inlining.',
            'Source pin and binary/PDB identity do not establish legal sufficiency or every redistributed component.',
        ],
    }
    report['selected_witnesses_complete'] = (all(functions.values()) and all(source_lines.values())
                                              and all(source_files.values())
                                              and report['plutovg_compile_record_mentions_ltcg']
                                              and all(x['source_record_matches_pin'] and x['procedure']
                                                      and x['procedure']['witnesses']
                                                      for x in module_evidence.values()))
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if report['selected_witnesses_complete'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
