#!/usr/bin/env python3
"""Generate static research figure from retained CSVs."""
from pathlib import Path
import csv,statistics
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R=Path(__file__).resolve().parent
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
diag=read(R/'diagnostic-note-windows.csv');grid=read(R/'frozen-bass-grid.csv');cycle=read(R/'cycle-bass-grid.csv');imp=read(R/'impulse-screen.csv')
fig,axes=plt.subplots(2,2,figsize=(13,9),constrained_layout=True)
f=[int(r['frequency_hz']) for r in diag]
axes[0,0].plot(f,[float(r['stereo_rms_difference_db']) for r in diag],'o-',label='Stereo RMS')
axes[0,0].plot(f,[float(r['mono_rms_difference_db']) for r in diag],'s-',label='Mono RMS')
axes[0,0].axhline(0,color='k',lw=.6);axes[0,0].set(title='Host + offline HP100 diagnostic',xlabel='Note frequency (Hz)',ylabel='Change vs actual full-wet 8 ms (dB)');axes[0,0].legend()
for design in ('fixed8','fixed4','fixed3','hp8-100','side8-hp100'):
    rows=[r for r in grid if r['design']==design and r['input']=='mono' and r['amount']=='0.5' and r['depth']=='0.5']
    axes[0,1].plot([float(r['frequency_hz']) for r in rows],[float(r['stereo_power_db']) for r in rows],label=design)
axes[0,1].set(title='Frozen-phase mean power proxy',xlabel='Frequency (Hz)',ylabel='Input-referenced stereo power (dB)',xlim=(20,500));axes[0,1].legend(ncol=2,fontsize=8)
for design in ('fixed8','hp8-100','hp8-o2-100','hp4-100','hp4-o2-100','side8-hp100'):
    rows=[r for r in cycle if r['design']==design and r['input']=='mono' and r['amount']=='1.0' and r['depth']=='0.0' and r['rate_hz']=='0.5']
    axes[1,0].plot([int(r['frequency_hz']) for r in rows],[float(r['stereo_power_db']) for r in rows],'o-',label=design)
axes[1,0].axhline(0,color='k',lw=.6);axes[1,0].set(title='Full cycle, 100% Amount / 0% Depth',xlabel='Frequency (Hz)',ylabel='Model stereo power (dB)',xlim=(20,500));axes[1,0].legend(ncol=2,fontsize=8)
names=('fixed8','fixed4','fixed3','dynamic3','hp8-100','side8-hp100','side4-hp100')
sp=[]
for n in names:
    rows=[r for r in imp if r['design']==n and r['amount']=='0.5' and r['depth']=='0.5']
    sp.append(statistics.median(float(r['spread_ms']) for r in rows))
axes[1,1].barh(names,sp);axes[1,1].invert_yaxis();axes[1,1].set(title='Offline impulse spread; strengths differ',xlabel='Median spread over 16 sampled phases (ms)')
for ax in axes.flat:ax.grid(alpha=.2)
fig.suptitle('Phase IV controls: measured diagnostic vs offline models',fontsize=14)
fig.savefig(R/'phase-iv-screen.png',dpi=150)
print('Wrote phase-iv-screen.png')
