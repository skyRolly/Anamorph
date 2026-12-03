#!/usr/bin/env python3
"""Spectra of the sparse L10 impulse responses, not a continuous LF sine test."""
from pathlib import Path
import csv,zipfile
import numpy as np
from analyze_reference import pcm24,SR
R=Path(__file__).resolve().parent
with zipfile.ZipFile(R/'Rec_B.zip') as z:
 dry,_=pcm24(z.read('L01.wav'));out,_=pcm24(z.read('L10.wav'))
events=np.flatnonzero(np.max(abs(dry),axis=1)>0);n=np.arange(800);rows=[]
for ev,at in enumerate(events[1:],1):
 if at+800>len(out):continue
 for freq in (20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300):
  h=np.sum(out[at:at+800]*np.exp(-2j*np.pi*freq*n/SR)[:,None],axis=0)/dry[at,0];m=(h[0]+h[1])/2;s=(h[0]-h[1])/2
  rows.append(dict(event=ev,frequency_hz=freq,left_db=20*np.log10(max(abs(h[0]),1e-15)),right_db=20*np.log10(max(abs(h[1]),1e-15)),mono_db=20*np.log10(max(abs(m),1e-15)),side_db=20*np.log10(max(abs(s),1e-15))))
with (R/'reference-sampled-impulse-spectrum.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for freq in (30,60,125):
 vals=[r['mono_db'] for r in rows if r['frequency_hz']==freq];print(freq,'Hz sampled L10 mono impulse response range',min(vals),max(vals),'dB')
