#!/usr/bin/env python3
"""Actual 14/9/8 VST3 references; LF90 remains an external hybrid proxy."""
from pathlib import Path
import csv,sys
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'chorus-phase-ii'))
from host_bass import BUNDLES,open_plugin,FS,BLOCK,FREQS
from filter_grid import metric
n=np.arange(5*FS,dtype=float);rows=[];hp=signal.butter(1,100,'highpass',fs=FS,output='sos')
for name,b in BUNDLES.items():
 for source in ('mono','stereo'):
  p=open_plugin(b,.5,.5);pwet=open_plugin(b,1.,.5) if name=='8' else None
  for f in FREQS:
   left=.2*np.sin(2*np.pi*f*n/FS);right=left if source=='mono' else .15*np.sin(2*np.pi*f*n/FS+np.pi/2)
   x=np.ascontiguousarray(np.stack([left,right]),dtype=np.float32);y=p.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float)
   xx=x.T.astype(float);rows.append(dict(path=f'host-{name}ms',source=source,frequency_hz=f,amount=.5,depth=.5,rate_hz=.5,**metric(xx[FS:],y[FS:],f)))
   if pwet:
    wet=pwet.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float);hybrid=xx+.5*signal.sosfilt(hp,wet-xx,axis=0)
    rows.append(dict(path='host-8ms-wet-plus-offline-difference-hp100',source=source,frequency_hz=f,amount=.5,depth=.5,rate_hz=.5,**metric(xx[FS:],hybrid[FS:],f)))
  print('completed',name,source,flush=True)
with (R/'host-stereo-bass.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
