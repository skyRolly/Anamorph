#!/usr/bin/env python3
"""Frozen 8 ms delay filter controls; not time-varying plugin measurements."""
from pathlib import Path
import csv
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent;SR=48000;f=np.geomspace(10,2000,2000);w=2*np.pi*f/SR;delay=np.exp(-1j*2*np.pi*f*.008);rows=[]
for order in (1,2):
 for cutoff in (60,80,100,120,150,200):
  sos=signal.butter(order,cutoff,btype='highpass',fs=SR,output='sos');_,h=signal.sosfreqz(sos,worN=w); H=1+.5*h*(delay-1); phase=np.unwrap(np.angle(H));gd=-np.gradient(phase,2*np.pi*f)*1000
  for i in range(len(f)):
   rows.append(dict(order=order,cutoff_hz=cutoff,frequency_hz=f[i],gain_db=20*np.log10(abs(H[i])),phase_deg=phase[i]*180/np.pi,group_delay_ms=gd[i]))
with (R/'frozen-filter-response.csv').open('w',newline='') as g:
 wr=csv.DictWriter(g,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
for order in (1,2):
 a=[r for r in rows if r['order']==order and r['cutoff_hz']==100 and 20<=r['frequency_hz']<=300];print('order',order,'20-300Hz gain range',round(min(x['gain_db'] for x in a),2),round(max(x['gain_db'] for x in a),2),'dB')
