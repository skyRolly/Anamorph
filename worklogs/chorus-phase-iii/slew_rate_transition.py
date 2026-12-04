#!/usr/bin/env python3
"""Offline variable-working-rate delay-control experiment, not an OS signal path."""
from pathlib import Path
import json,math
import numpy as np
from slew_matrix import trajectory
R=Path(__file__).resolve().parent

def simulate(rates,targets,velocities,cap,phase0=0.):
 n=len(rates);out=np.empty((n,2));target=np.empty((n,2));p=phase0;d=targets[0];previous=None
 for i in range(n):
  fs=rates[i];d+=(targets[i]-d)/max(1.,.01*fs)
  if i:p=math.remainder(p+2*math.pi*velocities[i]/fs,2*math.pi)
  sl,sc=math.sin(p),math.cos(p);want=np.array([3+6*d*(1+sl),3+6*d*(1+sc)])
  if previous is None:previous=want.copy()
  else:
   bound=1000*cap/fs;previous=previous+np.clip(want-previous,-bound,bound)
  out[i]=previous;target[i]=want
 return out,target

host=48000;sections=[1,2,4,8,4,2,1];dur=.12;rates=np.concatenate([np.full(round(host*factor*dur),host*factor,dtype=float) for factor in sections]);dt=1/rates;t=np.cumsum(dt)-dt[0]
depth=np.where((t>=.1)&(t<.43),1.,np.where(t>=.67,.8,0.));rate=np.where((t>=.22)&(t<.57),5.,.5)
a,b=simulate(rates,depth,rate,.04,np.pi/2);slope=np.diff(a,axis=0)*rates[1:,None]/1000
assert np.max(abs(slope))<=.040000001 and np.min(1-slope)>=.959999999
# A constant-working-rate case cross-checks the independent Python loop against C++.
N=4096;fs=48000;D=np.r_[np.zeros(1000),np.ones(N-1000)];F=np.full(N,.5);py,_=simulate(np.full(N,fs,dtype=float),D,F,.04,np.pi/2);cpp,_=trajectory(D,F,fs,.04,np.pi/2)
error=float(np.max(abs(py-cpp)));assert error<1e-9,error
out=dict(host_rate=host,oversampling_sequence=sections,duration_per_section=dur,samples=len(t),cap=.04,max_abs_slope=float(np.max(abs(slope))),minimum_source_derivative=float(np.min(1-slope)),minimum_delay_ms=float(a.min()),maximum_delay_ms=float(a.max()),max_target_tracking_error_ms=float(np.max(abs(a-b))),python_cpp_max_difference_ms=error,scope='Offline variable clock control sequence; no actual oversampling filters, crossfade, ring-resampling or host latency are modeled.')
(R/'slew-rate-transition.json').write_text(json.dumps(out,indent=2)+'\n')
idx=np.arange(0,len(t),48);np.savez_compressed(R/'slew-rate-transition-witness.npz',t=t[idx],working_rate=rates[idx],depth=depth[idx],rate=rate[idx],actual=a[idx],target=b[idx]);print(json.dumps(out,indent=2))
