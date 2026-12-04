#!/usr/bin/env python3
"""Quantify an isolated total-delay slew hypothesis; not Anamorph/plugin code."""
import csv,ctypes,hashlib,json,os,platform,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent
LIB=Path(os.environ.get('ANAMORPH_PHASE3_PROBE','/workspace/scratch/anamorph-chorus-phase-iii-probe/phase3_slew.so'))
a=np.ctypeslib.ndpointer(dtype=np.float64,ndim=1,flags='C_CONTIGUOUS')
f=ctypes.CDLL(str(LIB)).phase3_slew
f.argtypes=[a,a,ctypes.c_size_t,ctypes.c_double,ctypes.c_double,ctypes.c_double,ctypes.c_int,ctypes.c_int,a,a,a,a];f.restype=ctypes.c_int

def trajectory(depth,rate,fs,cap=.04,phase=0.,phase180=False,dynamic=True):
 depth=np.ascontiguousarray(depth,dtype=np.float64);rate=np.ascontiguousarray(rate,dtype=np.float64)
 if len(depth)!=len(rate):raise ValueError('length')
 out=[np.empty(len(depth),dtype=np.float64) for _ in range(4)]
 if not f(depth,rate,len(depth),float(fs),float(cap),float(phase),int(phase180),int(dynamic),*out):raise ValueError('invalid input')
 return np.column_stack(out[:2]),np.column_stack(out[2:])

def case(name,fs,block,os,seconds=.35):
 n=round(fs*seconds);start=round(fs*.05);depth=np.full(n,1. if name in ('down','rate') else 0.);rate=np.full(n,.05 if name in ('rate','joint','chatter') else .5)
 if name=='up':depth[start:]=1.
 elif name=='down':depth[start:]=0.
 elif name=='rate':rate[start:]=5.
 elif name=='joint':depth[start:]=1.;rate[start:]=5.
 elif name=='chatter':
  chunks=np.arange(n)//(block*os);depth=(chunks%2).astype(float);rate=np.where(chunks%2,5.,.05)
 else:raise ValueError(name)
 return depth,rate

def stats(actual,target,fs,cap):
 slopes=np.diff(actual,axis=0)*fs/1000.;ratio=1-slopes
 cents=np.where(ratio>0,1200*np.log2(np.maximum(ratio,1e-12)),np.nan)
 err=np.abs(actual-target);tail=err[int(len(err)*.9):]
 return dict(min_delay_ms=float(actual.min()),max_delay_ms=float(actual.max()),max_abs_slope=float(np.max(abs(slopes))),min_source_rate=float(np.min(ratio)),reversed_steps=int(np.count_nonzero(ratio<=0)),bound_violations=int(np.count_nonzero(abs(slopes)>cap+1e-9)) if cap>=0 else '',max_pitch_down_cents=float(np.nanmin(cents)),max_pitch_up_cents=float(np.nanmax(cents)),rms_pitch_cents=float(np.sqrt(np.nanmean(cents*cents))),max_tracking_error_ms=float(err.max()),tail_rms_tracking_error_ms=float(np.sqrt(np.mean(tail*tail))),lr_max_ms=float(np.max(abs(actual[:,0]-actual[:,1]))))

def main():
 rows=[];witness={};start=time.perf_counter();cases=('up','down','rate','joint','chatter')
 for sr in (44100,48000,96000,192000):
  for os in (1,2,4,8):
   fs=sr*os
   for block in (32,128,512):
    for phase in (0.,np.pi/2):
     for name in cases:
      depth,rate=case(name,fs,block,os)
      for cap in (.04,.2):
       out,tgt=trajectory(depth,rate,fs,cap,phase);s=stats(out,tgt,fs,cap)
       if s['bound_violations'] or s['reversed_steps'] or s['min_delay_ms']<2.999999 or s['max_delay_ms']>15.000001:raise AssertionError((sr,os,block,phase,name,cap,s))
       rows.append(dict(host_sr=sr,os_factor=os,working_sr=fs,block=block,phase_deg=round(phase*180/np.pi),scenario=name,cap=cap,**s))
       if sr==48000 and os==1 and block==128 and phase==np.pi/2 and name in ('up','joint'):
        idx=np.arange(0,len(out),24);witness[f'{name}_{cap:g}']=np.column_stack([idx/fs,out[idx],tgt[idx]])
   print('completed',sr,'x',os,flush=True)
 # Explicit unbounded negative control: same model and 10 ms one-pole.
 depth,rate=case('up',48000,128,1);out,tgt=trajectory(depth,rate,48000,-1,np.pi/2);neg=stats(out,tgt,48000,-1)
 if neg['reversed_steps']==0:raise AssertionError('negative control failed to reveal reversed source time')
 # Complete high-rate cycles: limiter may suppress/reshape the desired modulation.
 steady=[]
 for rateHz in (.5,5.):
  n=round(2*48000/max(rateHz,.5));depth=np.ones(n);rate=np.full(n,rateHz)
  for cap in (-1,.04,.1,.2):
   out,tgt=trajectory(depth,rate,48000,cap,0.);s=stats(out,tgt,48000,cap);steady.append(dict(rate_hz=rateHz,cap=cap,**s))
 with (R/'slew-matrix.csv').open('w',newline='') as g:
  w=csv.DictWriter(g,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 with (R/'slew-steady.csv').open('w',newline='') as g:
  w=csv.DictWriter(g,fieldnames=steady[0]);w.writeheader();w.writerows(steady)
 np.savez_compressed(R/'slew-witnesses.npz',**witness)
 summary=dict(cases=len(rows),unbounded_control=neg,bounded_worst_slope=max(r['max_abs_slope'] for r in rows),worst_positive_source_rate=min(r['min_source_rate'] for r in rows),total_bound_violations=sum(r['bound_violations'] for r in rows),total_reversed_steps=sum(r['reversed_steps'] for r in rows),max_delay_range=[min(r['min_delay_ms'] for r in rows),max(r['max_delay_ms'] for r in rows)],library_sha256=hashlib.sha256(LIB.read_bytes()).hexdigest(),python=platform.python_version(),seconds=time.perf_counter()-start,scope='Offline double-precision delay-control model only; not production, not a realtime or host-contract proof.')
 (R/'slew-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
