#!/usr/bin/env python3
"""Compare fixed-parameter V0 models against all ten owner-provided WAVs.

No per-file phase, arrival, position or gain fit is performed. No normalization
of model versus output is performed. All available complete steady windows are
measured; event 0 and any incomplete last window are separately marked.
"""
import argparse
import csv
import io
import json
import math
import zipfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from chorus_reference_v0 import Settings, render

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / 'previous-evidence' / 'Rec_B.zip'
CASES = {
    'L01': (0., 0., 0.), 'L02': (0., 0., 1.), 'L03': (0., .5, 1.),
    'L04': (.5, 0., 1.), 'L05': (.5, .25, 1.), 'L06': (.5, .5, 1.),
    'L07': (.5, 1., 1.), 'L08': (1., .5, 1.), 'L09': (5., .5, 1.),
    'L10': (.5, .5, .5),
}


def db_ratio(a, b):
    ar = float(np.sqrt(np.mean(np.square(a))))
    br = float(np.sqrt(np.mean(np.square(b))))
    return -math.inf if ar == 0 and br else 20*math.log10(ar/br) if br and ar else math.nan


def csvwrite(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--all-models', action='store_true', help='compare independently specified alternative kernels')
    args = parser.parse_args()
    audio = {}
    with zipfile.ZipFile(DATASET) as z:
        for name in CASES:
            sr, samples = wavfile.read(io.BytesIO(z.read(name+'.wav')))
            assert sr == 44100 and samples.dtype == np.int32 and samples.shape == (882000, 2)
            # scipy returns 24-bit PCM left-justified in signed int32.
            audio[name] = samples.astype(np.float64) / 2**31
    dry = audio['L01']
    events = np.flatnonzero(np.max(np.abs(dry), axis=1) > 1e-5)
    assert len(events) == 21 and np.all(np.diff(events[1:]) == 44100)
    assert np.array_equal(audio['L02'], audio['L03']) and np.array_equal(audio['L02'], audio['L04'])
    mixerr = float(np.max(np.abs(audio['L10'] - .5*(dry + audio['L06']))))
    # One shared constrained fit, learned ONLY from sparse L05-L08 event 1/2
    # centroids by the retained fit_reference_waveforms.py. Apply without per-file
    # phase, delay or gain fit; L09 is held out for timing only.
    fit = json.loads((ROOT/'previous-evidence'/'reference-waveform-fit.json').read_text())['triangle']
    models = {
        'V0_lagrange3_post': Settings(),
        'V0_shared_phase_scale': Settings(
            phase_origin_seconds=fit['origin_samples']/44100.,
            full_range_ms=fit['excursion_scale_samples']*1000/44100.)
    }
    if args.all_models:
        models.update({
            'lagrange3_pre': Settings(smoothing='pre'),
            'catmull_pre': Settings(interpolation='catmull', smoothing='pre'),
            'catmull_post': Settings(interpolation='catmull', smoothing='post'),
            'lagrange5_pre': Settings(interpolation='lagrange5', smoothing='pre'),
            'lagrange5_post': Settings(interpolation='lagrange5', smoothing='post'),
            'linear_pre': Settings(interpolation='linear', smoothing='pre'),
            'linear_post': Settings(interpolation='linear', smoothing='post'),
            'bspline2_only': Settings(interpolation='bspline2', smoothing='none'),
        })
    summaries, kernels, coefficients = [], [], []
    for modelname, cfg in models.items():
        for name, (rate, depth, mix) in CASES.items():
            predicted = render(dry, rate, depth, mix, cfg)
            actual = audio[name]
            steady_mask = np.zeros(len(dry), dtype=bool)
            horizon = int(math.ceil(102 + (1000*depth if rate else 0))) + 12
            if mix:
                p_wet = (predicted - (1-mix)*dry)/mix
                a_wet = (actual - (1-mix)*dry)/mix
            for ei, event in enumerate(events):
                end = min(len(dry), int(event)+horizon)
                complete = end == int(event)+horizon
                if ei and complete:
                    steady_mask[event:end] = True
                if not mix:
                    continue
                for ch in (0, 1):
                    norm = dry[event, ch]
                    t = np.arange(end-event)
                    aa = a_wet[event:end, ch] / norm
                    pp = p_wet[event:end, ch] / norm
                    asum = float(aa.sum())
                    psum = float(pp.sum())
                    ac = float(t@aa/asum) if abs(asum) > 1e-12 else math.nan
                    pc = float(t@pp/psum) if abs(psum) > 1e-12 else math.nan
                    kernels.append(dict(model=modelname, file=name, event=ei, channel=ch,
                        input_sample=int(event), complete=complete, ref_centroid=ac,
                        model_centroid=pc, centroid_error_samples=pc-ac,
                        ref_signed_area=asum, model_signed_area=psum,
                        relative_l2=float(np.linalg.norm(pp-aa)/np.linalg.norm(aa)) if np.linalg.norm(aa) else math.nan,
                        max_abs_coefficient_error=float(np.max(np.abs(pp-aa)))))
                    if modelname == 'V0_lagrange3_post':
                        support = np.flatnonzero((np.abs(aa) > 1e-10) | (np.abs(pp) > 1e-10))
                        for k in support:
                            coefficients.append(dict(file=name,event=ei,channel=ch,complete=complete,
                                offset_samples=int(k),reference=float(aa[k]),model=float(pp[k]),
                                residual=float(pp[k]-aa[k])))
            summaries.append(dict(model=modelname, file=name, rate_hz=rate, intensity=depth,
                mix=mix, relative_full_db=db_ratio(predicted-actual, actual),
                relative_steady_db=db_ratio((predicted-actual)[steady_mask], actual[steady_mask]) if np.any(steady_mask) else '',
                max_abs_error=float(np.max(np.abs(predicted-actual))),
                rms_ref=float(np.sqrt(np.mean(actual**2))),
                rms_model=float(np.sqrt(np.mean(predicted**2)))))
            print(modelname, name, 'full dB', summaries[-1]['relative_full_db'],
                  'steady dB', summaries[-1]['relative_steady_db'], flush=True)
    prefix = 'all-models' if args.all_models else 'v0'
    csvwrite(ROOT/(prefix+'-waveform-results.csv'), summaries)
    csvwrite(ROOT/(prefix+'-event-results.csv'), kernels)
    csvwrite(ROOT/(prefix+'-signed-coefficients.csv'), coefficients)
    (ROOT/(prefix+'-verification.json')).write_text(json.dumps(dict(
        dataset=str(DATASET.name), sample_rate=44100, events=events.tolist(),
        zero_cases_identical=True, mix_max_abs_error=mixerr,
        model_configurations={k: asdict(v) for k, v in models.items()},
        exclusions='first event and incomplete windows excluded from steady, retained in full'), indent=2)+'\n')


if __name__ == '__main__':
    main()
