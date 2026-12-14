#!/usr/bin/env python3
"""Verify the built observer and run focused pre-execution controls on a Mac."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--binary', required=True, type=Path)
    ap.add_argument('--machine-record', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    info = json.loads(a.machine_record.read_text())
    address = int(info['symbol_address'], 16)
    cmd = ['otool', '-arch', 'x86_64', '-tvV', str(a.binary)]
    dis = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, timeout=180, check=True).stdout
    selected = []
    for line in dis.splitlines():
        m = re.match(r'^\s*([0-9a-fA-F]{8,16})\s+', line)
        if m and address <= int(m.group(1), 16) < address + 128:
            selected.append(line)
    text = '\n'.join(selected) + '\n'
    (a.output / 'observer-disassembly.txt').write_text(text)
    if 'vucomiss' not in text or 'stmxcsr' not in text:
        raise SystemExit('observer symbol disassembly missing expected instructions')
    env = os.environ.copy()
    env['ROSETTA_ADVERTISE_AVX'] = '1'
    controls = [
        ('positive', '--scope-phase2-positive', 0,
         ['PHASE2_OBSERVER active',
          'PHASE2_TARGET side=L lhs=4637d000 rhs=4637d000 zf=1 pf=0 cf=0 branch_equal=1',
          'PHASE2_TARGET side=R lhs=c637d000 rhs=c637d000 zf=1 pf=0 cf=0 branch_equal=1',
          '6 checks, 0 failures; injected=0']),
        ('seeded-sample', '--scope-phase2-bad-sample', 1,
         ['PHASE2_CONTROL seeded one destination bit',
          'PHASE2_COMPARE side=L lhs=4637d001 rhs=4637d000',
          'scope mismatch: written=17199 got=16384 index=10949',
          'PHASE2_TARGET side=L lhs=4637d001 rhs=4637d000',
          'PHASE2_TARGET right not reached or short-circuited',
          '[FAIL] R7 scope: ...and they are exactly the newest frames, oldest first',
          '6 checks, 1 failures; injected=1'])]
    results = []
    for name, selector, expected, markers in controls:
        command = ['arch', '-x86_64', str(a.binary.resolve()), selector]
        run = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=env, timeout=180, check=False)
        text = run.stdout.decode('utf-8', errors='replace')
        (a.output / f'{name}.log').write_text(text)
        if run.returncode != expected or any(m not in text for m in markers):
            raise SystemExit(f'{name} control missed expected result: exit={run.returncode}; see {name}.log')
        results.append({'name': name, 'command': command, 'exit': run.returncode,
                        'required_markers': markers})
        print(f'{name}: exit {run.returncode}; expected markers observed')
    (a.output / 'targeted-controls.json').write_text(json.dumps(results, indent=2) + '\n')
    return 0

if __name__ == '__main__':
    sys.exit(main())
