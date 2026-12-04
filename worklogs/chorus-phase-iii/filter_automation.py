#!/usr/bin/env python3
"""Unmodified 8 ms VST3 wet capture + external offline difference-filter controls."""
from pathlib import Path
import csv,hashlib,json,sys
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'chorus-phase-ii'))
from host_bass import BUNDLES,open_plugin,FS,BLOCK
n=np.arange(6*FS);t=n/FS
x=np.column_stack((.14*np.sin(2*np.pi*55*t)+.045*np.sin(2*np.pi*29*t),.11*np.cos(2*np.pi*55*t)+.035*np.sin(2*np.pi*29*t+.4)))
for time in (1.1,1.8,2.7,3.6,4.4,5.1):
 hit=(t>=time);a=t[hit]-time;x[hit,0]+=.12*np.exp(-60*a)*np.sin(2*np.pi*112*a);x[hit,1]+=.09*np.exp(-60*a)*np.sin(2*np.pi*112*a+.15)
p=open_plugin(BUNDLES['8'],1.,.5)
wet=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float)
x=x.astype(np.float32).astype(float);diff=wet-x
sos=signal.butter(1,100,'highpass',fs=FS,output='sos')
target=np.zeros(len(x));target[round(1.25*FS):round(2.5*FS)]=.7;target[round(4.3*FS):]=.7
alpha=1/(.01*FS);amount=signal.lfilter([alpha],[1,-(1-alpha)],target)
# Explicit exact zero after a completed glide, to test zero identity in the algebra.
amount[round(4.0*FS):round(4.3*FS)]=0.
warm=signal.sosfilt(sos,diff,axis=0)
internal=np.where(amount[:,None]==0,x,x+amount[:,None]*warm)
external=x+signal.sosfilt(sos,amount[:,None]*diff,axis=0)
zero=np.arange(round(4.0*FS),round(4.3*FS));assert np.array_equal(internal[zero].view(np.uint64),x[zero].view(np.uint64))
start=round(4.3*FS);cold=signal.sosfilt(sos,diff[start:],axis=0);rewarm=x[start:]+amount[start:,None]*cold
end=start+round(.1*FS);up=round(1.25*FS);sl=slice(up,up+round(.1*FS))
rms=lambda y:float(np.sqrt(np.mean(y*y)))
# Demonstrate a generic recursive-state NaN witness, not a production defect.
probe=diff[:FS].copy();probe[100,0]=np.nan;bad=signal.sosfilt(sos,probe,axis=0);assert np.isnan(bad[-1,0]) and np.isfinite(bad[-1,1])
result=dict(host='Pedalboard 0.9.22, 8 ms unmodified VST3 at Amount=100%',method='Both filters external; host delivers wet, an offline envelope is applied before or after identical high-pass filters.',cutoff_hz=100,order=1,fs=FS,amount_smoother='double precision one-pole 10 ms, then explicit exact-zero segment',zero_samples=int(len(zero)),zero_identity_bit_exact=True,internal_vs_external_first100ms_rms=rms(internal[sl]-external[sl]),internal_vs_external_first100ms_peak=float(np.max(abs(internal[sl]-external[sl]))),warm_vs_cold_reengage_first100ms_rms=rms(internal[start:end]-rewarm[:end-start]),warm_vs_cold_reengage_first100ms_peak=float(np.max(abs(internal[start:end]-rewarm[:end-start]))),nan_propagation_control='NaN in one generic IIR input poisoned that output state; other channel remained finite. This is not an Anamorph defect.',limitations='No internal filter, plugin automation, oversampling, resets or audio-thread constraints were implemented or validated.')
(R/'filter-automation.json').write_text(json.dumps(result,indent=2)+'\n')
idx=np.arange(0,len(x),24);np.savez_compressed(R/'filter-automation-witness.npz',time=idx/FS,dry=x[idx],wet=wet[idx],amount=amount[idx],internal_offline=internal[idx],external_offline=external[idx]);print(json.dumps(result,indent=2))
