#!/usr/bin/env python3
"""Controlled numeric variants, shared settings across files (no fitting)."""
import argparse
import csv
import math
from pathlib import Path
import numpy as np
from scipy.signal import lfilter
from analyze_captures import ROOT, C_SETTINGS, db, read_archive, write_csv
from chorus_reference_v12 import Config, capture_origin, render
from chorus_reference_v0 import _sample, _smooth3


def variant(dry,rate,intensity,mix,origin,mode,fs=44100):
    n=len(dry);t=np.arange(n-origin,dtype=np.float64)
    phase=(rate*t/fs)%1
    if mode=='triangle_float32':
        phase=phase.astype(np.float32)
        tri=(np.float32(1)-np.abs(np.float32(2)*phase-np.float32(1))).astype(np.float64)
    else:tri=1-np.abs(2*phase-1)
    extent=1000*fs/44100*intensity;base=math.floor(100*fs/44100)+2
    target=np.column_stack((extent*tri,extent*(1-tri)))
    if mode=='state_float32':
        state=lfilter(np.array([.001],np.float32),np.array([1,-.999],np.float32),
                      target.astype(np.float32),axis=0).astype(np.float64)
    else:state=lfilter([.001],[1,-.999],target,axis=0)
    delays=np.full((n,2),base,np.float64);delays[origin+1:]+=state[:-1]
    if mode=='delay_float32':delays=delays.astype(np.float32).astype(np.float64)
    if mode=='updated_state':delays[origin:]=base+state
    out=np.empty_like(dry);times=np.arange(n,dtype=np.float64)
    for ch in (0,1):
        wet=_smooth3(_sample(dry[:,ch],times-delays[:,ch],'lagrange3'))
        out[:,ch]=(1-mix)*dry[:,ch]+mix*wet
    return out


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--rec-d',type=Path);args=parser.parse_args()
    data,_=read_archive(ROOT/'Rec_C.zip');dry=data['M01'][1]
    origin=capture_origin(np.flatnonzero(np.any(dry!=0,axis=1))[0])
    rows=[]
    for tag in ('M03','M05','M07','M08','M09','M10'):
        r,i,m=C_SETTINGS[tag];actual=data[tag][1]
        nominal=render(dry,r,i,m,origin,Config(model='V1'))
        for mode in ('nominal','state_float32','triangle_float32','delay_float32','updated_state'):
            y=nominal if mode=='nominal' else variant(dry,r,i,m,origin,mode)
            row=dict(dataset='Rec_C',file=tag,variant=mode,residual_db=db(y-actual,actual),
              difference_from_nominal_db=db(y-nominal,nominal))
            rows.append(row);print(row,flush=True)
    if args.rec_d:
        data,_=read_archive(args.rec_d)
        for tag,drytag,rate,fs in (('S03','S01',.5,48000),('S04','S01',5.,48000),
                                  ('S07','S05',.5,96000),('S08','S05',5.,96000)):
            dry=data[drytag][1];actual=data[tag][1]
            origin=capture_origin(np.flatnonzero(np.any(dry!=0,axis=1))[0]);i=.5;m=1.
            nominal=render(dry,rate,i,m,origin,Config(sample_rate=fs))
            for mode in ('nominal','state_float32','triangle_float32','delay_float32','updated_state'):
                y=nominal if mode=='nominal' else variant(dry,rate,i,m,origin,mode,fs)
                row=dict(dataset='Rec_D',file=tag,variant=mode,residual_db=db(y-actual,actual),
                    difference_from_nominal_db=db(y-nominal,nominal))
                rows.append(row);print(row,flush=True)
    write_csv(ROOT/'precision-controls.csv',rows)


if __name__=='__main__':main()
