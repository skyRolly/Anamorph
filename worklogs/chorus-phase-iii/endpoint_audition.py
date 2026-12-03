#!/usr/bin/env python3
"""Diagnostic full-Amount/zero-Depth bass notes, hosted wet + external filter."""
from pathlib import Path
import csv,io,sys,zipfile
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'chorus-phase-ii'))
from host_bass import BUNDLES,open_plugin,FS,BLOCK
from make_audition import wav
n=FS*5;t=np.arange(n)/FS;freq=np.repeat([30.,60.,100.,150.,200.],FS);phase=2*np.pi*np.cumsum(freq)/FS;env=np.ones(n)
for i in range(5):
 r=np.arange(FS)/FS;env[i*FS:(i+1)*FS]=np.minimum(1,r/.04)*np.minimum(1,(1-r)/.04)
x=.18*np.sin(phase)*env;x=np.column_stack((x,x));pre=FS;x=np.vstack((np.zeros((pre,2)),x)).astype(np.float32).astype(float)
p=open_plugin(BUNDLES['8'],1.,0.);wet=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float);sos=signal.butter(1,100,'highpass',fs=FS,output='sos');hybrid=x+signal.sosfilt(sos,wet-x,axis=0)
y={'unmodified-host8-fullwet':wet[pre:],'host8-wet-plus-offline-hp100':hybrid[pre:]};rms=lambda a:np.sqrt(np.mean(a*a));g={'unmodified-host8-fullwet':1.,'host8-wet-plus-offline-hp100':rms(y['unmodified-host8-fullwet'])/rms(y['host8-wet-plus-offline-hp100'])};peak=max(np.max(abs(v))*max(1.,g[k]) for k,v in y.items());head=min(1,.95/peak);root=R/'endpoint-audio';rows=[]
for k,v in y.items():
 for mode,level in [('original',1.),('fullband-rms-matched',g[k])]:
  path=Path(mode)/(k+'.wav');wav(root/path,v*head*level);rows.append(dict(file=str(path),amount=1,depth=0,rate_hz=.5,frequencies_hz='30,60,100,150,200',gain_db=20*np.log10(level),common_headroom_db=20*np.log10(head)))
(root/'README.txt').write_text('DIAGNOSTIC ONLY. Five one-second dual-mono notes: 30, 60, 100, 150, 200 Hz. Amount 100%, Depth 0%, Rate .5 Hz, OS Off. One file is the unmodified actual 8 ms VST3 full-wet output. The other adds an external offline 100 Hz high-pass to wet-minus-dry, then adds it to dry; it is not a modified plugin. Original files share one headroom trim; the separate pair uses a single fullband-RMS gain over the entire phrase, which does not match each note. Abrupt individual-note level differences and tone are diagnostic, not a preference verdict.\n')
with (root/'manifest.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
with zipfile.ZipFile(R/'PhaseIII-Full-Amount-Bass-Diagnostic.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in sorted(root.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(root))
