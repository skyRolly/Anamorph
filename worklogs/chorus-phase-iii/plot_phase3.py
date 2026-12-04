#!/usr/bin/env python3
"""Generate publication-style diagnostic figures from Phase III measurements."""
from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
read=lambda n:list(csv.DictReader((R/n).open()))
h=read('host-stereo-bass.csv');ep=read('host-filter-endpoints.csv');imp=read('impulse-models.csv');z=np.load(R/'slew-witnesses.npz')
fig,axs=plt.subplots(2,2,figsize=(13.5,9),constrained_layout=True)
ax=axs[0,0]
for name,label in [('host-8ms','8 ms VST3'),('host-8ms-wet-plus-offline-difference-hp100','8 ms wet + offline HP100')]:
 q=sorted([x for x in h if x['path']==name and x['source']=='stereo'],key=lambda x:int(x['frequency_hz']));ax.plot([int(x['frequency_hz']) for x in q],[float(x['stereo_power_db']) for x in q],marker='o',label=label)
ax.axhline(0,color='black',linewidth=.6);ax.set(title='Stereo input: 50% Amount / 50% Depth',xscale='log',xlabel='Sine frequency (Hz)',ylabel='Stereo RMS power relative to input (dB)');ax.grid(True,alpha=.25);ax.legend(fontsize=8)
ax=axs[0,1]
for name,label in [('unmodified-host8-fullwet','8 ms VST3 full wet'),('unmodified-host8-wet-plus-offline-hp100','8 ms wet + offline HP100')]:
 q=sorted([x for x in ep if x['path']==name and x['source']=='mono' and x['depth']=='0.0' and x['amount']=='1.0'],key=lambda x:int(x['frequency_hz']));ax.plot([int(x['frequency_hz']) for x in q],[float(x['stereo_power_db']) for x in q],marker='o',label=label)
ax.axhline(0,color='black',linewidth=.6);ax.set(title='Mono input: 100% Amount / 0% Depth',xscale='log',xlabel='Sine frequency (Hz)',ylabel='Stereo power relative to input (dB)');ax.grid(True,alpha=.25);ax.legend(fontsize=8)
ax=axs[1,0];names=['control-8','dyn90','lf90-hp100','comb90-hp100','comb180-hp100'];labels=['8 ms\nmodel','DYN90\nmodel','LF90\nmodel','COMB90\nmodel','COMB180\nmodel']
values=[np.median([float(x['energy_spread_ms']) for x in imp if x['design']==name and x['amount']=='0.5' and x['depth']=='0.5']) for name in names]
ax.bar(labels,values,color=['#506784','#4d9e76','#d0873b','#8d67a2','#bf6682']);ax.set(title='Clock-matched offline impulse models',ylabel='Median energy spread (ms)');ax.grid(True,axis='y',alpha=.25)
ax=axs[1,1]
for cap,color in [(.04,'#cc6f2d'),(.2,'#2d7b9c')]:
 a=z[f'up_{cap:g}'];ax.plot(a[:,0],a[:,1],color=color,label=f'actual model, s={cap:g}');
 if cap==.04:ax.plot(a[:,0],a[:,3],color='black',linestyle='--',label='target delay')
ax.set(xlim=(.03,.35),title='Offline Depth step, LFO phase 90°',xlabel='Time (s)',ylabel='Left delay (ms)');ax.grid(True,alpha=.25);ax.legend(fontsize=8)
fig.suptitle('Chorus Phase III — hosted references and offline controls',fontsize=15)
fig.savefig(R/'phase-iii-measurements.png',dpi=150)
