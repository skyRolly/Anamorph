#!/usr/bin/env python3
"""Compare actual ChorusEngine streaming output with guarded model and owner WAVs.

This is a direct module capture, not an AnamorphEngine or hosted-plugin render.
The controlled origin is the documented external capture-alignment hypothesis;
no onset detection occurs inside the candidate. A raw zero-origin output is
reported separately. No per-file gain, delay or phase is fitted.
"""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'chorus-reference-v2'), str(HERE.parent / 'chorus-reference-v0')]
from analyze_captures import wavread, capture_origin, first_nonzero, db, C_SETTINGS, D_SETTINGS, V_SETTINGS
from guarded_control import guarded


def get(z, name):
    return wavread(z.read(name + '.wav'))[2]


def render(binary, dry, fs, rate, depth, amount, origin):
    with tempfile.TemporaryDirectory(prefix='lrv2-render-') as td:
        inp = Path(td) / 'in.raw'; out = Path(td) / 'out.raw'
        dry.astype('<f4').tofile(inp)
        subprocess.run([str(binary), str(inp), str(out), str(fs), '1', str(rate),
                        str(depth), str(amount), '128', str(origin), '0'], check=True)
        return np.fromfile(out, dtype='<f4').reshape(-1, 2).astype(np.float64)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--rec-d', type=Path, required=True); p.add_argument('--quick', action='store_true')
    args = p.parse_args(); rows = []
    with zipfile.ZipFile(HERE.parent / 'chorus-reference-v2' / 'Rec_C.zip') as c, zipfile.ZipFile(args.rec_d) as d:
        groups = [('C', c, n, 'M01', 44100, *C_SETTINGS[n]) for n in C_SETTINGS if n not in ('M01',)]
        groups += [('D', d, n, 'S01' if fs == 48000 else 'S05', fs, rate, depth, mix)
                   for n, (fs, rate, depth, mix) in D_SETTINGS.items() if mix]
        v_dry = {'V02':'V01','V03':'V01','V05':'V04','V06':'V04','V08':'V07','V10':'V09'}
        groups += [('D', d, n, v_dry[n], 44100, V_SETTINGS[n][1], V_SETTINGS[n][2], V_SETTINGS[n][3]) for n in v_dry]
        if args.quick: groups = [g for g in groups if g[2] in ('M02','M05','M07','S03','S07','V02','V05','V08','V10')]
        for group, z, tag, dryname, fs, rate, depth, mix in groups:
            dry = get(z, dryname); ref = get(z, tag)
            origin = capture_origin(first_nonzero(dry))
            model, _ = guarded(dry, rate, depth, mix, origin, .5, 'separate_read_slew', fs)
            actual = render(args.binary, dry, fs, rate, depth, mix, origin)
            unaligned = render(args.binary, dry, fs, rate, depth, mix, -1)
            # Ignore the final sample only: the finite offline array pads future wet with zero.
            sl = slice(None, -1)
            row = dict(dataset=group, capture=tag, fs=fs, origin=origin,
                module_vs_guarded_db=db(actual[sl]-model[sl],model[sl]),
                module_vs_reference_controlled_db=db(actual[sl]-ref[sl],ref[sl]),
                module_vs_reference_unaligned_db=db(unaligned[sl]-ref[sl],ref[sl]),
                max_model_difference=float(np.max(np.abs(actual[sl]-model[sl]))),
                max_reference_difference=float(np.max(np.abs(actual[sl]-ref[sl]))))
            rows.append(row); print(row, flush=True)
    target=HERE / ('stream-comparison-quick.csv' if args.quick else 'stream-comparison.csv')
    with target.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)

if __name__ == '__main__': main()
