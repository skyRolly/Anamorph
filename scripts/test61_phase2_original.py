#!/usr/bin/env python3
"""One original, unmodified Test 61 full-suite execution per owned Mac.

Diagnostic branch only.  This is not the product validation workflow.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

EXPECTED = 'eca9b6a17cc7a5741d99275e6742aaf5dd5a7e5baedbb969f86af6cf39ea9d45'

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def capture(cmd: list[str]) -> dict:
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=30, check=False)
        return {'cmd': cmd, 'exit': p.returncode, 'output': p.stdout}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {'cmd': cmd, 'error': repr(e)}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--binary', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--platform', choices=('rosetta', 'intel'), required=True)
    ap.add_argument('--observer-receipt', type=Path)
    a = ap.parse_args()
    build = json.loads(a.observer_receipt.read_text()) if a.observer_receipt else None
    expected = build['x86_64_sha256'] if build else EXPECTED
    if build and expected == EXPECTED:
        raise SystemExit('observer binary must not be the original executable')
    a.output.mkdir(parents=True, exist_ok=True)
    binary = a.binary.resolve(strict=True)
    before = digest(binary)
    receipt = {'kind': 'observer' if build else 'original-failing-executable', 'platform': a.platform,
               'source_commit': build['source_commit'] if build else '98232689b7dd689b61ff3c56a1842a3d79ed9d25',
               'source_tree': build['source_tree'] if build else '65f37e55175e5fe797f40eb184bb96306afbb7e6',
               'observer_build': build,
               'original_run': 49167681691, 'artifact': 16699975625,
               'path': str(binary), 'expected_sha256': expected,
               'sha256_before': before, 'started_utc': utc(),
               'cwd': os.getcwd(), 'python': sys.version,
               'runner_image': os.getenv('ImageOS'),
               'runner_image_version': os.getenv('ImageVersion'),
               'runner_arch': os.getenv('RUNNER_ARCH'),
               'run_id': os.getenv('GITHUB_RUN_ID'),
               'run_attempt': os.getenv('GITHUB_RUN_ATTEMPT'),
               'environment': {k: os.getenv(k) for k in ('ROSETTA_ADVERTISE_AVX',
                   'ANAMORPH_MATCH_REPREPARE_DUMP', 'PATH', 'DYLD_LIBRARY_PATH',
                   'DYLD_FRAMEWORK_PATH', 'CI')},
               'host': {name: capture(cmd) for name, cmd in {
                   'uname': ['uname', '-a'], 'sw_vers': ['sw_vers'],
                   'cpu': ['sysctl', '-n', 'machdep.cpu.brand_string'],
                   'hw': ['sysctl', '-n', 'hw.model'],
                   'clang': ['xcrun', 'clang', '--version'],
                   'xcode': ['xcodebuild', '-version'],
                   'sdk': ['xcrun', '--show-sdk-version'],
                   'uuid': ['dwarfdump', '--uuid', str(binary)],
                   'libraries': ['otool', '-L', str(binary)],
                   'codesign': ['codesign', '-dv', '--verbose=4', str(binary)],
                   'rosetta_package': ['pkgutil', '--pkg-info=com.apple.pkg.RosettaUpdateAuto'],
               }.items()}}
    path = a.output / 'receipt.json'
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    if before != expected:
        receipt['outcome'] = 'BLOCKED: binary hash mismatch'
        path.write_text(json.dumps(receipt, indent=2) + '\n')
        return 2
    expected_machine = 'arm64' if a.platform == 'rosetta' else 'x86_64'
    if platform.machine() != expected_machine:
        receipt['outcome'] = 'BLOCKED: wrong runner architecture'
        path.write_text(json.dumps(receipt, indent=2) + '\n')
        return 2
    probe = a.output / 'avx2-probe'
    probe_c = a.output / 'avx2-probe.c'
    probe_c.write_text('''#include <immintrin.h>\n#include <stdio.h>\n#include <sys/sysctl.h>\nint main(void) { volatile int n=1; __m256i x=_mm256_set1_epi32(n); x=_mm256_add_epi32(x,x); int r=_mm256_extract_epi32(x,0); int t=0; size_t s=sizeof t; int e=sysctlbyname("sysctl.proc_translated",&t,&s,0,0); printf("translated=%d sysctl_status=%d avx_result=%d\\n",t,e,r); return r!=2; }\n''')
    build = capture(['xcrun', 'clang', '-arch', 'x86_64', '-march=haswell', '-O0', str(probe_c), '-o', str(probe)])
    receipt['avx_build'] = build
    runprobe = capture(['arch', '-x86_64', str(probe)]) if build.get('exit') == 0 else {'error': 'compile failed'}
    receipt['avx_run'] = runprobe
    expected_translation = 'translated=1 sysctl_status=0' if a.platform == 'rosetta' else 'translated=0'
    if runprobe.get('exit') != 0 or expected_translation not in runprobe.get('output', ''):
        receipt['outcome'] = 'BLOCKED: AVX2 or translation prerequisite'
        path.write_text(json.dumps(receipt, indent=2) + '\n')
        return 2
    env = os.environ.copy()
    env['ROSETTA_ADVERTISE_AVX'] = '1'
    env['ANAMORPH_MATCH_REPREPARE_DUMP'] = str((a.output / 'test69.bin').resolve())
    receipt['environment']['ROSETTA_ADVERTISE_AVX'] = '1'
    receipt['environment']['ANAMORPH_MATCH_REPREPARE_DUMP'] = env['ANAMORPH_MATCH_REPREPARE_DUMP']
    receipt['command'] = ['arch', '-x86_64', str(binary)]
    receipt['execution_started_utc'] = utc()
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    try:
        with (a.output / 'full-suite.log').open('wb') as log:
            p = subprocess.run(receipt['command'], env=env, stdout=log,
                               stderr=subprocess.STDOUT, timeout=600, check=False)
        receipt['process_exit'] = p.returncode
        receipt['timed_out'] = False
    except subprocess.TimeoutExpired:
        receipt['process_exit'] = None
        receipt['timed_out'] = True
    receipt['execution_finished_utc'] = utc()
    receipt['sha256_after'] = digest(binary)
    log = (a.output / 'full-suite.log').read_bytes()
    receipt['full_suite_log_sha256'] = digest(a.output / 'full-suite.log')
    receipt['test61_observed'] = b'Test 61: the scope ring' in log
    receipt['summary_observed'] = b'7621 checks,' in log
    receipt['observer_observed'] = b'PHASE2_OBSERVER active' in log if build else None
    if build:
        lines = log.decode('utf-8', errors='replace').splitlines()
        receipt['comparison_observations'] = [line.strip() for line in lines if 'PHASE2_COMPARE ' in line]
        receipt['target_observations'] = [line.strip() for line in lines if 'PHASE2_TARGET ' in line]
    for name in ('test69.bin', 'test69.bin.input'):
        item = a.output / name
        if item.exists():
            receipt[name] = {'sha256': digest(item), 'bytes': item.stat().st_size}
    receipt['outcome'] = ('COMPLETED' if receipt['process_exit'] is not None
                          and receipt['test61_observed'] and receipt['summary_observed']
                          and receipt['sha256_after'] == expected
                          and (not build or receipt['observer_observed']) else 'INCOMPLETE')
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))
    if receipt['outcome'] != 'COMPLETED':
        return 2
    return 0 if receipt['process_exit'] == 0 else 1

if __name__ == '__main__':
    raise SystemExit(main())
