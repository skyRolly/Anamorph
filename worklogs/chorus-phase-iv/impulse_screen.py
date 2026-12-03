#!/usr/bin/env python3
"""Finite offline time-varying impulse controls; no production code is involved."""
from pathlib import Path
import csv,json
import numpy as np
from scipy import signal
from frozen_screen import DESIGNS, delay_parameters

HERE=Path(__file__).resolve().parent;FS=48000;N=round(.12*FS);ON=round(.01*FS)
SELECT=('fixed8','fixed4','fixed3','dynamic3','hp8-100','hp4-100','side8-hp100','side4-hp100')
def main():
    rows=[];t=(np.arange(N)-ON)/FS
    dry=np.zeros(N);dry[ON]=1.
    for name,base,floor,span,cutoff,mode in DESIGNS:
        if name not in SELECT:continue
        sos=signal.butter(1,cutoff,'highpass',fs=FS,output='sos') if cutoff else None
        for depth in (0.,.25,.5,.75,1.):
            centre,ex=delay_parameters(base,floor,span,depth)
            for phase in np.arange(16)*2*np.pi/16:
                p=phase+2*np.pi*.5*t
                d1=(centre+ex*np.sin(p))*FS/1000;d2=(centre+ex*np.cos(p))*FS/1000
                # Linear interpolation of a Kronecker impulse at source time n-delay(n).
                wl=np.maximum(0,1-np.abs(np.arange(N)-d1-ON))
                wr=np.maximum(0,1-np.abs(np.arange(N)-d2-ON))
                if mode=='blend':
                    el,er=wl-dry,wr-dry
                    if sos is not None:el,er=signal.sosfilt(sos,el),signal.sosfilt(sos,er)
                else:
                    el=(wl-wr)/2
                    if sos is not None:el=signal.sosfilt(sos,el)
                    er=-el
                for amount in (.25,.5,.75,1.):
                    left,right=dry+amount*el,dry+amount*er
                    energy=(left*left+right*right)/2;total=float(sum(energy));times=np.maximum(t,0)*1000
                    centroid=float(np.sum(energy*times)/total)
                    spread=float(np.sqrt(np.sum(energy*(times-centroid)**2)/total))
                    mid,side=(left+right)/2,(left-right)/2
                    side_mid=10*np.log10(max(np.sum(side*side),1e-24)/max(np.sum(mid*mid),1e-24))
                    rows.append(dict(design=name,depth=depth,amount=amount,phase_deg=phase*180/np.pi,
                        spread_ms=spread,centroid_ms=centroid,energy_after_2ms_pct=100*float(sum(energy[t>.002]))/total,
                        energy_after_4ms_pct=100*float(sum(energy[t>.004]))/total,
                        energy_after_8ms_pct=100*float(sum(energy[t>.008]))/total,
                        side_mid_energy_db=float(side_mid),direct_left=float(left[ON]),direct_right=float(right[ON])))
    with (HERE/'impulse-screen.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    (HERE/'impulse-provenance.json').write_text(json.dumps(dict(
        sample_rate=FS,rate_hz=.5,phases=16,depth=[0,.25,.5,.75,1],amount=[.25,.5,.75,1],
        designs=SELECT,rows=len(rows),input='dual-mono unit impulse',interpolation='ideal time-varying linear impulse read',
        warning='isolated analytical model, not hosted plugin or product oscillator; post-filter tail contributes to energy spread'),indent=2)+'\n')
    print('wrote',len(rows),'offline impulse phase cases')
if __name__=='__main__':main()
