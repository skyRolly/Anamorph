#!/usr/bin/env python3
"""Finite-output and step proxy during simultaneous hosted VST3 parameter changes."""
import csv, time
from pathlib import Path
import numpy as np
import pedalboard
scope={'__file__': str(Path(__file__).with_name('host_latency.py'))}
exec(Path(scope['__file__']).read_text().split('rows = []')[0],scope)
rows=[]
for sr in (44100,48000,96000,192000):
 for combo in (1,2,3,4):
  for candidate in ('ref8','short4','side8','side4'):
   p=pedalboard.load_plugin(str(scope['ROOT']/candidate/'Anamorph.vst3'))
   p.widen_algorithm='Chorus';p.parameters['multiband_enable'].raw_value=0.
   p.raw_state=scope['with_os'](p.raw_state,combo);time.sleep(.5)
   pieces=[]
   steps={0:(.5,.5,.383215),30:(1.,1.,1.),60:(0.,0.,0.),90:(.75,1.,0.),120:(.25,0.,1.)}
   for block in range(150):
    if block in steps:
     amount,depth,rate=steps[block]
     p.parameters['amount'].raw_value=amount
     p.parameters['chorus_depth'].raw_value=depth
     p.parameters['chorus_rate'].raw_value=rate
    n=block*128+np.arange(128,dtype=np.float64)
    x=np.stack((.1*np.sin(2*np.pi*220*n/sr),.08*np.sin(2*np.pi*337*n/sr+.3))).astype(np.float32)
    y=p.process(x,sample_rate=sr,buffer_size=128,reset=False)
    assert np.isfinite(y).all(), (candidate,sr,combo,block)
    pieces.append(y)
   y=np.concatenate(pieces,axis=1)
   latency=int(p.reported_latency_samples)
   assert latency==(0,4,6,6)[combo-1],(candidate,sr,combo,latency)
   rows.append(dict(candidate=candidate,sample_rate=sr,os_combo=combo,latency=latency,
                    peak=float(np.max(np.abs(y))),max_step=float(np.max(np.abs(np.diff(y,axis=1))))))
  print('complete',sr,combo,flush=True)
out=Path(__file__).with_name('host-automation.csv')
with out.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
print('all',len(rows),'host cases finite',flush=True)
