#!/usr/bin/env python3
"""Complete-cycle offline continuous-tone controls, not an Anamorph plugin."""
from pathlib import Path
import csv
import json
import numpy as np
from scipy import signal
from frozen_screen import DESIGNS, delay_parameters

HERE=Path(__file__).resolve().parent
FS=12000  # Offline control: 48 kHz cross-checks are run separately.
SELECT=('fixed8','fixed4','fixed3','dynamic3','hp8-100','hp4-100','hp8-o2-100','hp4-o2-100','side8-hp100','side4-hp100','side8-hp200','side8-hp200-g05','side4-hp200','side4-hp200-g05')
FREQS=(20,30,60,100,150,200,300,500)
DEPTHS=(0.,.25,.5,.75,1.)
RATES=(.05,.5,2.,5.)
AMOUNTS=(0.,.25,.5,.75,1.)

def db(x):
    return float(20*np.log10(max(float(x),1e-12)))

def main():
    rows=0; errors=[]
    path=HERE/'cycle-bass-grid.csv'
    fields=['design','input','amount','depth','rate_hz','frequency_hz','left_rms_db','right_rms_db',
            'stereo_power_db','mono_db','side_relative_input_db','side_mid_db','mono_envelope_min_db',
            'mono_envelope_max_db','fundamental_l_db','sidebands_l_vs_fundamental_db']
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields)
        for name,base,floor,span,cutoff,mode in DESIGNS:
            if name not in SELECT: continue
            sos=signal.butter(2 if '-o2-' in name else 1,cutoff,'highpass',fs=FS,output='sos') if cutoff else None
            for depth in DEPTHS:
                centre,ex=delay_parameters(base,floor,span,depth)
                for rate in RATES:
                    n=FS+round(FS/rate);t=np.arange(n)/FS
                    ph=2*np.pi*rate*t;dl=(centre+ex*np.sin(ph))/1000;dr=(centre+ex*np.cos(ph))/1000
                    # Each window contains one complete LFO cycle; steady sinusoids use integer cycles.
                    for freq in FREQS:
                        tone=np.exp(2j*np.pi*freq*t);wet_l=tone*np.exp(-2j*np.pi*freq*dl);wet_r=tone*np.exp(-2j*np.pi*freq*dr)
                        for source,right in (('mono',1.),('stereo',.75j)):
                            x_l=tone;x_r=right*tone
                            if mode=='blend':
                                e_l=wet_l-tone;e_r=right*(wet_r-tone)
                                if sos is not None:
                                    e_l=signal.sosfilt(sos,e_l);e_r=signal.sosfilt(sos,e_r)
                            else:
                                e_l=(0.5 if mode=='side05' else 1.)*(1+right)*(wet_l-wet_r)/4
                                if sos is not None:e_l=signal.sosfilt(sos,e_l)
                                e_r=-e_l
                            x_l=x_l[FS:];x_r=x_r[FS:];e_l=e_l[FS:];e_r=e_r[FS:]; carrier=tone[FS:]
                            ref_mid=(x_l+x_r)/2;ref_side=(x_l-x_r)/2
                            rms=lambda z:np.sqrt(np.mean(np.real(z)**2))
                            in_l,in_r=rms(x_l),rms(x_r);in_mid=rms(ref_mid);in_side=rms(ref_side)
                            in_st=np.sqrt((in_l**2+in_r**2)/2)
                            for amount in AMOUNTS:
                                l=x_l+amount*e_l;r=x_r+amount*e_r;mid=(l+r)/2;side=(l-r)/2
                                r_l,r_r,r_m,r_s=map(rms,(l,r,mid,side));r_st=np.sqrt((r_l**2+r_r**2)/2)
                                env=np.abs(mid)/np.maximum(np.abs(ref_mid),1e-12)
                                v=np.real(l);harmonic=2*abs(np.mean(v*np.conj(carrier)))**2
                                remainder=max(float(np.mean(v*v)-harmonic),0.)
                                sideband=np.sqrt(remainder/max(harmonic,1e-24))
                                w.writerow([name,source,amount,depth,rate,freq,db(r_l/in_l),db(r_r/in_r),db(r_st/in_st),db(r_m/in_mid),
                                            db(r_s/in_side) if in_side>1e-10 else '',db(r_s/max(r_m,1e-12)),
                                            db(np.min(env)),db(np.max(env)),db(np.sqrt(harmonic)/in_l),db(sideband)])
                                rows+=1
            print('completed full-cycle',name,flush=True)
    (HERE/'cycle-provenance.json').write_text(json.dumps(dict(
        sample_rate=FS,warmup_s=1,rate_hz=RATES,amount=AMOUNTS,depth=DEPTHS,frequency_hz=FREQS,
        designs=SELECT,rows=rows,periods_per_case=1,filter='first/second-order Butterworth at working model rate',
        clock='ideal double sinusoid, not Anamorph block clock',
        amplitude_modulation='complex-envelope proxy; may not equal analytic envelope when high-rate sidebands cross DC',
        warning='Real parts yield time-domain RMS for ideal band-unlimited delayed sines. No interpolation, discrete delay line, automation, host, oversampling or plugin modeled.'),indent=2)+'\n')
    print('wrote',rows,'full-cycle rows')

if __name__=='__main__':main()
