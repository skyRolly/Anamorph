#!/usr/bin/env python3
"""Offline bounded-read control seed across host rates/OS and automation.

This is not a host, wrapper, real-time, oversampling-filter or listening test.
It models the reviewed candidate envelope and deliberately mutates controls.
"""
import csv
import math
from pathlib import Path
import numpy as np
from analyze_captures import ROOT,write_csv
from chorus_reference_v0 import _sample


def test(fs,k):
    n=12000;working=fs*k;alpha=1-.999**(1/k)
    base=k*(math.floor(100*fs/44100)+2);maximum=k*(1000*fs/44100)
    phase=0.;s=np.zeros(2);q=np.zeros(2);raw_d=np.empty((n,2));bounded_d=np.empty((n,2))
    wet_amount=np.empty(n)
    for i in range(n):
        # Simultaneous parameter transitions while the synthetic input is active.
        if i<3000:rate=.05;depth=1.;amount=.5
        elif i<6000:rate=5.;depth=0.;amount=0.
        elif i<9000:rate=5.;depth=1.;amount=1.
        else:rate=.05;depth=.5;amount=.25
        tri=1-abs(2*phase-1);targets=maximum*depth*np.array((tri,1-tri))
        raw_d[i]=base+s;bounded_d[i]=base+q;wet_amount[i]=amount
        s=.999**(1/k)*s+alpha*targets
        q=q+np.clip(s-q,-.5,.5)
        phase=(phase+rate/working)%1
    raw_step=1-np.diff(raw_d,axis=0);bound_step=1-np.diff(bounded_d,axis=0)
    t=np.arange(n)/working;x=.1*np.sin(2*np.pi*997*t)
    outputs=[]
    for d in (raw_d,bounded_d):
        y=np.empty((n,2));sample_time=np.arange(n,dtype=np.float64)
        for ch in (0,1):
            wet=_sample(x,sample_time-d[:,ch],'lagrange3')
            filtered=.75*wet.copy();filtered[k:]+=.125*wet[:-k];filtered[:-k]+=.125*wet[k:]
            y[:,ch]=(1-wet_amount)*x+wet_amount*filtered
        outputs.append(y)
    delta=outputs[1]-outputs[0]
    finite=all(np.isfinite(x).all() for x in (*outputs,raw_d,bounded_d))
    assert finite and bound_step.min()>=.5-1e-10
    # The limiter must detect a problematic startup at some working rates.
    return dict(host_rate=fs,os_factor=k,alpha_work=alpha,base_work=base,
       raw_min_source_time_step=float(raw_step.min()),guarded_min_source_time_step=float(bound_step.min()),
       max_abs_audio_difference=float(np.max(abs(delta))),max_guarded_output_step=float(np.max(abs(np.diff(outputs[1],axis=0)))),
       max_delay_samples=float(bounded_d.max()),finite=finite)


if __name__=='__main__':
    rows=[test(fs,k) for fs in (44100,48000,96000,192000) for k in (1,2,4,8)]
    assert any(r['raw_min_source_time_step']<0 for r in rows)
    write_csv(ROOT/'automation-safety-model.csv',rows)
    print('PASS: 16 model cases; limiter engaged and source-time step >= 0.5; not plugin validation')
