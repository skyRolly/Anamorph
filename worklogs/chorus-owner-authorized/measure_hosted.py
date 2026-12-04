#!/usr/bin/env python3
"""Hosted Linux VST3 comparative evidence; no production or listening acceptance.

Run with PYTHONPATH=/workspace/scratch/anamorph-chorus-07169286/host, after the
four exact-source snapshots are built in anamorph-chorus-owner-build/builds/.
"""
import csv, hashlib, json, sys, time
from pathlib import Path
import numpy as np
from scipy.signal import hilbert
import pedalboard
R=Path(__file__).resolve().parent
sys.path.insert(0,'/workspace/scratch/anamorph-chorus-phase-ii/worklogs/chorus-phase-ii')
from host_bass import open_plugin, FS, BLOCK
from prototypes import stimuli
B=Path('/workspace/scratch/anamorph-chorus-owner-build/builds')
BUNDLES={v:B/v/'Anamorph.vst3' for v in ('ref8','short4','side8','side4')}

def render(p,x):
 return p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(np.float64)
def config(b,amount=.5,depth=.5,algo='Chorus',style=None,ms=0.,mix=1.):
 p=open_plugin(b,amount,depth);p.widen_algorithm=algo;p.parameters['m_s_mode'].raw_value=ms;p.parameters['mix'].raw_value=mix
 if style:p.dimensional_style=style
 return p
