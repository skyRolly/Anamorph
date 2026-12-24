#!/usr/bin/env python3
"""Record an exact baseline workflow body and its distinct MSVC executions."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import textwrap


BASE = '7d3fcb2da03c250a941b5927f479885795f21c0b'
ROOT = Path.cwd()
HEADER = ('      - name: Blocking A/B twin dump -- baseline vs the shipped '
          '/arch:AVX2 configuration (ADR-0032)\n'
          '        shell: pwsh\n'
          '        run: |\n')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare(path):
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if head != BASE:
        raise ValueError('Unexpected repository source')
    workflow = (ROOT / '.github/workflows/build.yml').read_text(encoding='utf-8')
    job = workflow.split('\n  windows-avx2-ab:\n', 1)[1].split('\n  linux-lto-tests:', 1)[0]
    if job.count(HEADER) != 1:
        raise ValueError('The comparison workflow step is ambiguous')
    lines = []
    for line in job.split(HEADER, 1)[1].splitlines():
        if line and not line.startswith(' ' * 10):
            break
        lines.append(line)
    body = textwrap.dedent('\n'.join(lines))
    if not body.endswith('exit 0\n') or body.count('function Build-Dump(') != 1:
        raise ValueError('Incomplete original step body')
    path.write_text("$ErrorActionPreference = 'stop'\n" + body, encoding='utf-8')
    print(f'Extracted original workflow body: {digest(path)}')


def pe_architecture(executable):
    with executable.open('rb') as stream:
        if stream.read(2) != b'MZ':
            raise ValueError('Executable has no DOS header')
        stream.seek(60)
        signature_offset, = struct.unpack('<I', stream.read(4))
        stream.seek(signature_offset)
        if stream.read(4) != b'PE\x00\x00':
            raise ValueError('Executable has no PE signature')
        return f'{struct.unpack("<H", stream.read(2))[0]:04x}'


def text(path):
    raw = path.read_bytes()
    return raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')


def compile_log(path):
    # Tlog keys group source input paths. Preserve group membership rather
    # than attributing a file's flags from the entire project as a unit.
    group = ()
    commands = []
    for line in text(path).splitlines():
        if line.startswith('^'):
            group = tuple(p.replace('\\', '/').lower() for p in line[1:].split('|'))
        elif group and line.strip():
            arch = re.findall(r'(?i)(?:^|\s)[/-]arch:([^\s\"]+)', line)
            fp = re.findall(r'(?i)(?:^|\s)[/-]fp:([^\s\"]+)', line)
            commands.append({'group': group, 'arch': arch, 'fp': fp,
                             'response_file': bool(re.search(r'(?:^|\s)@', line))})
    return commands


def summarize(out):
    rows = []
    for kind in 'abc':
        build = ROOT / f'build-{kind}'
        executable = build / 'AnamorphDspDump_artefacts/Release/AnamorphDspDump.exe'
        if not executable.is_file():
            rows.append({'kind': kind, 'available': False})
            continue
        target = build / 'AnamorphDspDump.dir/Release'
        tlogs = sorted(target.rglob('CL.command.*.tlog'))
        links = sorted(target.rglob('link.command.*.tlog'))
        row = {'kind': kind, 'available': True, 'machine': pe_architecture(executable),
               'bytes': executable.stat().st_size, 'executable_sha256': digest(executable),
               'compile_logs': [{'name': str(log.relative_to(build)), 'sha256': digest(log)} for log in tlogs],
               'link_logs': [{'name': str(log.relative_to(build)), 'sha256': digest(log)} for log in links],
               'groups': []}
        for log in tlogs:
            for command in compile_log(log):
                names = []
                for source in command['group']:
                    local = source.rsplit('/src/dsp/', 1)
                    if len(local) > 1 and '/_deps/' not in source:
                        names.append('src/dsp/' + local[-1])
                    elif source.endswith('/tests/dsp_dump.cpp'):
                        names.append('tests/dsp_dump.cpp')
                if names:
                    row['groups'].append({**command, 'group': names})
        rows.append(row)
    context = {'source': BASE, 'run': os.environ['GITHUB_RUN_ID'],
               'ambient_compiler_overrides_present': [var for var in ('CL', '_CL_') if os.environ.get(var)],
               'results': rows}
    out.write_text(json.dumps(context, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        print(json.dumps(row, separators=(',', ':')))


if __name__ == '__main__':
    command, output = sys.argv[1:]
    if command == 'prepare':
        prepare(Path(output))
    elif command == 'report':
        summarize(Path(output))
    else:
        raise ValueError('Unknown inspection mode')
