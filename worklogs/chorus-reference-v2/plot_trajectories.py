#!/usr/bin/env python3
"""Plot time-varying sampled arrivals against V1's full delay trajectory."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from chorus_reference_v12 import Config,trajectories

root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'rec-c-v1-centroids.csv').open()))
fig,axes=plt.subplots(2,2,figsize=(13,7),layout='constrained',sharex='col')
fs=44100;origin=90112;length=1058400
for column,(tag,rate) in enumerate((('M05',.5),('M09',5.))):
    delays=trajectories(length,rate,.5,origin,Config(model='V1'))
    idx=np.arange(origin,length,150)
    for ch,color in ((0,'tab:blue'),(1,'tab:orange')):
        subset=[r for r in rows if r['file']==tag and int(r['channel'])==ch and r['complete']=='True']
        out_time=np.array([int(r['input_sample'])+float(r['reference_centroid']) for r in subset]);
        ts=(out_time-origin)/fs
        measured=np.array([float(r['reference_centroid']) for r in subset]);err=np.array([float(r['error']) for r in subset])
        axes[0,column].plot((idx-origin)/fs,delays[idx,ch]*1000/fs,color=color,lw=.7,alpha=.75)
        axes[0,column].scatter(ts,measured*1000/fs,s=7,color=color,label=f'Channel {ch}: measured')
        axes[1,column].scatter(ts,err,s=8,color=color)
    axes[0,column].set_title(f'{tag}: {rate:g} Hz, 50% Intensity')
    axes[0,column].set_ylabel('Delay (ms)');axes[0,column].legend(fontsize=8)
    axes[1,column].set_ylabel('Centroid error (samples)');axes[1,column].set_xlabel('Output time since assumed origin (s)')
    axes[1,column].axhline(0,color='0.5',lw=.5)
fig.savefig(root/'rec-c-delay-trajectories.png',dpi=150)
print(root/'rec-c-delay-trajectories.png')
