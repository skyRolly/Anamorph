#!/usr/bin/env python3
"""Inspect cutoff placement and frozen-response transition gain across working rates."""
from pathlib import Path
import csv,json
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent;freq=np.geomspace(20,1000,512);rows=[]
for order in (1,2):
 for fc in (60,80,100,120,150,200):
  for host in (44100,48000,96000,192000):
   for factor in (1,2,4,8):
    fs=host*factor;sos=signal.butter(order,fc,'highpass',fs=fs,output='sos');_,h=signal.sosfreqz(sos,worN=2*np.pi*freq/fs)
    for f in (20,60,100,150,200,300,1000):
     _,h0=signal.sosfreqz(sos,worN=[2*np.pi*f/fs]);_,hp=signal.sosfreqz(sos,worN=2*np.pi*np.array([f-.1,f+.1])/fs);gd=-np.angle(hp[1]/hp[0])/(2*np.pi*.2)*1000
     rows.append(dict(order=order,cutoff_hz=fc,host_sr=host,oversampling=factor,working_sr=fs,frequency_hz=f,hp_gain_db=float(20*np.log10(abs(h0[0]))),hp_phase_deg=float(np.angle(h0[0],deg=True)),hp_group_delay_ms=float(gd)))
with (R/'filter-rate-response.csv').open('w',newline='') as g:
 w=csv.DictWriter(g,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
# Both structures must use the same high-pass transfer and zero initial state.
x=np.random.default_rng(23).normal(size=(10000,2));wet=np.random.default_rng(24).normal(size=x.shape);sos=signal.butter(1,100,'highpass',fs=48000,output='sos')
a=signal.sosfilt(sos,wet-x,axis=0);b=signal.sosfilt(sos,wet,axis=0)-signal.sosfilt(sos,x,axis=0)
err=float(np.max(abs(a-b)));assert err<1e-12
(R/'filter-math.json').write_text(json.dumps(dict(complementary_linear_identity_max_abs=err,scope='zero-state identical filters in double precision only; not a deployed crossover implementation'),indent=2)+'\n');print('matched-complementary identity max error',err)
