#!/usr/bin/env python3
"""Retain signed cross-rate impulse kernels without discarding original WAVs."""
import argparse,csv,gzip,io,math
from pathlib import Path
import numpy as np
from analyze_captures import ROOT,D_SETTINGS,read_archive
from chorus_reference_v12 import Config,capture_origin,render

ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);args=ap.parse_args()
data,_=read_archive(args.archive);rows=[]
for tag in ('S02','S03','S04','S06','S07','S08'):
    fs,rate,intensity,mix=D_SETTINGS[tag];dry=data['S01' if fs==48000 else 'S05'][1]
    actual=data[tag][1];events=np.flatnonzero(np.any(dry!=0,axis=1));origin=capture_origin(events[0])
    pred=render(dry,rate,intensity,mix,origin,Config(sample_rate=fs))
    span=2*math.ceil(math.floor(100*fs/44100)+2+1000*fs/44100*intensity)+12
    for i,start in enumerate(events):
        end=min(int(start)+span,int(events[i+1]) if i+1<len(events) else len(dry))
        for ch in (0,1):
            ref=actual[start:end,ch]/dry[start,ch];calc=pred[start:end,ch]/dry[start,ch]
            support=np.flatnonzero((np.abs(ref)>1e-13)|(np.abs(calc)>1e-13))
            for off in support:
                rows.append(dict(file=tag,event=i,channel=ch,offset=int(off),
                    reference=float(ref[off]),model=float(calc[off]),residual=float(calc[off]-ref[off])))
    print(tag,len(rows),flush=True)
with (ROOT/'rec-d-signed-kernels.csv.gz').open('wb') as raw:
    with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as zipped:
        with io.TextIOWrapper(zipped,newline='') as text:
            w=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
