#!/usr/bin/env python3
"""Build bounded comparison-observer positive and omission controls."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = {
    'wrong-operand': ('vmovd %[a], %[abits]', 'vmovd %[b], %[abits]'),
    'wrong-zero-flag': ('setz %[zf]', 'movb $1, %[zf]'),
    'wrong-unordered-flag': ('setp %[pf]', 'movb $0, %[pf]'),
    'wrong-branch': ('jne 1f', 'je 1f'),
}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--compiler', required=True, help='shell-like compiler argv')
    ap.add_argument('--runner', default='', help='optional executable prefix')
    ap.add_argument('--output', required=True, type=Path)
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    header = (ROOT / 'tests/test61_phase2_observer.h').read_text()
    control = (ROOT / 'tests/test61_phase2_controls.cpp').read_text()
    results = []
    for name in ['baseline', *MUTATIONS]:
        directory = a.output / name
        directory.mkdir(exist_ok=True)
        source = header
        if name != 'baseline':
            before, after = MUTATIONS[name]
            if source.count(before) != 1:
                raise SystemExit(f'control mutation {name} did not identify one site')
            source = source.replace(before, after, 1)
        (directory / 'test61_phase2_observer.h').write_text(source)
        (directory / 'test61_phase2_controls.cpp').write_text(control)
        exe = directory / 'observer-control'
        cmd = shlex.split(a.compiler) + ['-std=c++23', '-O3', '-march=haswell',
              '-ffp-contract=off', '-Wall', '-Wextra', '-Werror',
              str(directory / 'test61_phase2_controls.cpp'), '-o', str(exe)]
        built = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, check=False)
        (directory / 'build.log').write_text(built.stdout)
        if built.returncode:
            raise SystemExit(f'control {name} did not compile; see {directory}/build.log')
        execution = shlex.split(a.runner) + [str(exe)]
        run = subprocess.run(execution, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, timeout=30, check=False)
        (directory / 'run.log').write_text(run.stdout)
        expected = 0 if name == 'baseline' else 1
        marker = 'OBSERVER_CONTROL_PASS 9' if name == 'baseline' else 'OBSERVER_CONTROL_FAIL'
        if run.returncode != expected or marker not in run.stdout:
            raise SystemExit(f'control {name} missed its intended outcome: {run.returncode} {run.stdout}')
        results.append({'name': name, 'compile': cmd, 'execution': execution,
                        'exit': run.returncode, 'output': run.stdout})
        print(f'{name}: exit {run.returncode}: {run.stdout.strip()}')
    (a.output / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    return 0

if __name__ == '__main__':
    sys.exit(main())
