#!/usr/bin/env python3
"""Create small scientific figures from retained CSV data."""
from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
read=lambda name:list(csv.DictReader((R/name).open()))
host=read('host-bass.csv'); filt=read('host-filter-bass.csv');imp=read('prototype-impulses.csv');aud=read('prototype-audio.csv');reference=read('reference-arrivals.csv')
fig,axs=plt.subplots(2,2,figsize=(13,9),constrained_layout=True)
ax=axs[0,0]
for centre in ('14','9','8'):
 r=sorted([x for x in host if x['centre_ms']==centre and x['amount']=='0.5' and x['depth']=='0.5'],key=lambda v:int(v['frequency_hz']));ax.plot([int(x['frequency_hz']) for x in r],[float(x['mid_mono_rms_db']) for x in r],marker='o',label=f'{centre} ms hosted')
ax.set(xscale='log',title='Hosted: mono bass response',xlabel='Input sine frequency (Hz)',ylabel='4-second RMS vs input (dB)');ax.grid(True,alpha=.25);ax.legend()
ax=axs[0,1]
for label in ('host-8ms','difference-hp100','difference-hp100-order2','wet-only-hp100'):
 r=sorted([x for x in filt if x['model']==label and x['amount']=='0.5' and x['depth']=='0.5'],key=lambda v:int(v['frequency_hz']));ax.plot([int(x['frequency_hz']) for x in r],[float(x['mid_mono_rms_db']) for x in r],marker='.',label=label)
ax.set(xscale='log',title='8 ms host + offline filter',xlabel='Input sine frequency (Hz)',ylabel='4-second mono RMS vs input (dB)');ax.grid(True,alpha=.25);ax.legend(fontsize=8)
ax=axs[1,0]
for name in ('phase-90','phase-180','triangle-phase180','dynamic-min3-max6','difference-hp100','combined-dyn3-6-p180-hp100'):
 v=[float(r['spread_ms']) for r in imp if r['design']==name];a=next(r for r in aud if r['design']==name and r['source']=='keys-pluck');ax.scatter(float(a['k_side_mid_db']),np.median(v),s=40);offset={'phase-90':(-35,10),'phase-180':(-12,-15),'triangle-phase180':(4,-9),'dynamic-min3-max6':(-10,10),'difference-hp100':(4,4),'combined-dyn3-6-p180-hp100':(4,-13)}[name];ax.annotate(name,(float(a['k_side_mid_db']),np.median(v)),fontsize=7,xytext=offset,textcoords='offset points')
ax.set(title='Offline models: two distinct proxies',xlabel='Keys-pluck Side/Mid (dB)',ylabel='Median impulse energy spread (ms)');ax.grid(True,alpha=.25)
ax=axs[1,1]
for name in ('L05','L06','L07','L08','L09'):
 v=[float(r['residual_samples']) for r in reference if r['file']==name and int(r['event'])>0 and r['complete']=='True' and r['residual_samples']];ax.bar(name,np.sqrt(np.mean(np.square(v))))
ax.set(yscale='log',title='external reference sampled-arrival model residual',xlabel='Recording',ylabel='RMS residual (samples; log)');ax.grid(True,alpha=.25)
fig.suptitle('Chorus Phase II: measurements and model limits',fontsize=15)
fig.savefig(R/'phase-ii-comparisons.png',dpi=150)
