#!/usr/bin/env python3
"""Compare arrival centroids to delay at the observed fractional output time.

This differs from centroid of the synthesized impulse kernel: no interpolation
kernel is simulated here. Both methods are retained rather than conflated.
"""
import csv
import json
import math
import numpy as np
from pathlib import Path
from analyze_captures import ROOT,D_SETTINGS,write_csv
from chorus_reference_v12 import Config,trajectories


def main():
    raw=list(csv.DictReader((ROOT/'rec-d-centroids.csv').open()))
    stats=json.loads((ROOT/'rec-d-verification.json').read_text())
    rows=[];detail=[]
    for tag in ('S03','S04','S07','S08'):
        fs,rate,intensity,_=D_SETTINGS[tag]
        origin=stats['S01' if fs==48000 else 'S05']['origin']
        selected=[r for r in raw if r['file']==tag and r['complete']=='True']
        n=24*fs
        for mode in ('fixed','fixed_time'):
            d=trajectories(n,rate,intensity,origin,Config(sample_rate=fs,control=mode))
            errs=[]
            for r in selected:
                pos=int(r['input_sample'])+float(r['reference_centroid']);i=int(math.floor(pos));f=pos-i;ch=int(r['channel'])
                prediction=(1-f)*d[i,ch]+f*d[i+1,ch]
                err=prediction-float(r['reference_centroid']);errs.append(err)
                detail.append(dict(file=tag,control=mode,event=r['event'],channel=ch,
                    measured_centroid=r['reference_centroid'],prediction=prediction,error=err))
            row=dict(file=tag,control=mode,centroid_rms_samples=float(np.sqrt(np.mean(np.square(errs)))),
                     centroid_max_abs_samples=float(np.max(np.abs(errs))),n=len(errs))
            rows.append(row);print(row)
    write_csv(ROOT/'rec-d-control-centroids.csv',rows)
    write_csv(ROOT/'rec-d-control-centroid-details.csv',detail)


if __name__=='__main__':main()
