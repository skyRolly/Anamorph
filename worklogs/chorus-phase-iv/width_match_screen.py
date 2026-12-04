#!/usr/bin/env python3
"""Mono tone Side/Mid matches for Side-only models; proxy, not perceptual width."""
from pathlib import Path
import csv,math
R=Path(__file__).resolve().parent
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
bass,high=read(R/'cycle-bass-grid.csv'),read(R/'highband-width.csv')
names=('side8-hp200','side8-hp200-g05','side4-hp200','side4-hp200-g05')
rows=[]
for freq in (60,100,150,200,300,500,1000,1500,2000):
    data=high if freq>=500 else bass
    def find(name):
        return next(x for x in data if x['design']==name and x['input']=='mono' and x['amount']=='0.5' and x['depth']=='0.5' and x['rate_hz']=='0.5' and x['frequency_hz']==str(freq))
    target=float(find('fixed8')['side_mid_db'])
    for name in names:
        candidate=float(find(name)['side_mid_db'])
        # In this mono-input Side-only linear model, Mid is fixed and Side is proportional to Amount.
        required=.5*10**((target-candidate)/20)
        used=min(1.,required);actual=candidate+20*math.log10(used/.5)
        rows.append(dict(design=name,frequency_hz=freq,reference_amount=.5,reference_side_mid_db=target,
                         required_amount=required,used_amount=used,matched=required<=1,
                         residual_side_mid_db=actual-target))
with (R/'width-match-screen.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('Saved',len(rows),'single-tone width-proxy controls; unmatched cases retained.')
