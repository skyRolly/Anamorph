#!/usr/bin/env python3
"""Offline ideal-tone screening of dynamic and difference-filter hypotheses."""
from pathlib import Path
import csv,json,time
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent
FS=48000;FREQ=[20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300]
DESIGNS=[('control-8',False,90,0,0),('dyn90',True,90,0,0)]
DESIGNS += [(f'lf-o{o}-{f}',False,90,o,f) for o in (1,2) for f in (60,80,100,120,150,200)]
DESIGNS += [('comb90-o1-100',True,90,1,100),('comb180-o1-100',True,180,1,100)]
def metric(x,y,f):
 a,b=y.T;mi=(a+b)*.5;si=(a-b)*.5;im=(x[:,0]+x[:,1])*.5;iside=(x[:,0]-x[:,1])*.5
 rms=lambda v:float(np.sqrt(np.mean(v*v)))
 db=lambda q:float(20*np.log10(max(q,1e-14)))
 env=np.abs(signal.hilbert(np.stack([a,b,mi]),axis=1))[:,FS//5:-FS//5]
 envin=np.abs(signal.hilbert(np.stack([x[:,0],x[:,1],im]),axis=1))[:,FS//5:-FS//5]
 F=np.fft.rfft(y,axis=0);k=round(f*4);E=abs(F[:,0])**2;idx=np.arange(max(k-20,0),min(k+21,len(E)));sb=max(E[idx].sum()-E[k],0)
 return dict(left_db=db(rms(a)/rms(x[:,0])),right_db=db(rms(b)/rms(x[:,1])),stereo_power_db=db(np.sqrt((rms(a)**2+rms(b)**2)/(rms(x[:,0])**2+rms(x[:,1])**2))),mono_db=db(rms(mi)/max(rms(im),1e-14)),side_vs_input_db=db(rms(si)/max(rms(iside),1e-14)) if rms(iside)>1e-10 else '',side_mid_db=db(rms(si)/max(rms(mi),1e-14)),min_left_env_db=db(float(np.min(env[0]/np.maximum(envin[0],1e-12)))),min_right_env_db=db(float(np.min(env[1]/np.maximum(envin[1],1e-12)))),min_mono_env_db=db(float(np.min(env[2]/np.maximum(envin[2],1e-12)))),correlation=float(np.corrcoef(a,b)[0,1]),fundamental_l_db=db(2*abs(F[k,0])/len(a)/.2),sidebands_l_vs_fundamental_db=db(np.sqrt(sb)/max(abs(F[k,0]),1e-14)))

def main():
 n=np.arange(5*FS,dtype=float);ph=2*np.pi*.5*n/FS;rows=[];start=time.perf_counter()
 for name,dyn,phase,order,cut in DESIGNS:
  options=[(.5,.5,FREQ)]
  if name in ('control-8','dyn90','lf-o1-100','comb90-o1-100','comb180-o1-100'):
   options += [(amount,depth,(20,30,60,100,200,300)) for amount in (.25,.5,.75,1.) for depth in (0.,.5,1.) if (amount,depth)!=(.5,.5)]
  sos=signal.butter(order,cut,'highpass',fs=FS,output='sos') if order else None
  for amount,depth,frequencies in options:
   excursion=6*depth if dyn else 1+5*depth;centre=3+excursion if dyn else 8
   dl=(centre+excursion*np.sin(ph))/1000;dr=(centre+excursion*(-np.sin(ph) if phase==180 else np.cos(ph)))/1000
   for f in frequencies:
    omega=2*np.pi*f;left=.2*np.sin(omega*n/FS)
    for source in ('mono','stereo'):
     inputRight=left if source=='mono' else .15*np.sin(omega*n/FS+np.pi/2)
     wetLeft=.2*np.sin(omega*(n/FS-dl));wetRight=(.2*np.sin(omega*(n/FS-dr)) if source=='mono' else .15*np.sin(omega*(n/FS-dr)+np.pi/2))
     x=np.column_stack((left,inputRight));wet=np.column_stack((wetLeft,wetRight))
     y=(1-amount)*x+amount*wet if order==0 else x+amount*signal.sosfilt(sos,wet-x,axis=0)
     rows.append(dict(design=name,source=source,amount=amount,depth=depth,rate_hz=.5,frequency_hz=f,**metric(x[FS:],y[FS:],f)))
  print('completed',name,flush=True)
 with (R/'filter-grid.csv').open('w',newline='') as g:
  w=csv.DictWriter(g,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 (R/'filter-grid-provenance.json').write_text(json.dumps(dict(method='offline ideal continuously delayed sine, 1 second warmup, 4 second analysis',fs=FS,rate_hz=.5,frequency_hz=FREQ,designs=DESIGNS,stereo_source='L=.2*sin(wt), R=.15*cos(wt)',rows=len(rows),elapsed_seconds=time.perf_counter()-start,warning='Offline control; no plugin graph, resampler, automation or subjective validation.'),indent=2)+'\n')
 print('rows',len(rows),'seconds',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
