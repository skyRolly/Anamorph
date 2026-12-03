#!/usr/bin/env python3
"""Unmodified 8 ms full-wet VST3 plus offline post-multiply difference filtering."""
from pathlib import Path
import csv,sys
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'chorus-phase-ii'))
from host_bass import BUNDLES,open_plugin,FS,BLOCK
from filter_grid import metric
n=np.arange(5*FS,dtype=float);rows=[];sos=signal.butter(1,100,'highpass',fs=FS,output='sos')
for depth in (0.,.5,1.):
 for source in ('mono','stereo'):
  plug=open_plugin(BUNDLES['8'],1.,depth)
  for freq in (20,30,60,100,150,200,300):
   left=.2*np.sin(2*np.pi*freq*n/FS);right=left if source=='mono' else .15*np.sin(2*np.pi*freq*n/FS+np.pi/2);x=np.ascontiguousarray(np.stack([left,right]),dtype=np.float32)
   wet=plug.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float);dry=x.T.astype(float);fd=signal.sosfilt(sos,wet-dry,axis=0)
   rows.append(dict(path='unmodified-host8-fullwet',source=source,depth=depth,amount=1.,frequency_hz=freq,rate_hz=.5,**metric(dry[FS:],wet[FS:],freq)))
   for amount in (0.,.25,.5,.75,1.):
    y=dry.copy() if amount==0 else dry+amount*fd
    if amount==0:assert np.array_equal(y.view(np.uint64),dry.view(np.uint64))
    rows.append(dict(path='unmodified-host8-wet-plus-offline-hp100',source=source,depth=depth,amount=amount,frequency_hz=freq,rate_hz=.5,**metric(dry[FS:],y[FS:],freq)))
  print('completed',depth,source,flush=True)
with (R/'host-filter-endpoints.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
