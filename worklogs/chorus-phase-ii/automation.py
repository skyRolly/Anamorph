#!/usr/bin/env python3
"""Pure mathematical control for depth automation, not production replay."""
from pathlib import Path
import csv,numpy as np
from prototypes import SR
R=Path(__file__).resolve().parent
rows=[];n=np.arange(int(.25*SR));alpha=1/(.01*SR)
for phi in (0,np.pi/2, np.pi):
 for rate in (.5,5.):
  p=phi+2*np.pi*rate*n/SR
  for label,D0,D1,centre in [('8ms-existing',1.,6.,8.),('min3-dynamic',0.,6.,None),('fixed4-prototype',0.,2.,4.)]:
   # Discrete equivalent to 10 ms one-pole depth, with static start state.
   d=D1+(D0-D1)*(1-alpha)**n
   tau=(centre+d*np.sin(p)) if centre else (3+d+d*np.sin(p))
   slope=np.diff(tau)*SR/1000;ratio=1-slope
   rows.append(dict(model=label,start_phase_deg=round(phi*180/np.pi),rate_hz=rate,max_slope=float(max(slope)),min_slope=float(min(slope)),reversed_read_samples=int(np.sum(ratio<=0)),most_negative_cents=float(1200*np.log2(ratio.min())) if ratio.min()>0 else None,max_cents=float(1200*np.log2(max(ratio.max(),1e-12)))))
with (R/'prototype-automation.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for x in rows:
 if x['start_phase_deg']==90 and x['rate_hz']==.5:print(x)
