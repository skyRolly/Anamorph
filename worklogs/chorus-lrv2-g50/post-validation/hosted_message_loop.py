#!/usr/bin/env python3
"""Pedalboard live VST3 state-restore probe with its editor message loop running."""
import argparse
import csv
import ctypes
import sys
import threading
import time
from pathlib import Path

import numpy as np

# The Xvfb-only host has no real desktop. Record X errors without allowing
# Xlib's default handler to terminate this isolated test process.
xlib = ctypes.CDLL('libX11.so.6')
errors = []
@ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
def xerror(display, event):
    errors.append('XError')
    return 0
xlib.XSetErrorHandler.argtypes = [type(xerror)]
xlib.XSetErrorHandler(xerror)

ROOT = Path('/workspace/scratch/anamorph-lrv2-g50/worklogs/chorus-lrv2-g50')
sys.path.insert(0, str(ROOT))
from hosted_os_transitions import current
from hosted_safety import with_os
from hosted_validation import plugin

parser = argparse.ArgumentParser()
parser.add_argument('bundle', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
p = plugin(args.bundle, .5, .5, .5)
p.process(np.zeros((2, 4096), dtype=np.float32), sample_rate=48000, buffer_size=128, reset=True)
closed = threading.Event()
settings = (1, 2, 3, 1, 4, 2, 1, 3, 4, 3, 2, 4, 1)
results = []
error = []

def worker():
    try:
        time.sleep(.5)
        # All 12 ordered transitions among Off, 2x, 4x and 8x, once each.
        for setting in settings:
            before = int(p.reported_latency_samples)
            p.raw_state = with_os(p.raw_state, setting)
            start = time.monotonic()
            observed = []
            for block in range(160):
                n = np.arange(128) + block * 128
                audio = np.stack((.1*np.sin(2*np.pi*220*n/48000), .08*np.sin(2*np.pi*337*n/48000))).astype(np.float32)
                out = p.process(audio, sample_rate=48000, buffer_size=128, reset=False)
                if not np.isfinite(out).all():
                    raise RuntimeError('nonfinite output')
                observed.append(int(p.reported_latency_samples))
                time.sleep(.005)
            expected = (0, 4, 6, 6)[setting-1]
            first = next((i for i, v in enumerate(observed) if v == expected), None)
            row = {'setting':setting, 'state':current(p), 'before':before, 'expected':expected,
                   'observed_end':observed[-1], 'first_matching_block':first,
                   'elapsed_seconds':round(time.monotonic()-start,3)}
            results.append(row)
            print(row, flush=True)
    except BaseException as exc:
        error.append(repr(exc))
    finally:
        closed.set()

thread = threading.Thread(target=worker, daemon=True)
thread.start()
p.show_editor(closed)
thread.join(timeout=10)
print('X11 errors:', len(errors), flush=True)
if error:
    raise RuntimeError(error)
if thread.is_alive() or len(results) != len(settings):
    raise RuntimeError(f'Incomplete message-loop probe: {len(results)}/{len(settings)} settings')
with args.output.open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)
if any(r['expected'] != r['observed_end'] or r['setting'] != r['state'] for r in results):
    raise SystemExit('reported state or latency mismatch')
