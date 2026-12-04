#!/usr/bin/env python3
"""Plot measured 48/96 kHz trajectories and bass response."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from chorus_reference_v12 import Config,trajectories

root=Path(__file__).resolve().parent
raw=list(csv.DictReader((root/'rec-d-centroids.csv').open()))
info=json.loads((root/'rec-d-verification.json').read_text())
fig,axes=plt.subplots(2,2,figsize=(13,7),layout='constrained',sharex='col')
for col,(tag,fs,dry) in enumerate((('S03',48000,'S01'),('S07',96000,'S05'))):
    origin=info[dry]['origin'];d=trajectories(24*fs,.5,.5,origin,Config(sample_rate=fs))
    idx=np.arange(origin,24*fs,max(1,fs//300))
    for ch,color in ((0,'tab:blue'),(1,'tab:orange')):
        rows=[r for r in raw if r['file']==tag and int(r['channel'])==ch and r['complete']=='True']
        times=np.array([int(r['input_sample'])+float(r['reference_centroid']) for r in rows])
        vals=np.array([float(r['reference_centroid']) for r in rows]);errors=np.array([float(r['error']) for r in rows])
        axes[0,col].plot((idx-origin)/fs,d[idx,ch]*1000/fs,color=color,lw=.7)
        axes[0,col].scatter((times-origin)/fs,vals*1000/fs,s=7,color=color,label=f'Channel {ch}: recorded')
        axes[1,col].scatter((times-origin)/fs,errors,s=7,color=color)
    axes[0,col].set_title(f'{tag}: {fs/1000:g} kHz, 0.5 Hz / 50%')
    axes[0,col].set_ylabel('Delay (ms)');axes[0,col].legend(fontsize=8)
    axes[1,col].set_ylabel('Kernel centroid error (samples)')
    axes[1,col].axhline(0,color='.5',lw=.5);axes[1,col].set_xlabel('Output time since assumed origin (s)')
fig.savefig(root/'rec-d-delay-trajectories.png',dpi=150)

bass=list(csv.DictReader((root/'rec-d-bass.csv').open()))
f=np.array([float(r['frequency_hz']) for r in bass])
fig,ax=plt.subplots(figsize=(9,4.5),layout='constrained')
for key,label in (('stereo_rms_db','Stereo RMS'),('mono_rms_db','Mono RMS')):
    ax.semilogx(f,[float(r[key]) for r in bass],marker='o',label=label)
ax.axhline(0,color='.6',lw=.7);ax.set_xticks(f,labels=[str(int(x)) for x in f],rotation=45)
ax.set_ylabel('V08 relative to V07 (dB)');ax.set_xlabel('Tone frequency (Hz)')
ax.set_title('External reference bass: 0.5 Hz / 50% Intensity / 50% Mix')
ax.legend();ax.grid(alpha=.2)
fig.savefig(root/'reference-bass-response.png',dpi=150)
print('generated trajectory and bass plots')
