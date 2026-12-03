#!/usr/bin/env python3
"""Offline impulse timing screens; no plugin implementation is changed."""
from pathlib import Path
import csv,sys
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'chorus-temporal-fusion'))
from models import read_at
from clock_reference import clock
FS=48000
DESIGNS=[('control-8',False,False,0),('dyn90',True,False,0),('lf90-hp100',False,False,100),('comb90-hp100',True,False,100),('comb180-hp100',True,True,100)]

def render(name,dynamic,phase180,cut,x,amount,depth):
 n=np.arange(len(x));s,c=clock(len(x),FS,.5,128)
 excursion=6*depth if dynamic else 1+5*depth;centre=3+excursion if dynamic else 8
 delays=np.column_stack((centre+excursion*s,centre+excursion*(-s if phase180 else c)))
 if dynamic and np.max(abs(np.diff(delays,axis=0)))*FS/1000>.04:raise AssertionError('steady .5 Hz trajectory would activate the model cap')
 wet=np.column_stack([read_at(x[:,ch],n-delays[:,ch]*FS/1000) for ch in (0,1)])
 if not cut:return (1-amount)*x+amount*wet,wet
 return x+amount*signal.sosfilt(signal.butter(1,cut,'highpass',fs=FS,output='sos'),wet-x,axis=0),wet

def main():
 x=np.zeros((round(2.4*FS),2));pos=np.round((.27+np.arange(16)*.125)*FS).astype(int);x[pos]=.25
 idx=np.arange(-48,round(.035*FS));tt=idx*1000/FS;rows=[]
 for name,dyn,phase,cut in DESIGNS:
  for amount in (.25,.5,.75,1.):
   for depth in (0.,.5,1.):
    y,wet=render(name,dyn,phase,cut,x,amount,depth)
    for j,k in enumerate(pos):
     w=y[k+idx];power=np.sum(w*w,axis=1);total=np.sum(power);mu=np.sum(power*tt)/total
     wwet=wet[k+idx];wetmask=(tt>=1)&(tt<=30);wettime=tt[wetmask]
     peaks=wettime[np.argmax(abs(wwet[wetmask]),axis=0)]
     row=dict(design=name,amount=amount,depth=depth,phase_index=j,energy_spread_ms=float(np.sqrt(np.sum(power*(tt-mu)**2)/total)),direct_l=float(w[48,0]),direct_r=float(w[48,1]),wet_peak_l_ms=float(peaks[0]),wet_peak_r_ms=float(peaks[1]),wet_lr_difference_ms=float(abs(peaks[0]-peaks[1])))
     for ms in (2,4,6,8,12):row[f'energy_after_{ms}ms_pct']=float(100*power[tt>=ms].sum()/total)
     rows.append(row)
  print('completed',name,flush=True)
 with (R/'impulse-models.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
