#!/usr/bin/env python3
from pathlib import Path
import csv, math, json
import numpy as np
R=Path(__file__).resolve().parent
rows=list(csv.DictReader((R/'reference-arrivals.csv').open()))
settings={'L05':(.5,.25),'L06':(.5,.5),'L07':(.5,1),'L08':(1,.5),'L09':(5,.5),'L10':(.5,.5)}
out=[]
for name,(f,I) in settings.items():
 a=np.array([float(r['area']) for r in rows if r['file']==name and int(r['event'])>0 and r['complete']=='True' and r['area']])
 slope=4*f*(500/44100)*I
 out.append(dict(file=name,rate=f,intensity=I,absolute_slope=slope,predicted_area_low=1/(1+slope),predicted_area_high=1/(1-slope),measured_area_low=a.min(),measured_area_high=a.max()))
 print(name,'slope',round(slope,6),'area predicted',round(1/(1+slope),6),round(1/(1-slope),6),'measured',round(a.min(),6),round(a.max(),6))
with (R/'reference-area.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
print('static FIR [0.125 0.75 0.125] with gain 0dB at DC,',round(20*math.log10(.75+.25*math.cos(2*math.pi*10000/44100)),3),'dB at 10k,',round(20*math.log10(.5),3),'dB Nyquist')
