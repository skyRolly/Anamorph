#!/usr/bin/env python3
"""Fit two generic complementary-wave timing hypotheses to sparse impulse centroids."""
from pathlib import Path
import csv,json
import numpy as np
from scipy.optimize import brentq,least_squares
R=Path(__file__).resolve().parent;SR=44100
settings={'L05':(.5,.25),'L06':(.5,.5),'L07':(.5,1),'L08':(1,.5),'L09':(5,.5)}
raw=list(csv.DictReader((R/'reference-arrivals.csv').open()))
# Two distinct LFO phases at .5 Hz and approximately one at integer Hz; repeated pulses are NOT independent.
data=[r for r in raw if r['file'] in settings and int(r['event']) in (1,2) and r['complete']=='True' and r['centroid_samples']]
def pred(row,kind,origin,scale):
 inp=int(row['input_sample']);ch=int(row['channel']);rate,I=settings[row['file']]
 def fn(t):
  p=((t-origin)*rate/SR)%1
  a=(1-abs(2*p-1)) if kind=='triangle' else .5*(1-np.cos(2*np.pi*p))
  if ch:a=1-a
  return t-(102+scale*I*a)-inp
 return brentq(fn,inp,inp+2000)-inp
out=[];fitinfo={}
for kind in ('triangle','sine'):
 train=[r for r in data if r['file']!='L09'];test=[r for r in data if r['file']=='L09']
 def errs(p,subset):return np.array([pred(r,kind,*p)-float(r['centroid_samples']) for r in subset])
 fit=least_squares(lambda p:errs(p,train),[1000,1000],bounds=([-20000,500],[20000,1500]),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=500)
 fitinfo[kind]=dict(origin_samples=float(fit.x[0]),excursion_scale_samples=float(fit.x[1]),train_rms_samples=float(np.sqrt(np.mean(errs(fit.x,train)**2))),heldout_l09_rms_samples=float(np.sqrt(np.mean(errs(fit.x,test)**2))))
 for r in data:out.append(dict(model=kind,file=r['file'],event=r['event'],channel=r['channel'],observed_samples=float(r['centroid_samples']),predicted_samples=pred(r,kind,*fit.x),residual_samples=float(pred(r,kind,*fit.x)-float(r['centroid_samples']))))
 print(kind,fitinfo[kind])
with (R/'reference-waveform-models.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
(R/'reference-waveform-fit.json').write_text(json.dumps(fitinfo,indent=2)+'\n')
