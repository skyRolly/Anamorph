#!/usr/bin/env python3
"""Actual hosted VST3 LF response; mono input, LR, 48 kHz, OS Off.
Run with PYTHONPATH pointing to the existing Pedalboard 0.9.22 install.
"""
import csv, hashlib, json, os, time
from pathlib import Path
import numpy as np
from scipy.signal import hilbert

FS=48000; BLOCK=128; FREQS=[20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300]
ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get('ANAMORPH_PHASE2_BUILDS','/workspace/scratch/anamorph-chorus-candidates/builds'))
BUNDLES={'14':BASE/'14ms/Anamorph.vst3','9':BASE/'final-head-9ms/Anamorph.vst3','8':BASE/'final-head-8ms/Anamorph.vst3'}

def open_plugin(bundle,amount,depth):
    import pedalboard
    p=pedalboard.load_plugin(str(bundle));p.widen_algorithm='Chorus'
    for name,value in {'advanced_mode':1.,'amount':amount,'chorus_depth':depth,'chorus_rate':((.5-.05)/4.95)**.4,'mix':1.,'width':.5,'m_s_mode':0.,'multiband_enable':0.}.items():
        p.parameters[name].raw_value=value
        if abs(p.parameters[name].raw_value-value)>1e-4: raise ValueError((name,value,p.parameters[name].raw_value))
    return p

def db(a):return 20*np.log10(max(a,1e-12))

def measure(y,f):
    l,r=y; m=(l+r)*.5;s=(l-r)*.5
    rms=lambda x: np.sqrt(np.mean(x*x))
    inr=.2/np.sqrt(2)
    # Integer number of cycles and periods in this four-second window.
    fft=np.fft.rfft(np.stack([l,r,m,s]),axis=1); k=round(4*f); width=20
    energy=np.abs(fft)**2; side=energy[:,k-width:k+width+1].sum(axis=1)-energy[:,k]
    # Envelope instantaneous extremes exclude Hilbert's edge regions.
    env=np.abs(hilbert(np.stack([l,r,m]),axis=1))[:,FS//5:-FS//5]/.2
    return dict(left_rms_db=db(rms(l)/inr),right_rms_db=db(rms(r)/inr),stereo_power_db=db(np.sqrt((rms(l)**2+rms(r)**2)/2)/inr),mid_mono_rms_db=db(rms(m)/inr),side_rms_db=db(rms(s)/inr),side_mid_db=db(rms(s)/max(rms(m),1e-12)),worst_l_db=db(env[0].min()),worst_r_db=db(env[1].min()),worst_mono_db=db(env[2].min()),max_l_db=db(env[0].max()),fundamental_l_db=db(2*np.abs(fft[0,k])/len(l)/.2),sideband_l_db=db(np.sqrt(max(side[0],0))/max(abs(fft[0,k]),1e-12)),correlation=float(np.corrcoef(l,r)[0,1]))

def run():
    import pedalboard
    n=np.arange(5*FS,dtype=np.float64);rows=[];start=time.perf_counter()
    for name,bundle in BUNDLES.items():
        for depth in (0.,.5,1.):
            for amount in (.25,.5,.75):
                p=open_plugin(bundle,amount,depth)
                for freq in FREQS:
                    mono=(.2*np.sin(2*np.pi*freq*n/FS)).astype(np.float32);x=np.ascontiguousarray(np.stack([mono,mono]));
                    y=p.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True).astype(np.float64)[:,FS:]
                    if not np.isfinite(y).all(): raise ValueError('non-finite output')
                    rows.append(dict(centre_ms=name,amount=amount,depth=depth,frequency_hz=freq,**measure(y,freq)))
                print('done',name,depth,amount,flush=True)
    with (ROOT/'host-bass.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (ROOT/'host-bass-provenance.json').write_text(json.dumps(dict(sample_rate=FS,block=BLOCK,rate=.5,window='last 4 s of 5 s; two LFO cycles',host='Pedalboard '+pedalboard.__version__,bundles={k:hashlib.sha256((v/'Contents/x86_64-linux/Anamorph.so').read_bytes()).hexdigest() for k,v in BUNDLES.items()},elapsed_seconds=time.perf_counter()-start),indent=2)+'\n')
if __name__=='__main__':run()
