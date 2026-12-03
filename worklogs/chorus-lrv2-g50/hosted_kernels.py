#!/usr/bin/env python3
"""Signed actual-VST3 vs external reference kernels at two project rates; controlled origin."""
import argparse,csv,gzip,sys,zipfile
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent;sys.path[:0]=[str(R),str(R.parent/'chorus-reference-v2')]
from hosted_validation import render,get
from analyze_captures import capture_origin,first_nonzero

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True);ap.add_argument('--rec-d',type=Path,required=True);a=ap.parse_args();rows=[];summary=[]
 with zipfile.ZipFile(a.rec_d) as z:
  for name,dryname,fs in [('S03','S01',48000),('S07','S05',96000)]:
   dry=get(z,dryname);ref=get(z,name);origin=capture_origin(first_nonzero(dry));events=np.flatnonzero(dry[:,0]!=0)
   y,lat=render(a.bundle,dry[origin:],fs,.5,.5,1.);y=np.vstack((np.zeros((origin,2)),y))
   for ei,n in enumerate(events):
    if n+int(fs*.03)>=len(dry):continue
    for ch in (0,1):
     amp=dry[n,ch];nwin=int(fs*.03);q=y[n:n+nwin,ch]/amp;r=ref[n:n+nwin,ch]/amp
     active=np.flatnonzero((np.abs(q)>1e-7)|(np.abs(r)>1e-7))
     if not len(active):continue
     for offset in active:
      rows.append(dict(capture=name,event=ei,channel=ch,offset=int(offset),plugin=float(q[offset]),reference=float(r[offset])))
     idx=np.arange(nwin);denq=np.sum(q);denr=np.sum(r)
     if abs(denq)>1e-8 and abs(denr)>1e-8:
      summary.append(dict(capture=name,event=ei,channel=ch,plugin_centroid=float(np.sum(idx*q)/denq),reference_centroid=float(np.sum(idx*r)/denr),
         relative_kernel_l2=float(np.linalg.norm(q-r)/np.linalg.norm(r))))
 with gzip.open(R/'hosted-signed-kernels.csv.gz','wt',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 with (R/'hosted-kernel-summary.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n');w.writeheader();w.writerows(summary)
 print('retained',len(rows),'signed coefficients and',len(summary),'kernel comparisons')
if __name__=='__main__':main()
