#!/usr/bin/env python3
"""Same-toolchain VST3 bitwise comparisons of unaffected algorithms by OS."""
import csv, hashlib, time
from pathlib import Path
import numpy as np
import pedalboard
scope={'__file__': str(Path(__file__).with_name('host_latency.py'))}
exec(Path(scope['__file__']).read_text().split('rows = []')[0],scope)
x=np.random.default_rng(6101).normal(0,.1,(2,16384)).astype(np.float32)
cases=[('Haas',None),('Velvet Noise',None)]+[('Dimensional',s) for s in ('Subtle','Classic','Wide','Lush')]
rows=[]
for combo in (1,2,3,4):
 for algorithm,style in cases:
  digests=[]
  for candidate in ('ref8','short4','side8','side4'):
   p=pedalboard.load_plugin(str(scope['ROOT']/candidate/'Anamorph.vst3'))
   p.widen_algorithm=algorithm;p.parameters['amount'].raw_value=.75
   p.parameters['multiband_enable'].raw_value=0.
   if style:p.dimensional_style=style
   p.raw_state=scope['with_os'](p.raw_state,combo);time.sleep(.5)
   y=p.process(x,sample_rate=48000,buffer_size=128,reset=True)
   latency=int(p.reported_latency_samples)
   assert latency == (0,4,6,6)[combo-1], (candidate,algorithm,combo,latency)
   assert np.isfinite(y).all()
   digest=hashlib.sha256(np.asarray(y,dtype='<f4').tobytes()).hexdigest();digests.append(digest)
   rows.append(dict(candidate=candidate,algorithm=algorithm,style=style or '',os_combo=combo,latency=latency,sha256=digest))
  assert len(set(digests))==1,(algorithm,style,combo,digests)
  print('identical',algorithm,style or '', 'OS',combo,flush=True)
out=Path(__file__).with_name('host-unaffected-os.csv')
with out.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
print('all',len(rows),'outputs agree within each case',flush=True)
