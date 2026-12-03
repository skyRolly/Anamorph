#!/usr/bin/env python3
"""Trace asynchronous host state restore and latency updates, not a PDC proof."""
import argparse,csv,re,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
from hosted_validation import plugin
from hosted_safety import with_os,decode

def current(p):
 text=ET.fromstring(p.raw_state[8:].rstrip(b'\0')).find('IComponent').text
 inner=decode(text);m=re.search(rb'<ANAMORPH_INTERNAL[^>]*int_oversample="([0-9]+)"',inner)
 return int(m.group(1)) if m else -1

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--ref8',type=Path,required=True);a=ap.parse_args();rows=[]
 for name,bundle in [('ref8',a.ref8),('lrv2',a.candidate)]:
  p=plugin(bundle,.5,.5,.5);n=0
  p.process(np.zeros((2,4096),dtype=np.float32),sample_rate=48000,buffer_size=128,reset=True)
  for requested in (1,2,3,4,1):
   p.raw_state=with_os(p.raw_state,requested);time.sleep(.5)
   before=current(p);lat0=int(p.reported_latency_samples);seen=[];peaks=[]
   for i in range(120):
    t=(n+np.arange(128))/48000;n+=128;x=np.stack((.1*np.sin(2*np.pi*220*t),.08*np.sin(2*np.pi*337*t+.3))).astype(np.float32)
    y=p.process(x,sample_rate=48000,buffer_size=128,reset=False)
    if not np.isfinite(y).all():raise RuntimeError((name,requested,i))
    seen.append(int(p.reported_latency_samples));peaks.append(float(np.max(np.abs(y))))
    time.sleep(.002)
   after=current(p);expected=(0,4,6,6)[requested-1]
   change=next((i for i,v in enumerate(seen) if v==expected),None)
   rows.append(dict(candidate=name,requested=requested,state_before=before,state_after=after,latency_before=lat0,
     first_expected_block=change if change is not None else '',latency_last=seen[-1],expected=expected,peak=max(peaks)))
   print(rows[-1],flush=True)
 with (R/'hosted-os-transitions.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
