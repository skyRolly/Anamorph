#!/usr/bin/env python3
"""Bitwise static-plugin unaffected-algorithm comparison, same local toolchain."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys
import time

import numpy as np

HELPERS = Path('/workspace/scratch/anamorph-lrv2-g50/worklogs/chorus-lrv2-g50')
sys.path.insert(0, str(HELPERS))
from hosted_validation import plugin
from hosted_safety import with_os
from hosted_os_transitions import current

p = argparse.ArgumentParser()
p.add_argument('--ref8', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--unsettled-control', action='store_true',
               help='reproduce the preliminary negative control without waiting for OS state')
args = p.parse_args()

rng = np.random.default_rng(37079)
audio = rng.uniform(-.2, .2, (2, 16384)).astype(np.float32)
cases = [('Haas', None), ('Velvet Noise', None)] + [('Dimensional', d) for d in ('Subtle','Classic','Wide','Lush')]
rows = []
for algo, style in cases:
    for os in range(1, 5):
        for drive in (0.0, 0.25): # normalized: 0 and 6 dB under current registry
            outputs = []
            latencies = []
            for bundle in (args.ref8, args.candidate):
                inst = plugin(bundle, .5, .5, .75)
                inst.raw_state = with_os(inst.raw_state, os)
                if not args.unsettled_control:
                    time.sleep(.3) # let the wrapper adopt restored state before activation
                inst.widen_algorithm = algo
                if style is not None:
                    inst.dimensional_style = style
                inst.parameters['drive'].raw_value = drive
                result = inst.process(audio, sample_rate=48000, buffer_size=128, reset=True)
                if not np.isfinite(result).all():
                    raise RuntimeError('non-finite sample')
                outputs.append(result.copy())
                latencies.append(int(inst.reported_latency_samples))
                if not args.unsettled_control and (current(inst) != os or latencies[-1] != (0,4,6,6)[os-1]):
                    raise RuntimeError(('OS state/latency did not settle', os, current(inst), latencies[-1]))
            difference = np.abs(outputs[0] - outputs[1])
            row = {'sample_rate':48000, 'algorithm':algo, 'dim_style':style or '', 'os':(1,2,4,8)[os-1],
                   'drive_normalized':drive, 'equal':np.array_equal(outputs[0], outputs[1]),
                   'max_abs_difference':float(difference.max()), 'ref8_latency':latencies[0],
                   'candidate_latency':latencies[1],
                   'ref8_sha256':hashlib.sha256(outputs[0].tobytes()).hexdigest(),
                   'candidate_sha256':hashlib.sha256(outputs[1].tobytes()).hexdigest()}
            rows.append(row)
            print(row, flush=True)
with args.output.open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
if not all(r['equal'] and r['ref8_latency']==r['candidate_latency'] for r in rows):
    raise SystemExit('comparison mismatch; inspect rows')
