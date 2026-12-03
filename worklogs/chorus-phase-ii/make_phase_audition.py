#!/usr/bin/env python3
"""Audition actual nonshipping 8 ms, 45-degree and 180-degree Linux VST3 builds."""
from pathlib import Path
import csv,os,random,zipfile
import numpy as np
from prototypes import SR,stimuli,k_power
from host_bass import open_plugin
from make_audition import wav
R=Path(__file__).resolve().parent
B=Path(os.environ.get('ANAMORPH_PHASE2_PHASE_BUILDS','/workspace/scratch/anamorph-chorus-phase2-build/builds'))
variants=('control-90','phase-45','phase-180');src=stimuli();src.pop('noise',None);src['stereo-ensemble']=src['stereo-pad']*.55+src['keys-pluck']*[.8,.33]+src['percussion']*[.35,.78]
t=np.arange(4*SR)/SR;src['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
rows=[];key=[];blindrows=[];rng=random.Random(20261202);root=R/'phase-plugin-audio';blind=R/'phase-plugin-blind';trial=0
for name,x in src.items():
 x=np.vstack([np.zeros((SR//2,2)),x]);out={}
 for v in variants:
  p=open_plugin(B/v/'Anamorph.vst3',.5,.5);out[v]=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=SR,buffer_size=128,reset=True).T.astype(float)[SR//2:]
 pow0=float(sum(k_power(out['control-90'])));gains={v:np.sqrt(pow0/float(sum(k_power(y)))) for v,y in out.items()};peak=max(np.max(abs(y))*max(1.,gains[v]) for v,y in out.items());headroom=min(1.,.95/peak)
 for v,y in out.items():
  for kind,g in [('original',1.),('level-matched',gains[v])]:
   path=Path(kind)/name/(v+'.wav');wav(root/path,y*g*headroom);rows.append(dict(file=str(path),source=name,variant=v,amount=.5,depth=.5,rate_hz=.5,gain_db=20*np.log10(g),common_headroom_db=20*np.log10(headroom)))
 for alt in ('phase-45','phase-180'):
  trial+=1;order=['control-90',alt];rng.shuffle(order)
  for label,v in zip(('A','B'),order):
   path=Path(f'trial-{trial:02}')/(label+'.wav');wav(blind/path,out[v]*gains[v]*headroom);key.append(dict(file=str(path),source=name,variant=v))
  blindrows.append(dict(trial=trial,source=name,comparison='8 ms baseline versus one phase variant'))
 print('rendered',name,flush=True)
for path,items in [(root/'manifest.csv',rows),(R/'phase-plugin-blind-key.csv',key)]:
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
(root/'README.txt').write_text('Actual hosted Linux VST3 output from 8 ms sinusoidal phase controls. control-90 uses the original quadrature; phase-45 and phase-180 modify only the conventional right-tap trajectory. Same parameters: Amount 50%, Depth 50%, Rate .5 Hz, Mix 100%, OS Off, 48 kHz. The candidate builds are nonshipping and retain Anamorph plugin identity. Sources are synthetic. original/ has common headroom; level-matched/ also matches K-weighted level. Width is not matched. No winner or acceptance is implied.\n')
(blind/'README.txt').write_text('Each trial pairs the 8 ms, 90-degree control with either the 45-degree or 180-degree nonshipping VST3 output. The separate key identifies the phase variant and ordering. Level matched in K-weighted stereo power, not width matched. Sources are synthetic.\n')
with (blind/'trials.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=blindrows[0]);w.writeheader();w.writerows(blindrows)
for tree,archive in ((root,R/'Anamorph-Chorus-Phase-Plugin-WAVs.zip'),(blind,R/'Anamorph-Chorus-Phase-Plugin-Blind.zip')):
 with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for p in sorted(tree.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(tree))
