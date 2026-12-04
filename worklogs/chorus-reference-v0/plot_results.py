#!/usr/bin/env python3
"""Plot three unaligned example impulse kernels from the recorded comparison."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'all-models-signed-coefficients.csv').open()))
cases=[('L06',1,0,'0.5 Hz, steady response'),
       ('L06',0,1,'0.5 Hz, initial response'),
       ('L09',1,0,'5 Hz, steady response')]
fig,axes=plt.subplots(3,1,figsize=(10,8),layout='constrained')
for ax,(tag,event,channel,title) in zip(axes,cases):
    subset=[r for r in rows if r['file']==tag and int(r['event'])==event and int(r['channel'])==channel]
    indexes=np.array([int(r['offset_samples']) for r in subset]);lo=indexes.min()-3;hi=indexes.max()+3
    x=np.arange(lo,hi+1);reference=np.zeros(len(x));model=np.zeros(len(x))
    for r in subset:
        i=int(r['offset_samples'])-lo;reference[i]=float(r['reference']);model[i]=float(r['model'])
    ax.plot(x,reference,'o-',ms=3,lw=1.2,label='external reference recording')
    ax.plot(x,model,'x--',ms=3,lw=1.1,label='V0 model')
    ax.axhline(0,color='0.75',lw=.6)
    ax.set_title(f'{title} — {tag}, event {event}, channel {channel}')
    ax.set_ylabel('Signed amplitude / input')
    ax.legend(loc='upper right',fontsize=8)
axes[-1].set_xlabel('Output sample offset from input impulse (44.1 kHz)')
fig.savefig(root/'v0-kernel-examples.png',dpi=150)
print(root/'v0-kernel-examples.png')
