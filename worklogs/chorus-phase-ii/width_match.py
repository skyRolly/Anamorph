#!/usr/bin/env python3
"""Match modeled Side/Mid and overall K-weighted power via Amount & global trim.
Compare only these mathematical prototypes, never interpret Amount as equivalent.
"""
from pathlib import Path
import csv,zipfile
import numpy as np
from scipy.signal import sosfilt
from scipy.optimize import minimize_scalar
from prototypes import D,SR,render,stimuli
from models import K_WEIGHTING
from make_audition import wav
R=Path(__file__).resolve().parent;dest=R/'width-matched-files';source=stimuli();source.pop('noise',None)
source['stereo-ensemble']=source['stereo-pad']*.55+source['keys-pluck']*[.8,.33]+source['percussion']*[.35,.78]
t=np.arange(4*SR)/SR;source['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
designs={d['name']:d for d in D};names=['phase-180','triangle-phase180','dynamic-min3-max6','difference-hp100','combined-dyn3-6-p180-hp100'];rows=[]
def basis(y):return np.column_stack(((y[:,0]+y[:,1])/2,(y[:,0]-y[:,1])/2))
def coeff(v,e):
 a=sosfilt(K_WEIGHTING,basis(v),axis=0);b=sosfilt(K_WEIGHTING,basis(e),axis=0)
 return np.mean(a*a,axis=0),2*np.mean(a*b,axis=0),np.mean(b*b,axis=0)
def p(c,a):return c[0]+a*c[1]+a*a*c[2]
for name,x in source.items():
 z=np.vstack([np.zeros((SR//2,2)),x]);zero=z[SR//2:];base=render(designs['phase-90'],z,.5)[SR//2:];cbase=coeff(base,np.zeros_like(base));target=cbase[0][1]/max(cbase[0][0],1e-30);total=cbase[0].sum();outputs={'baseline-phase90':base};details=[]
 for name2 in names:
  effect=render(designs[name2],z,1.)[SR//2:]-zero;c=coeff(zero,effect)
  polynomial=[c[2][1]-target*c[2][0],c[1][1]-target*c[1][0],c[0][1]-target*c[0][0]]
  roots=np.roots(np.trim_zeros(polynomial,'f'));valid=[float(r.real) for r in roots if abs(r.imag)<1e-8 and 0<=r.real<=1]
  exact=bool(valid)
  if exact:a=min(valid,key=lambda q:abs(q-.5))
  else:
   fn=lambda v:abs(10*np.log10(max(p(c,v)[1],1e-30)/max(p(c,v)[0],1e-30)/target))
   res=minimize_scalar(fn,bounds=(0,1),method='bounded');a=float(res.x)
  pc=p(c,a);delta=10*np.log10(max(pc[1],1e-30)/max(pc[0],1e-30)/target);gain=np.sqrt(total/max(pc.sum(),1e-30));y=(zero+a*effect)*gain
  details.append(dict(source=name,candidate=name2,amount=a,matched=exact,side_mid_residual_db=delta,loudness_gain_db=20*np.log10(gain)))
  if exact:outputs[name2]=y
 peak=max(np.max(abs(y)) for y in outputs.values());head=min(1,.95/peak)
 for key,y in outputs.items():wav(dest/name/(key+'.wav'),y*head)
 for v in details:v['common_headroom_db']=20*np.log10(head);rows.append(v)
with (R/'width-match.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
dest.mkdir(parents=True,exist_ok=True)
(dest/'width-match.csv').write_bytes((R/'width-match.csv').read_bytes())
(dest/'README.txt').write_text('Offline models only, NOT hosted plugins. Each candidate Amount was solved per source to match model-phase-90 K-weighted Side/Mid, then global K-weighted level was matched. Gain and Amount alter the effect; compare both these files and the equal-parameter package. Cases that cannot match within Amount 0..1 are omitted. See width-match.csv. No perceptual equivalence is asserted.\n')
with zipfile.ZipFile(R/'Anamorph-Chorus-Phase-II-Width-Matched.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in sorted(dest.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(dest))
for row in rows:print(row['source'],row['candidate'],'A',round(row['amount'],3),'match',row['matched'],'residual dB',round(row['side_mid_residual_db'],3))
