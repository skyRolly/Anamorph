#!/usr/bin/env python3
"""Host the unchanged 8 ms plugin, then filter output-minus-input offline.
This is NOT an implementation inside the plugin.
"""
from pathlib import Path
import csv,time,numpy as np
from scipy import signal
from host_bass import BUNDLES,FS,BLOCK,FREQS,open_plugin,measure
R=Path(__file__).resolve().parent
n=np.arange(5*FS,dtype=float);rows=[]
for depth in (0.,.5,1.):
 for amount in (.25,.5,.75,1.):
  if (amount!=.5 and depth!=.5):continue
  p=open_plugin(BUNDLES['8'],amount,depth)
  for f in FREQS:
   mono=(.2*np.sin(2*np.pi*f*n/FS)).astype(np.float32);x=np.ascontiguousarray(np.stack([mono,mono]));y=p.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True).astype(float);x=x.astype(float)
   variants={'host-8ms':y}
   for cutoff in (60,80,100,120,150,200):
    filt=signal.butter(1,cutoff,btype='highpass',fs=FS,output='sos');variants[f'difference-hp{cutoff}']=x+signal.sosfilt(filt,y-x,axis=1)
   filt=signal.butter(2,100,btype='highpass',fs=FS,output='sos');variants['difference-hp100-order2']=x+signal.sosfilt(filt,y-x,axis=1)
   filt=signal.butter(1,100,btype='highpass',fs=FS,output='sos');wet=(y-(1-amount)*x)/amount;variants['wet-only-hp100']=(1-amount)*x+amount*signal.sosfilt(filt,wet,axis=1)
   for name,v in variants.items():rows.append(dict(model=name,depth=depth,amount=amount,frequency_hz=f,**measure(v[:,FS:],f)))
  print('done',depth,amount,flush=True)
with (R/'host-filter-bass.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
