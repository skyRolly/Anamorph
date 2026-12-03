#!/usr/bin/env python3
"""Render abrupt control-automation diagnostics through the actual VST3."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
import sys
import numpy as np

R=Path(__file__).resolve().parent
sys.path[:0]=[str(R),str(R.parent/'chorus-temporal-fusion')]
from hosted_validation import plugin
from hosted_audition import wav
from models import stimuli,SR

def raw_rate(hz):return ((hz-.05)/4.95)**.4

def main():
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 a.output.mkdir(parents=True,exist_ok=True)
 clips=stimuli();t=np.arange(4*SR)/SR
 clips['997Hz-sine']=np.repeat((.12*np.sin(2*np.pi*997*t))[:,None],2,axis=1)
 clips['bass']=np.repeat((.12*np.sin(2*np.pi*55*t))[:,None],2,axis=1)
 schedule=[(.5,0.,.5),(.5,1.,.5),(.5,0.,.5),(.5,.5,.05),(.5,.5,5.),(0.,1.,5.),(1.,1.,5.),(.25,0.,.05)]
 rows=[]
 for name in ('997Hz-sine','voice-like','keys-pluck','stereo-pad','bass'):
  source=np.tile(clips[name],(2,1)).astype(np.float32);plug=plugin(a.candidate,.5,.5,.5);segments=[]
  nsegment=len(source)//len(schedule)
  for i,(amount,depth,rate) in enumerate(schedule):
   plug.parameters['amount'].raw_value=amount;plug.parameters['chorus_depth'].raw_value=depth;plug.parameters['chorus_rate'].raw_value=raw_rate(rate)
   a0=i*nsegment;b0=(i+1)*nsegment if i+1<len(schedule) else len(source)
   y=plug.process(np.ascontiguousarray(source[a0:b0].T),sample_rate=SR,buffer_size=128,reset=(i==0)).T.astype(float)
   if not np.isfinite(y).all():raise ValueError((name,i,'nonfinite'))
   segments.append(y);rows.append(dict(source=name,segment=i,start_sample=a0,amount=amount,depth=depth,rate_hz=rate,
      peak=float(np.max(abs(y))),max_sample_step=float(np.max(abs(np.diff(y,axis=0))))))
  out=np.concatenate(segments);trim=min(1.,.9/max(np.max(abs(out)),1e-30));wav(a.output/(name+'.wav'),out*trim,SR)
 with (a.output/'automation-manifest.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 (a.output/'README.txt').write_text('NONSHIPPING VST3 diagnostic, OS Off, 48 kHz; synthetic signals.\n'
  'Each one-second segment changes controls as listed in automation-manifest.csv.\n'
  'Includes Depth zero/full, Rate extremes, simultaneous changes and Amount re-entry.\n'
  'Large measured pitch movement is possible; this is not Level 5 acceptance.\n')
 binary=a.candidate/'Contents/x86_64-linux/Anamorph.so'
 (a.output/'provenance.json').write_text(json.dumps({'candidate_commit':None,
   'checkout_revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
   'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'host':'Pedalboard Linux VST3; OS Off'},indent=2)+'\n')
 print('rendered',len(clips),'stimuli; 5 automation files')
if __name__=='__main__':main()
