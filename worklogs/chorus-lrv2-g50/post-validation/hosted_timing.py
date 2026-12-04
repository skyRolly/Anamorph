#!/usr/bin/env python3
"""Informational host-level wall time, not a deadline/CPU safety proof."""
import argparse
import csv
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0, '/workspace/scratch/anamorph-lrv2-g50/worklogs/chorus-lrv2-g50')
from hosted_validation import plugin
from hosted_safety import with_os
from hosted_os_transitions import current

p=argparse.ArgumentParser()
p.add_argument('--ref8',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
rows=[]
for fs in (48000,192000):
 for factor,setting in ((1,1),(8,4)):
  for amount in (0.,.5):
   rng=np.random.default_rng(37079)
   audio=rng.uniform(-.2,.2,(2,2*fs)).astype(np.float32)
   for label,bundle in [('REF8',a.ref8),('LRV2',a.candidate)]:
    inst=plugin(bundle,.5,.5,amount);inst.raw_state=with_os(inst.raw_state,setting);time.sleep(.3)
    inst.process(audio[:,:4096],sample_rate=fs,buffer_size=128,reset=True)
    latency=int(inst.reported_latency_samples)
    if current(inst)!=setting or latency != (0 if factor==1 else 6): raise RuntimeError('OS state not settled')
    for repeat in range(3):
     start=time.perf_counter()
     out=inst.process(audio,sample_rate=fs,buffer_size=128,reset=False)
     elapsed=time.perf_counter()-start
     if not np.isfinite(out).all():raise RuntimeError('nonfinite')
     row={'candidate':label,'sample_rate':fs,'oversampling':factor,'amount':amount,'repeat':repeat,
          'audio_seconds':len(audio[0])/fs,'wall_seconds':elapsed,'wall_fraction_of_audio':elapsed/(len(audio[0])/fs)}
     rows.append(row);print(row,flush=True)
with a.output.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
