#!/usr/bin/env python3
"""Non-vacuity control: compare double-clock and matched-float-clock models to hosted 8 ms."""
from pathlib import Path
import csv,sys
import numpy as np
R=Path(__file__).resolve().parent
sys.path[:0]=[str(R.parent/'chorus-phase-ii'),str(R.parent/'chorus-temporal-fusion')]
from host_bass import BUNDLES,open_plugin,FS,BLOCK
from make_review_audio import src,wet_model,pre
from clock_reference import clock
from slew_matrix import trajectory
from models import read_at
rows=[]
for name,clip in src.items():
 x=np.vstack([np.zeros((pre,2)),clip]).astype(np.float32).astype(float);p=open_plugin(BUNDLES['8'],.5,.5)
 host=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float)[pre:]
 n=np.arange(len(x));delays,_=trajectory(np.full(len(x),.5),np.full(len(x),.5),FS,-1.,0.,False,False)
 oldwet=np.column_stack([read_at(x[:,c],n-delays[:,c]*FS/1000) for c in (0,1)]);old=(.5*(x+oldwet))[pre:]
 s,c=clock(len(x),FS,.5,BLOCK);new=(.5*(x+wet_model(x,s,c)))[pre:]
 rms=lambda a:np.sqrt(np.mean(a*a));err=lambda a:float(20*np.log10(max(rms(a-host),1e-30)/rms(host)))
 rows.append(dict(source=name,double_clock_error_db=err(old),float_clock_error_db=err(new)))
 if name=='percussion':np.savez_compressed(R/'clock-negative-control.npz',host=host.astype('f4'),double_clock=old.astype('f4'),float_clock=new.astype('f4'))
 print(name,round(err(old),2),round(err(new),2),flush=True)
assert max(r['float_clock_error_db'] for r in rows)<-65
assert next(r['double_clock_error_db'] for r in rows if r['source']=='percussion')>-15
with (R/'audio-clock-control.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
