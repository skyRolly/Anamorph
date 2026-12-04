#!/usr/bin/env python3
"""Compare immediate versus settled VST3 OS-state restores with same stimulus."""
from pathlib import Path
import time
import numpy as np
import pedalboard
scope={'__file__': str(Path(__file__).with_name('host_latency.py'))}
exec(Path(scope['__file__']).read_text().split('rows = []')[0],scope)
x=np.random.default_rng(1234).normal(0,.1,(2,48000)).astype(np.float32)
for trial in range(5):
 out=[]
 for combo,wait in ((1,0.),(3,0.),(3,.5)):
  p=pedalboard.load_plugin(str(scope['ROOT']/'ref8'/'Anamorph.vst3'))
  p.widen_algorithm='Chorus';p.parameters['amount'].raw_value=.5
  p.raw_state=scope['with_os'](p.raw_state,combo)
  if wait:time.sleep(wait)
  y=p.process(x,sample_rate=48000,buffer_size=128,reset=False)
  out.append((y,int(p.reported_latency_samples)))
 print('trial',trial,'latencies',[v[1] for v in out],
       'max immediate-off',float(np.max(abs(out[1][0]-out[0][0]))),
       'max settled-off',float(np.max(abs(out[2][0]-out[0][0]))),flush=True)
