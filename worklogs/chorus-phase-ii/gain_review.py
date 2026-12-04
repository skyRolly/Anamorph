#!/usr/bin/env python3
"""Reproduce reported 100% -> 50% wet-smoother settling on actual VST3s."""
import csv
from pathlib import Path
import numpy as np
from host_bass import BUNDLES,open_plugin,FS,BLOCK
R=Path(__file__).resolve().parent
rows=[]
for name,b in BUNDLES.items():
 p=open_plugin(b,1.,.5)
 silence=np.zeros((2,2*FS),dtype=np.float32)
 p.process(silence,sample_rate=FS,buffer_size=BLOCK,reset=True)
 p.parameters['amount'].raw_value=.5
 p.process(np.zeros((2,5*FS),dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=False)
 x=np.zeros((2,FS),dtype=np.float32);x[:,12000]=.25
 y=p.process(x,sample_rate=FS,buffer_size=BLOCK,reset=False)
 rows.append(dict(centre_ms=name,direct_l=float(y[0,12000]),direct_r=float(y[1,12000]),direct_gain=float(y[0,12000]/.25),absolute_error_from_half=float(y[0,12000]/.25-.5)))
 print(rows[-1])
with (R/'gain-review.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
