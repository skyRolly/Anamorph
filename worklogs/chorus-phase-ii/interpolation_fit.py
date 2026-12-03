#!/usr/bin/env python3
"""Fit generic interpolation families to captured normalized six/seven-sample kernels.
Model fits are observational and cannot identify proprietary signal processing.
"""
import csv,json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
R=Path(__file__).resolve().parent
rows=list(csv.DictReader((R/'reference-kernels.csv').open()))
def cubic(x,a=-.5):
    z=np.abs(x)
    return np.where(z<1,(a+2)*z**3-(a+3)*z**2+1,np.where(z<2,a*z**3-5*a*z**2+8*a*z-4*a,0.))
def lagrange(x):
    floor=np.floor(x).astype(int);u=x-floor
    out=np.zeros_like(x,dtype=float)
    for j in (-1,0,1,2):
        v=np.ones_like(x)
        for k in (-1,0,1,2):
            if k!=j:v*=((u-k)/(j-k))
        out+=np.where(floor+j==0,v,0.)
    return out
def interp(x,kind):
    if kind=='linear':return np.maximum(1-np.abs(x),0)
    if kind=='cubic':return cubic(x)
    if kind=='lagrange3':return lagrange(x)
    if kind=='lanczos3':return np.where(abs(x)<3,np.sinc(x)*np.sinc(x/3),0.)
def model(t,pos,scale,kind,smooth):
    y=interp(t-pos,kind)
    if smooth: y=.125*interp(t-pos-1,kind)+.75*y+.125*interp(t-pos+1,kind)
    return scale*y
out=[]
for name in ('L05','L06','L07','L08','L09'):
 for event in (1,2):
  for ch in (0,1):
   q=[r for r in rows if r['file']==name and int(r['event'])==event and int(r['channel'])==ch]
   if not q:continue
   k=np.array([int(r['offset_samples']) for r in q]);v=np.array([float(r['amplitude_normalized']) for r in q]);t=np.arange(k.min()-4,k.max()+5,dtype=float);actual=np.zeros(len(t));actual[(k-t[0]).astype(int)]=v
   centroid=float(np.dot(t,actual)/sum(actual))
   for kind in ('linear','cubic','lagrange3','lanczos3'):
    for smooth in (False,True):
     fit=least_squares(lambda p:model(t,p[0],p[1],kind,smooth)-actual,[centroid,actual.sum()],bounds=([centroid-1,.7],[centroid+1,1.3]),xtol=1e-12,ftol=1e-12,gtol=1e-12)
     res=model(t,*fit.x,kind,smooth)-actual
     out.append(dict(file=name,event=event,channel=ch,model=kind,smoothing3=smooth,position=float(fit.x[0]),gain=float(fit.x[1]),rms=float(np.sqrt(np.mean(res**2))),relative_l2=float(np.linalg.norm(res)/np.linalg.norm(actual))))
with (R/'kernel-model-fits.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
for kind in ('linear','cubic','lagrange3','lanczos3'):
 for s in (False,True):
  v=[r['relative_l2'] for r in out if r['model']==kind and r['smoothing3']==s]
  print(kind,'3tap',s,'relative L2 median/max',np.median(v),np.max(v))
