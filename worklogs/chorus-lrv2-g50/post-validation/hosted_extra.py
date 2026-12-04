#!/usr/bin/env python3
"""Actual Linux VST3 versus guarded model and the retained Rec_C/D captures."""
import argparse
import csv
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
R = Path('/workspace/scratch/anamorph-lrv2-g50/worklogs/chorus-lrv2-g50')
sys.path.insert(0, str(R))
from hosted_validation import get, plugin, render, resolved_rate
from hosted_safety import decode
from analyze_captures import capture_origin, first_nonzero, db
from guarded_control import guarded

p = argparse.ArgumentParser()
p.add_argument('--bundle', type=Path, required=True)
p.add_argument('--rec-c', type=Path, required=True)
p.add_argument('--rec-d', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--captures', nargs='*')
p.add_argument('--requested-depth-model', action='store_true',
               help='use requested Depth for the model, as in hosted-extra.csv')
args = p.parse_args()
cases = [
 ('M02','M01',44100,.5,0,1,'static; public rate 0.5 Hz because zero unavailable'),
 ('M03','M01',44100,.5,.1,1,''),('M04','M01',44100,.5,.25,1,''),
 ('M05','M01',44100,.5,.5,1,''),('M06','M01',44100,.5,.75,1,''),
 ('M07','M01',44100,.5,1,1,''),('M08','M01',44100,1,.5,1,''),
 ('M09','M01',44100,5,.5,1,''),('M10','M01',44100,5,1,1,''),
 ('M11','M01',44100,.5,.5,.5,''),('M12','M01',44100,.5,.5,1,''),
 ('S04','S01',48000,5,.5,1,''),('S08','S05',96000,5,.5,1,'')]
rows=[]
with zipfile.ZipFile(args.rec_c) as c, zipfile.ZipFile(args.rec_d) as d:
 for tag, drytag, fs, rate, depth, mix, note in cases:
  if args.captures and tag not in args.captures:
   continue
  z=c if tag.startswith('M') else d
  dry=get(z,drytag); reference=get(z,tag)
  origin=capture_origin(first_nonzero(dry))
  actual_rate=resolved_rate(args.bundle,rate,depth,mix)
  inst=plugin(args.bundle,rate,depth,mix)
  state=decode(ET.fromstring(inst.raw_state[8:].rstrip(b'\0')).find('IComponent').text)
  match=re.search(rb'<PARAM id="chorusDepth" value="([^"]+)"',state)
  if not match: raise RuntimeError('missing physical Depth in state')
  actual_depth=float(match.group(1))
  model_depth=depth if args.requested_depth_model else actual_depth
  model, delay=guarded(dry,actual_rate,model_depth,mix,origin,.5,'separate_read_slew',fs)
  y,lat=render(args.bundle,dry[origin:],fs,rate,depth,mix)
  y=np.vstack((np.zeros((origin,2)),y))
  raw,_=render(args.bundle,dry,fs,rate,depth,mix)
  row={'capture':tag,'sample_rate':fs,'depth':depth,'amount':mix,'origin':origin,
       'resolved_rate':actual_rate,'resolved_depth':actual_depth,'latency':lat,
       'vs_guarded_model_db':db(y[:-1]-model[:-1],model[:-1]),
       'vs_reference_controlled_db':db(y[:-1]-reference[:-1],reference[:-1]),
       'vs_reference_unaligned_db':db(raw[:-1]-reference[:-1],reference[:-1]),
       'peak_abs_reference_residual':float(np.max(np.abs(y[:-1]-reference[:-1]))),
       'minimum_source_increment':float(np.min(1-np.diff(delay,axis=0))), 'note':note}
  rows.append(row); print(row,flush=True)
with args.output.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