def rms(x):return float(np.sqrt(np.mean(np.square(x))))
def db(x):return float(20*np.log10(max(float(x),1e-14)))
def metrics(x,y,f):
 xi=x[FS:]; y=y[FS:]; L,R=y.T; m=(L+R)/2;s=(L-R)/2; im=(xi[:,0]+xi[:,1])/2;ins=(xi[:,0]-xi[:,1])/2
 X=np.stack((L,R,m,s)); duration=len(L)/FS; fft=np.fft.rfft(X,axis=1); k=round(duration*f); e=abs(fft)**2; reach=round(duration*5); side=np.maximum(0,e[:,max(0,k-reach):k+reach+1].sum(axis=1)-e[:,k]); env=abs(hilbert(X[:3],axis=1))[:,FS//5:-FS//5]
 den=rms(xi[:,0]); mid=rms(m); intrinsic=rms(ins)
 return dict(left_db=db(rms(L)/den),right_db=db(rms(R)/max(rms(xi[:,1]),1e-14)),stereo_power_db=db(np.sqrt((rms(L)**2+rms(R)**2)/(rms(xi[:,0])**2+rms(xi[:,1])**2))),mono_db=db(mid/max(rms(im),1e-14)),side_vs_input_db=db(rms(s)/intrinsic) if intrinsic>1e-10 else '',side_mid_db=db(rms(s)/max(mid,1e-14)),min_l_envelope_db=db(np.min(env[0])/(den*np.sqrt(2))),min_r_envelope_db=db(np.min(env[1])/(max(rms(xi[:,1]),1e-14)*np.sqrt(2))),min_mono_envelope_db=db(np.min(env[2])/(max(rms(im),1e-14)*np.sqrt(2))),max_l_envelope_db=db(np.max(env[0])/(den*np.sqrt(2))),fundamental_l_db=db((2*abs(fft[0,k])/len(L))/(den*np.sqrt(2))),sideband_l_vs_fundamental_db=db(np.sqrt(side[0])/max(abs(fft[0,k]),1e-14)),correlation=float(np.corrcoef(L,R)[0,1]),mid_residual_peak=float(np.max(abs(m-im))))

def csvout(name,rows):
 with (R/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)

def main():
 now=time.monotonic(); n=np.arange(5*FS,dtype=np.float64); rows=[]; controls={}; latency={}; failures=[]
 source=stimuli()['noise']; source[:,1]=.575*source[:,1]+.23*np.roll(source[:,0],99)
 cases=[('Haas',None),('Velvet Noise',None)]+[('Dimensional',v) for v in ('Subtle','Classic','Wide','Lush')]
 for algo,style in cases:
  for ms in (0.,1.):
   for amount in (.25,.75):
    results={v:render(config(b,amount=amount,algo=algo,style=style,ms=ms),source).astype('<f4').tobytes() for v,b in BUNDLES.items()}
    key=f'{algo}/{style}/ms{ms}/amount{amount}';controls[key]={v:hashlib.sha256(s).hexdigest() for v,s in results.items()}
    if len(set(results.values()))!=1:failures.append(key)
 for label,kw in [('amount_zero',{'amount':0}),('mix_zero',{'mix':0}),('default',None)]:
  results={v:render(pedalboard.load_plugin(str(b)) if kw is None else config(b,**kw),source).astype('<f4').tobytes() for v,b in BUNDLES.items()}
  controls[label]={v:hashlib.sha256(s).hexdigest() for v,s in results.items()}
  if len(set(results.values()))!=1:failures.append(label)
  if label=='mix_zero' and results['ref8']!=source.astype('<f4').tobytes():failures.append('mix_zero_vs_input')
 for v,b in BUNDLES.items():
  p=config(b);render(p,np.zeros((4096,2)));latency[v]=int(p.reported_latency_samples)
 if len(set(latency.values()))!=1:failures.append('latency')
 csvout('host-controls.csv',[dict(case=k,**v) for k,v in controls.items()])
 print('unaffected/default/endpoint failures:',failures,'latency:',latency,flush=True)
 if failures:raise AssertionError(failures)
 dense=sorted(set(range(20,501,10))|{25,35,45,55,125,175,225,275})
 coarse=[20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300,400,500]
 # Dense defaults plus endpoints and extreme depths, mono and genuine stereo.
 settings=[(.5,.5,dense),(.25,.5,coarse),(.75,.5,coarse),(1.,0.,coarse),(1.,1.,coarse),(0.,.5,coarse)]
 for v,b in BUNDLES.items():
  for amount,depth,freqs in settings:
   p=config(b,amount=amount,depth=depth)
   for src in ('mono','stereo'):
    for f in freqs:
     q=.2*np.sin(2*np.pi*f*n/FS);r=q if src=='mono' else .15*np.sin(2*np.pi*f*n/FS+.7); x=np.column_stack((q,r)).astype(np.float32)
     y=render(p,x)
     if not np.isfinite(y).all():raise RuntimeError((v,amount,depth,src,f))
     rows.append(dict(candidate=v,amount=amount,depth=depth,rate_hz=.5,source=src,frequency_hz=f,**metrics(x.astype(float),y,f)))
   csvout('host-bass.csv',rows);print('completed',v,amount,depth,len(rows),'rows',flush=True)
 # Existing input-side negative controls, including an independently constructed
 # cancellation witness whose pre-signal is recovered from the hosted result.
 stereo=[]; f=80.; m=.2*np.sin(2*np.pi*f*n/FS); mono=np.column_stack((m,m)).astype(np.float32)
 for v,b in BUNDLES.items():
  p=config(b,amount=.5,depth=.5);ym=render(p,mono); generated=(ym[:,0]-ym[:,1])/2
  inputs={'mono':mono,'correlated':np.column_stack((m,.8*m)).astype(np.float32),'phase_offset':np.column_stack((m,.15*np.sin(2*np.pi*f*n/FS+.7))).astype(np.float32),'side_dominant':np.column_stack((.08*m,-.08*m)).astype(np.float32),'constructed_cancel':np.column_stack((m-generated,m+generated)).astype(np.float32)}
  for src,x in inputs.items():
   y=render(p,x);stereo.append(dict(candidate=v,source=src,frequency_hz=f,**metrics(x.astype(float),y,f)))
 csvout('host-stereo-controls.csv',stereo)
 # Direct/secondary response energy, including the HPF tail; 16 LFO phases.
 t=np.arange(-48,round(.050*FS))*1000/FS;pos=np.round((.27+np.arange(16)*.125)*FS).astype(int);x=np.zeros((round(2.4*FS),2));x[pos]=.25; ir=[]
 for v,b in BUNDLES.items():
  for amount in (.25,.5,.75):
   y=render(config(b,amount=amount),x)
   for j,k in enumerate(pos):
    seg=y[k+np.arange(-48,round(.050*FS))];power=np.sum(seg**2,axis=1);total=sum(power);mean=sum(power*t)/total
    ir.append(dict(candidate=v,amount=amount,phase=j,spread_ms=float(np.sqrt(sum(power*(t-mean)**2)/total)),energy_after_2ms_pct=float(100*sum(power[t>=2])/total),energy_after_4ms_pct=float(100*sum(power[t>=4])/total),energy_after_12ms_pct=float(100*sum(power[t>=12])/total)))
 csvout('host-impulses.csv',ir)
 meta=dict(host=f'Pedalboard {pedalboard.__version__}',sample_rate=FS,block=BLOCK,rate_hz=.5,window='1s warmup + 4s analysis (two nominal cycles); Hilbert excludes 0.2s edges',latency_os_off=latency,binary_sha256={v:hashlib.sha256((b/'Contents/x86_64-linux/Anamorph.so').read_bytes()).hexdigest() for v,b in BUNDLES.items()},seconds=time.monotonic()-now,note='Actual nonshipping hosted VST3 measurements; not subjective acceptance; only OS Off and 48 kHz for this grid. Amount zero is the parked identity.')
 (R/'host-provenance.json').write_text(json.dumps(meta,indent=2)+'\n')
 print('complete',len(rows),'bass rows;',len(ir),'impulses;',round(meta['seconds'],1),'seconds',flush=True)
if __name__=='__main__':main()
