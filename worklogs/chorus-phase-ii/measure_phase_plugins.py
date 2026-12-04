#!/usr/bin/env python3
"""Phase-only nonshipping VST3s: hosted waveform isolation and unaffected-voice controls."""
import csv,hashlib,json,os,time
from pathlib import Path
import numpy as np
import pedalboard
from host_bass import FS,BLOCK,open_plugin,measure
from prototypes import stimuli
from measure import Case,inputs,ramp_period
R=Path(__file__).resolve().parent
B=Path(os.environ.get('ANAMORPH_PHASE2_PHASE_BUILDS','/workspace/scratch/anamorph-chorus-phase2-build/builds'))
BUNDLES={v:B/v/'Anamorph.vst3' for v in ('control-90','phase-45','phase-180')}
def render(p,x):return p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(np.float64)
def config(bundle,amount=.5,depth=.5,algo='Chorus',style=None,ms=0,mix=1):
 p=open_plugin(bundle,amount,depth);p.widen_algorithm=algo;p.parameters['m_s_mode'].raw_value=ms;p.parameters['mix'].raw_value=mix
 if style:p.dimensional_style=style
 return p
cases=[('Haas',None),('Velvet Noise',None)]+[('Dimensional',v) for v in ('Subtle','Classic','Wide','Lush')]
src=stimuli()['noise'];src[:,1]=.575*src[:,1]+.23*np.roll(src[:,0],99);ident={};bad=[]
for algo,style in cases:
 for ms in (0.,1.):
  for amount in (.25,.75):
   vals={v:render(config(b,amount=amount,algo=algo,style=style,ms=ms),src).astype('<f4').tobytes() for v,b in BUNDLES.items()};name=f'{algo}-{style}-ms{ms}-A{amount}';ident[name]={v:hashlib.sha256(q).hexdigest() for v,q in vals.items()}
   if len(set(vals.values()))!=1:bad.append(name)
assert not bad,('unaffected controls differ',bad)
for name,kw in [('amount-zero',{'amount':0}),('mix-zero',{'mix':0}),('default',None)]:
 vals={v:render(pedalboard.load_plugin(str(b)) if kw is None else config(b,**kw),src).astype('<f4').tobytes() for v,b in BUNDLES.items()};ident[name]={v:hashlib.sha256(q).hexdigest() for v,q in vals.items()};assert len(set(vals.values()))==1
 if name=='mix-zero':assert vals['control-90']==src.astype('<f4').tobytes()
# Report host-observed latency at OS Off. Other factors are not exposed here.
latency={}
for v,b in BUNDLES.items():
 p=config(b);render(p,np.zeros((4096,2),dtype=np.float32));latency[v]=int(p.reported_latency_samples)
assert set(latency.values())=={0},latency
# Recover each channel's delay from the input/output of a known ramp at wet=1.
c=Case('phase-ramp',stimulus='ramp',amount=1.,depth=.5,rate=.5);x=inputs(c);n=np.arange(len(x));period=ramp_period(FS);ir=np.where((n>int(.26*FS))&(n<len(n)-48)&(n%period>int(.023*FS))&(n%period<period-48))[0];paths={}
for v,b in BUNDLES.items():
 y=render(config(b,amount=1),x);paths[v]=(x[:,0,None].astype(float)-y)*(2*period)*(1000/FS)
base=paths['control-90'];new45=paths['phase-45'];new180=paths['phase-180']
phase=dict(max_45_left_vs_control_ms=float(np.max(abs(new45[ir,0]-base[ir,0]))),max_180_left_vs_control_ms=float(np.max(abs(new180[ir,0]-base[ir,0]))),max_180_sum_error_ms=float(np.max(abs(new180[ir,0]+new180[ir,1]-16))),max_45_formula_error_ms=float(np.max(abs(new45[ir,1]-(8+((base[ir,0]-8)+(base[ir,1]-8))/np.sqrt(2))))),max_180_right_change_ms=float(np.max(abs(new180[ir,1]-base[ir,1]))))
assert phase['max_180_right_change_ms']>1
assert max(phase['max_180_sum_error_ms'],phase['max_45_formula_error_ms'])<.04,phase
np.savez_compressed(R/'phase-plugin-trajectories.npz',sample_indices=ir[::24],control_90=base[ir[::24]],phase_45=new45[ir[::24]],phase_180=new180[ir[::24]])
# Hosted sine grid; separate full cycles and report channels, mono, sidebands.
n=np.arange(5*FS,dtype=float);rows=[]
for v,b in BUNDLES.items():
 p=config(b)
 for f in (20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300):
  x=.2*np.sin(2*np.pi*f*n/FS);y=render(p,np.column_stack([x,x]))[FS:].T;rows.append(dict(variant=v,amount=.5,depth=.5,rate_hz=.5,frequency_hz=f,**measure(y,f)))
with (R/'phase-plugin-bass.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
# Same 16-phase impulse timing proxy, with windows fitting the 2–14 ms tap range.
t=np.arange(-48,round(.035*FS))*1000/FS;pos=np.round((.27+np.arange(16)*.125)*FS).astype(int);x=np.zeros((round(2.4*FS),2));x[pos]=.25;ir=[]
for v,b in BUNDLES.items():
 y=render(config(b),x)
 for j,k in enumerate(pos):
  segment=y[k+np.arange(-48,round(.035*FS))];p=np.sum(segment**2,axis=1);mean=np.sum(p*t)/sum(p);ir.append(dict(variant=v,phase=j,spread_ms=float(np.sqrt(sum(p*(t-mean)**2)/sum(p))),energy_after_4ms_pct=float(100*p[t>=4].sum()/sum(p))))
with (R/'phase-plugin-impulses.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=ir[0]);w.writeheader();w.writerows(ir)
meta=dict(host=f'Pedalboard {pedalboard.__version__}',fs=FS,block=BLOCK,control_source='4f1b15cd683561e8a76e58191abe8a46c080441e',phase=phase,latency_os_off_samples=latency,unaffected_controls=ident,binary_sha256={v:hashlib.sha256((b/'Contents/x86_64-linux/Anamorph.so').read_bytes()).hexdigest() for v,b in BUNDLES.items()},note='Nonshipping scratch builds; no production source changes. No full regression or platform validation claimed.')
(R/'phase-plugin-results.json').write_text(json.dumps(meta,indent=2)+'\n')
print('24 unaffected + 3 endpoint/default controls bitwise identical; Mix-zero equals input; phase:',phase)
for v in BUNDLES:
 print(v,'60Hz mono dB',next(round(float(q['mid_mono_rms_db']),3) for q in rows if q['variant']==v and q['frequency_hz']==60),'median impulse spread ms',round(float(np.median([q['spread_ms'] for q in ir if q['variant']==v])),3))
