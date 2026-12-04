#!/usr/bin/env python3
"""Measure a *research-only* slope guard, including its fidelity cost.

The illustrative guard is not an accepted production constant or a proposed
unreviewed implementation. It demonstrates the initialization trade-off.
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from analyze_captures import ROOT, read_archive, db, rms, C_SETTINGS
from chorus_reference_v12 import Config, capture_origin, render
from chorus_reference_v0 import _sample, _smooth3


def guarded(dry,rate,intensity,mix,origin,limit,kind='state_clipped',fs=44100):
    n=len(dry);t=np.arange(n-origin,dtype=np.float64)
    phase=(t*rate/fs)%1;tri=1-np.abs(2*phase-1)
    full_range=1000*fs/44100*intensity;base=math.floor(100*fs/44100)+2
    left=full_range*tri;right=full_range*(1-tri)
    s0=s1=0.;q0=q1=0.;d=np.full((n,2),float(base),dtype=np.float64)
    for i,(a,b) in enumerate(zip(left,right),origin):
        d[i,0]+=q0;d[i,1]+=q1
        if kind=='state_clipped':
            q0+=max(-limit,min(limit,.001*(a-q0)))
            q1+=max(-limit,min(limit,.001*(b-q1)))
        elif kind=='separate_read_slew':
            s0=.999*s0+.001*a;s1=.999*s1+.001*b
            q0+=max(-limit,min(limit,s0-q0))
            q1+=max(-limit,min(limit,s1-q1))
        else:raise ValueError('unknown limiter')
    times=np.arange(n,dtype=np.float64);y=np.empty_like(dry,dtype=np.float64)
    for ch in (0,1):
        wet=_smooth3(_sample(dry[:,ch],times-d[:,ch],'lagrange3'))
        y[:,ch]=(1-mix)*dry[:,ch]+mix*wet
    return y,d


def normalize_metrics(rows):
    for row in rows:
        for key,value in tuple(row.items()):
            if isinstance(value,float) and not math.isfinite(value):
                row[key]=None
                row[key+'_status']=('undefined' if math.isnan(value)
                                    else 'negative_infinity' if value<0 else 'positive_infinity')
    return rows


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--rec-d',type=Path);args=parser.parse_args()
    data,_=read_archive(ROOT/'Rec_C.zip');dry=data['M01'][1]
    origin=capture_origin(np.flatnonzero(np.any(dry!=0,axis=1))[0]);out=[]
    for tag in ('M03','M05','M07','M09','M10'):
        rate,intensity,mix=C_SETTINGS[tag];actual=data[tag][1]
        nominal=render(dry,rate,intensity,mix,origin,Config(model='V1'))
        for kind,limit in (('state_clipped',.25),('state_clipped',.5),('state_clipped',.95),
                           ('separate_read_slew',.5),('separate_read_slew',.95)):
            y,d=guarded(dry,rate,intensity,mix,origin,limit,kind)
            item=dict(dataset='Rec_C',file=tag,kind=kind,research_limit_samples_per_sample=limit,
              nominal_db=db(nominal-actual,actual),guarded_db=db(y-actual,actual),
              guarded_vs_nominal_db=db(y-nominal,nominal),
              min_source_time_step=float(np.min(1-np.diff(d,axis=0))))
            assert item['min_source_time_step']>=1-limit-1e-10
            out.append(item);print(item,flush=True)
    if args.rec_d:
        data,_=read_archive(args.rec_d)
        for tag,drytag,rate,fs in (('S03','S01',.5,48000),('S04','S01',5.,48000),
                                   ('S07','S05',.5,96000),('S08','S05',5.,96000)):
            dry=data[drytag][1];actual=data[tag][1];mix=1.;intensity=.5
            origin=capture_origin(np.flatnonzero(np.any(dry!=0,axis=1))[0])
            nominal=render(dry,rate,intensity,mix,origin,Config(sample_rate=fs))
            for limit in (.5,.95):
                y,d=guarded(dry,rate,intensity,mix,origin,limit,'separate_read_slew',fs)
                item=dict(dataset='Rec_D',file=tag,kind='separate_read_slew',research_limit_samples_per_sample=limit,
                  nominal_db=db(nominal-actual,actual),guarded_db=db(y-actual,actual),
                  guarded_vs_nominal_db=db(y-nominal,nominal),
                  min_source_time_step=float(np.min(1-np.diff(d,axis=0))))
                assert item['min_source_time_step']>=1-limit-1e-10
                out.append(item);print(item,flush=True)
        for tag,drytag,rate,mix in (('V02','V01',.5,1.),('V03','V01',5.,1.),
                                    ('V05','V04',.5,1.),('V06','V04',5.,1.),
                                    ('V08','V07',.5,.5),('V10','V09',.5,.5)):
            dry=data[drytag][1];actual=data[tag][1];fs=44100;intensity=.5
            origin=capture_origin(np.flatnonzero(np.any(dry!=0,axis=1))[0])
            nominal=render(dry,rate,intensity,mix,origin,Config(sample_rate=fs))
            y,d=guarded(dry,rate,intensity,mix,origin,.5,'separate_read_slew',fs)
            item=dict(dataset='Rec_D',file=tag,kind='separate_read_slew',research_limit_samples_per_sample=.5,
              nominal_db=db(nominal-actual,actual),guarded_db=db(y-actual,actual),
              guarded_vs_nominal_db=db(y-nominal,nominal),
              min_source_time_step=float(np.min(1-np.diff(d,axis=0))))
            assert item['min_source_time_step']>=.5-1e-10
            out.append(item);print(item,flush=True)
    (ROOT/'guarded-control-results.json').write_text(json.dumps(normalize_metrics(out),indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
