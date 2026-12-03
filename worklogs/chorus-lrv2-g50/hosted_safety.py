#!/usr/bin/env python3
"""Single-host experimental VST3 automation/OS smoke; not a complete pre-install gate."""
import argparse
import csv
from pathlib import Path
import re
import sys
import time
import xml.etree.ElementTree as ET
import numpy as np
import pedalboard

R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from hosted_validation import plugin
from hosted_automation import raw_rate
TABLE='.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+'

def decode(text):
 count,s=text.split('.',1);out=bytearray(int(count))
 for i,c in enumerate(s):
  v=TABLE.index(c);idx,shift=divmod(i*6,8)
  if idx<len(out):out[idx]|=(v<<shift)&255
  if idx+1<len(out) and shift>2:out[idx+1]|=v>>(8-shift)
 return bytes(out)

def encode(data):
 chars=[]
 for bit in range(0,len(data)*8,6):
  i,shift=divmod(bit,8);v=data[i]>>shift
  if shift>2 and i+1<len(data):v|=data[i+1]<<(8-shift)
  chars.append(TABLE[v&63])
 return str(len(data))+'.'+''.join(chars)

def with_os(state,combo):
 text=ET.fromstring(state[8:].rstrip(b'\0')).find('IComponent').text
 data=decode(text);assert encode(data)==text
 matches=list(re.finditer(rb'int_oversample="[1-4]"',data));assert len(matches)==1
 match=matches[0];new=data[:match.start()]+f'int_oversample="{combo}"'.encode()+data[match.end():]
 return state.replace(text.encode(),encode(new).encode(),1)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);a=ap.parse_args();rows=[]
 for fs in (44100,48000,96000,192000):
  for combo in (1,2,3,4):
   p=plugin(a.candidate,.5,.5,.5);p.raw_state=with_os(p.raw_state,combo);time.sleep(.3)
   blocks=[]
   for b in range(150):
    if b in (0,30,60,90,120):
     amount,depth,rate={0:(.5,.5,.5),30:(1.,1.,5.),60:(0.,0.,.05),90:(.75,1.,.05),120:(.25,0.,5.)}[b]
     p.parameters['amount'].raw_value=amount;p.parameters['chorus_depth'].raw_value=depth;p.parameters['chorus_rate'].raw_value=raw_rate(rate)
    t=(b*128+np.arange(128))/fs
    x=np.stack((.1*np.sin(2*np.pi*220*t),.08*np.sin(2*np.pi*337*t+.3))).astype(np.float32)
    y=p.process(x,sample_rate=fs,buffer_size=128,reset=(b==0))
    if not np.isfinite(y).all():raise RuntimeError((fs,combo,b,'nonfinite'))
    blocks.append(y)
   y=np.concatenate(blocks,axis=1);latency=int(p.reported_latency_samples)
   if latency!=(0,4,6,6)[combo-1]:raise RuntimeError((fs,combo,'unexpected latency',latency))
   rows.append(dict(sample_rate=fs,os_combo=combo,latency=latency,peak=float(np.max(abs(y))),max_step=float(np.max(abs(np.diff(y,axis=1))))))
   print('automation',fs,combo,'latency',latency,flush=True)
 with (R/'hosted-safety.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 switching=[]
 p=plugin(a.candidate,.5,.5,.5);counter=0;previous=None
 for combo,algorithm in [(1,'Chorus'),(2,'Chorus'),(3,'Chorus'),(4,'Chorus'),
                         (1,'Chorus'),(1,'Haas'),(1,'Velvet Noise'),(1,'Dimensional'),(1,'Chorus')]:
  p.raw_state=with_os(p.raw_state,combo);p.widen_algorithm=algorithm;time.sleep(.3)
  t=(counter+np.arange(4096))/48000.;counter+=4096
  x=np.stack((.1*np.sin(2*np.pi*220*t),.08*np.sin(2*np.pi*337*t+.3))).astype(np.float32)
  y=p.process(x,sample_rate=48000,buffer_size=128,reset=(previous is None))
  if not np.isfinite(y).all():raise RuntimeError(('transition nonfinite',combo,algorithm))
  boundary=float(np.max(np.abs(y[:,0]-previous))) if previous is not None else 0.
  previous=y[:,-1].copy();latency=int(p.reported_latency_samples)
  switching.append(dict(os_combo=combo,algorithm=algorithm,latency=latency,
                        boundary_step=boundary,peak=float(np.max(np.abs(y)))))
 with (R/'hosted-switching.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(switching[0]),lineterminator='\n');w.writeheader();w.writerows(switching)
 print('finite in',len(rows),'hosted cases and',len(switching),'switching segments; not a complete automation, realtime or platform gate')
if __name__=='__main__':main()
