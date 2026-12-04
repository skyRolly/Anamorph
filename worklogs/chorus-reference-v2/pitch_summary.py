#!/usr/bin/env python3
"""Summarize model-implied pitch from sampled delay derivatives, not human hearing."""
import csv,json
import numpy as np
from pathlib import Path
from analyze_captures import ROOT,write_csv
from chorus_reference_v12 import Config,trajectories

info=json.loads((ROOT/'rec-d-verification.json').read_text());rows=[]
for tag,fs,rate,intensity,origin,first in (
    ('M05',44100,.5,.5,90112,91575),('M09',44100,5,.5,90112,91575),
    ('S03',48000,.5,.5,info['S01']['origin'],info['S01']['first']),
    ('S04',48000,5,.5,info['S01']['origin'],info['S01']['first']),
    ('S07',96000,.5,.5,info['S05']['origin'],info['S05']['first']),
    ('S08',96000,5,.5,info['S05']['origin'],info['S05']['first'])):
    d=trajectories(24*fs,rate,intensity,origin,Config(sample_rate=fs))
    ratios=1-np.diff(d,axis=0)
    for ch in (0,1):
        active=ratios[first:22*fs,ch];valid=active[active>0]
        cents=1200*np.log2(valid)
        rows.append(dict(file=tag,channel=ch,minimum_cents=float(np.min(cents)),
          maximum_cents=float(np.max(cents)),rms_cents=float(np.sqrt(np.mean(cents*cents))),
          invalid_active_samples=int(np.sum(active<=0)),total_active_samples=len(active),
          scope='model trajectory during active input window'))
write_csv(ROOT/'model-pitch-summary.csv',rows)
print('Generated model-implied, not directly measured, pitch summaries')
