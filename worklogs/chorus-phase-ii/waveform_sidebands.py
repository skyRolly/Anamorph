#!/usr/bin/env python3
"""Offline equal-range and matched-pitch comparisons of 997 Hz spectral sidebands."""
from pathlib import Path
import csv
import numpy as np
from prototypes import D,SR,render
R=Path(__file__).resolve().parent;designs={d['name']:d for d in D};n=np.arange(5*SR);x=.12*np.sin(2*np.pi*997*n/SR);x=np.column_stack([x,x]);rows=[]
for name in ('phase-90','triangle-range','triangle-rms-matched','triangle-slope-matched','smoothed-triangle','phase-180','triangle-phase180','smoothed-triangle-phase180'):
 for depth in (.5,1.):
  for rate in (.5,5.):
   for amount in (.5,1.):
    y=render(designs[name],x,amount,depth,rate)[SR:,0];Y=np.fft.rfft(y);power=abs(Y)**2;k=round(997*4);indices=np.arange(max(0,k-400),min(len(Y),k+401));side=np.sum(power[indices])-power[k];total=np.sum(power)
    rows.append(dict(design=name,depth=depth,rate_hz=rate,amount=amount,carrier_fraction=float(power[k]/total),sideband_100hz_fraction=float(side/total),carrier_gain_db=float(20*np.log10(2*abs(Y[k])/(len(y)*.12))),sideband_to_carrier_db=float(10*np.log10(max(side,1e-30)/max(power[k],1e-30)))))
with (R/'waveform-sidebands.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for r in rows:
 if r['depth']==.5 and r['rate_hz']==.5 and r['amount']==1: print(r['design'],round(r['sideband_to_carrier_db'],2),'dB sidebands vs carrier')
