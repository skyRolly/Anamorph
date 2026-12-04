#!/usr/bin/env python3
"""Generate a clearly labeled, nonshipping host-plus-offline audition package."""
from pathlib import Path
import csv, json, wave, zipfile
import numpy as np
from scipy import signal
from prototypes import D,SR,render,stimuli,k_power
from host_bass import BUNDLES,open_plugin
ROOT=Path(__file__).resolve().parent
DEST=ROOT/'audition-files'

def wav(path,x):
    path.parent.mkdir(parents=True,exist_ok=True)
    if np.max(abs(x))>=1:raise ValueError('clip')
    q=np.rint(x*8388607).astype(np.int32).reshape(-1);a=((q[:,None]>>[0,8,16])&255).astype(np.uint8)
    with wave.open(str(path),'wb') as w:w.setparams((2,3,SR,len(x),'NONE','not compressed'));w.writeframes(a.tobytes())
def power(y):return float(np.sum(k_power(y)))

def main():
    source=stimuli();source['stereo-ensemble']=source['stereo-pad']*.55+source['keys-pluck']*[.8,.33]+source['percussion']*[.35,.78]
    t=np.arange(4*SR)/SR;source['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*1*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
    for name in ('noise',):source.pop(name,None)
    names=['phase-90','phase-180','dynamic-min3-max6','difference-hp100','combined-dyn3-6-p180-hp100']
    designs={d['name']:d for d in D if d['name'] in names};rows=[]
    for name,x in source.items():
        # A common pre-roll lets the hosted Amount/Depth smoothers settle.
        z=np.vstack([np.zeros((SR//2,2)),x]); p=open_plugin(BUNDLES['8'],.5,.5)
        hosted=p.process(np.ascontiguousarray(z.T,dtype=np.float32),sample_rate=SR,buffer_size=128,reset=True).T.astype(float)
        post=z+signal.sosfilt(signal.butter(1,100,btype='highpass',fs=SR,output='sos'),hosted-z,axis=0)
        outputs={'host-8ms':hosted[SR//2:],'host-8ms-plus-offline-difference-hp100':post[SR//2:]}
        for label,d in designs.items():outputs['model-'+label]=render(d,z)[SR//2:]
        # Compare levels within groups; absolute shared trim never affects relative gains.
        reference={'host':power(outputs['host-8ms']),'model':power(outputs['model-phase-90'])}
        gains={k:np.sqrt(reference['host' if k.startswith('host') else 'model']/max(power(y),1e-30)) for k,y in outputs.items()}
        peak=max(float(np.max(abs(y)))*max(1.,gains[k]) for k,y in outputs.items());headroom=min(1.,.95/peak)
        for k,y in outputs.items():
            for mode,gain in [('original',1.),('level-matched',gains[k])]:
                path=Path(mode)/name/(k+'.wav');wav(DEST/path,y*gain*headroom)
                rows.append(dict(file=str(path),source=name,rate_hz=.5,amount=.5,depth=.5,global_mix=1,normalization=mode,level_match_gain_db=20*np.log10(gain),common_headroom_db=20*np.log10(headroom),type='actual 8 ms VST3' if k=='host-8ms' else 'hosted VST3 plus external offline filter' if k.startswith('host') else 'offline mathematical model'))
        print('rendered',name,flush=True)
    with (DEST/'manifest.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    (DEST/'README.txt').write_text('''PHASE II RESEARCH RENDERS - NOT A PLUGIN BUILD\n\nHost files use the actual 8 ms VST3. The host-plus-filter files apply a 100 Hz first-order high-pass to the VST3-minus-input difference in an offline script; they are not a modified plugin. Model files are independent idealized double-precision delay-line prototypes and must be compared only with model-phase-90, not with the VST3 as if their engines were identical.\n\noriginal/ uses one common headroom trim per source. level-matched/ additionally matches K-weighted stereo power to the relevant host/model baseline; manifest.csv lists every gain. Width was not matched; inspect its measurements and listen for loss of effect. All sources are synthetic; bass-transients is a controlled 55 Hz signal, not a real instrument. No winner or owner acceptance is implied. Sample rate 48000 Hz; 24-bit stereo WAV.\n''')
    with zipfile.ZipFile(ROOT/'Anamorph-Chorus-Phase-II-Audition.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as zf:
        for f in sorted(DEST.rglob('*')):
            if f.is_file():zf.write(f,f.relative_to(DEST))
    print('archive',ROOT/'Anamorph-Chorus-Phase-II-Audition.zip')
if __name__=='__main__':main()
