#!/usr/bin/env python3
"""Offline constructive causality and source-time counterexample checks.

This is not production DSP. A prediction across an unknown future reset/base
change is deliberately excluded; such boundaries need an explicit design.
"""
import json
from pathlib import Path
import numpy as np
from chorus_reference_v12 import Config, trajectories
from scipy.signal import lfilter
from chorus_reference_v0 import _sample, _smooth3


def interp_known(x,position,available):
    base=int(np.floor(position));u=position-base;result=0.
    for j in (-1,0,1,2):
        idx=base+j
        if idx>available:raise AssertionError('future input read')
        w=1.
        for k in (-1,0,1,2):
            if j!=k:w*=((u-k)/(j-k))
        if 0<=idx<len(x):result+=x[idx]*w
    return result


def causal_equivalence(guarded=False):
    fs=44100;n=12000;rng=np.random.default_rng(20261203)
    x=rng.uniform(-.1,.1,size=n);rates=np.full(n,.5);depth=np.full(n,.5)
    # Abrupt rate/depth changes remain known at the sample where applied.
    rates[4000:]=5.;depth[5000:9000]=1.;depth[9000:]=.25
    phase=0.;states=np.zeros(n);targets=np.zeros(n);delays=np.empty(n);s=0.;q=0.
    for i in range(n):
        delays[i]=102+q
        tri=1-abs(2*phase-1)
        targets[i]=1000*depth[i]*(1-tri)
        s=.999*s+.001*targets[i]
        q=q+max(-.5,min(.5,s-q)) if guarded else s
        states[i]=q
        phase=(phase+rates[i]/fs)%1
    wet=_sample(x,np.arange(n)-delays,'lagrange3')
    offline=_smooth3(wet)
    actual=np.empty(n);prev=0.;max_idx_delta=-99999
    for i in range(n):
        current=interp_known(x,i-delays[i],i)
        next_delay=102+states[i]
        next_wet=interp_known(x,i+1-next_delay,i)
        max_idx_delta=max(max_idx_delta,int(np.floor(i+1-next_delay)+2)-i)
        actual[i]=.125*prev+.75*current+.125*next_wet
        prev=current
    # Offline centered array pads wet[n+1] with zero at the recording end;
    # a live stream can continue, so omit only the last comparison sample.
    err=float(np.max(abs(actual[:-1]-offline[:-1])))
    trailing=np.zeros(n);trailing[2:]=.125*wet[:-2]+.75*wet[1:-1]+.125*wet[2:]
    negative=float(np.max(abs(trailing[3:-1]-offline[3:-1])))
    assert err<1e-12 and negative>1e-4 and max_idx_delta<=0
    return dict(samples=n,max_abs_error=err,wrong_trailing_filter_max_error=negative,
        max_future_tap_relative_to_current=max_idx_delta,
        conditions='constant fs/base, no future reset; rate and depth step automation included')


def source_time():
    rows=[]
    for fs in (44100,48000,96000,192000):
        for intensity in (.5,1.):
            d=trajectories(16,.5,intensity,0,Config(sample_rate=fs,model='V2'))
            # Source positions are n-d[n]; the first transition is the largest
            # when zero state faces the complementary trajectory's maximum.
            progression=1-np.diff(d,axis=0)
            extent=1000*fs/44100*intensity
            rows.append(dict(fs=fs,intensity=intensity,initial_right_delay_step=float(d[1,1]-d[0,1]),
                analytical_step=.001*extent,min_source_time_step=float(progression.min()),
                positive=bool(progression.min()>0)))
    assert not next(r for r in rows if r['fs']==96000 and r['intensity']==.5)['positive']
    return rows


if __name__=='__main__':
    out={'causality_unbounded':causal_equivalence(),
      'causality_separate_read_guard':causal_equivalence(guarded=True),
      'raw_model_startup_source_time':source_time(),
      'limitations':'Numerical offline control; no plugin, host, OS-transition, reset or listener validation.'}
    path=Path(__file__).with_name('causal-and-slope-results.json')
    path.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
