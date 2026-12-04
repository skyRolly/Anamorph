#!/usr/bin/env python3
"""Render blind and labeled comparisons using actual hosted experimental VST3s.

The two Side candidates are authorized research builds, not production plugins.
"""
import csv, random, sys, zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy import signal, optimize
R=Path(__file__).resolve().parent
sys.path[:0]=['/workspace/scratch/anamorph-chorus-phase-ii/worklogs/chorus-temporal-fusion','/workspace/scratch/anamorph-chorus-phase-ii/worklogs/chorus-phase-ii']
from models import stimuli,k_power,K_WEIGHTING
from make_audition import wav
from measure_hosted import BUNDLES,config,render,FS

out=Path('/workspace/scratch/anamorph-chorus-owner-build/audition')
out.mkdir(parents=True,exist_ok=True)
pre=FS
src=stimuli();src.pop('noise',None)
src['stereo-ensemble']=src['stereo-pad']*.55+src['keys-pluck']*[.8,.33]+src['percussion']*[.35,.78]
t=np.arange(4*FS)/FS
src['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
src['sustained-subbass']=np.column_stack((.12*np.sin(2*np.pi*35*t)+.03*np.sin(2*np.pi*55*t),.10*np.sin(2*np.pi*35*t+.6)+.025*np.sin(2*np.pi*55*t+.2)))*np.minimum(t[:,None]*8,1)
src['kick-and-bass']=src['sustained-subbass']*.7
for h in (.18,.66,1.17,1.64,2.13,2.61,3.1,3.6):
 d=np.maximum(t-h,0);e=(t>=h)*np.exp(-25*d);s=.17*np.sin(2*np.pi*(51*d+1.2*(1-np.exp(-45*d))))*e;src['kick-and-bass']+=np.column_stack((s,.8*np.roll(s,7)))
piano=np.zeros((len(t),2))
for at,base in ((.16,130.81),(.62,196),(.98,246.94),(1.48,261.63),(2.04,164.81),(2.45,220),(2.91,293.66),(3.37,196)):
 d=np.maximum(t-at,0);env=(t>=at)*(1-np.exp(-600*d))
 for h in range(1,10):
  w=.11/(h**1.2)*env*np.exp(-d*(1.5+.45*h));p=2*np.pi*h*base*np.sqrt(1+.0006*h*h)*d;piano[:,0]+=w*np.sin(p);piano[:,1]+=.92*w*np.sin(p+.04*h)
src['piano-like']=piano

def power(y):return float(sum(k_power(y)))
def width(y):
 p=k_power(y);return float(p[1]/max(p[0],1e-30))
def ms(y):return np.column_stack(((y[:,0]+y[:,1])/2,(y[:,0]-y[:,1])/2))
def solve(dry,e,target):
 a=signal.sosfilt(K_WEIGHTING,ms(dry),axis=0);b=signal.sosfilt(K_WEIGHTING,ms(e),axis=0)
 c=(np.mean(a*a,axis=0),2*np.mean(a*b,axis=0),np.mean(b*b,axis=0))
 poly=np.trim_zeros([c[2][1]-target*c[2][0],c[1][1]-target*c[1][0],c[0][1]-target*c[0][0]],'f');roots=np.roots(poly) if len(poly)>1 else []
 valid=[float(z.real) for z in roots if abs(z.imag)<1e-8 and 0<=z.real<=1]
 def err(v):return abs(10*np.log10(max(width(dry+v*e),1e-30)/max(target,1e-30)))
 if valid:return min(valid,key=lambda q:abs(q-.5)),True
 opt=optimize.minimize_scalar(err,bounds=(0,1),method='bounded');return min((0.,1.,float(opt.x)),key=err),False

def csvout(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
def archive(tree,name):
 with zipfile.ZipFile(out/name,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for p in sorted(tree.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(tree))

def main():
 with TemporaryDirectory(prefix='render-',dir=out) as staging:
  render_audition(Path(staging))

def render_audition(staging):
 labeled=staging/'labelled';blind=staging/'blind';widthdir=staging/'width';rng=random.Random(20261203);key=[];manifest=[];widthrows=[];trial=0
 pairs=[('ref8','short4'),('ref8','side8'),('short4','side4'),('side8','side4')]
 for name,clip in src.items():
  z=np.vstack([np.zeros((pre,2)),clip]).astype(np.float32);outputs={v:render(config(b),z)[pre:] for v,b in BUNDLES.items()}
  gains={v:np.sqrt(power(outputs['ref8'])/max(power(y),1e-30)) for v,y in outputs.items()};head=min(1.,.95/max(float(np.max(abs(y)))*max(1.,gains[v]) for v,y in outputs.items()))
  for v,y in outputs.items():
   for mode,g in (('identical-settings',1.),('level-matched',gains[v])):
    path=Path(mode)/name/(v+'.wav');wav(labeled/path,y*g*head);manifest.append(dict(file=str(path),source=name,candidate=v,amount=.5,depth=.5,rate=.5,level_gain_db=20*np.log10(g),common_headroom_db=20*np.log10(head)))
  for a,b in pairs:
   # Solve width against an actually rendered Amount=0 and Amount=1, then
   # re-render the chosen Amount through the actual plugin (not an offline mix).
   y0=render(config(BUNDLES[b],amount=0),z)[pre:];y1=render(config(BUNDLES[b],amount=1),z)[pre:];target=width(outputs[a]);amt,possible=solve(y0,y1-y0,target);matched=render(config(BUNDLES[b],amount=amt),z)[pre:];res=10*np.log10(max(width(matched),1e-30)/max(target,1e-30));gain=np.sqrt(power(outputs[a])/max(power(matched),1e-30));wh=min(1.,.95/max(np.max(abs(outputs[a])),np.max(abs(matched))*gain));prefix=f'{a}-vs-{b}'
   wav(widthdir/name/prefix/(a+'.wav'),outputs[a]*wh);wav(widthdir/name/prefix/(('MATCHED-' if possible and abs(res)<.25 else 'UNMATCHED-')+b+'.wav'),matched*gain*wh)
   widthrows.append(dict(source=name,comparison=prefix,candidate_amount=amt,root_exists=possible,actual_residual_db=res,level_gain_db=20*np.log10(gain),common_headroom_db=20*np.log10(wh)))
   if name in ('percussion','piano-like','voice-like','kick-and-bass'):
    trial+=1;order=[a,b];rng.shuffle(order)
    for letter,v in zip(('A','B'),order):
     path=Path(f'trial-{trial:02}')/(letter+'.wav');wav(blind/path,outputs[v]*gains[v]*head);key.append(dict(file=str(path),source=name,candidate=v,comparison=prefix))
  print('rendered',name,flush=True)
 csvout(labeled/'manifest.csv',manifest);csvout(out/'width-results.csv',widthrows);csvout(widthdir/'width-results.csv',widthrows);csvout(R/'blind-key.csv',key)
 (labeled/'README.txt').write_text('Actual hosted Linux VST3 outputs, nonshipping research only. All sources synthetic; not live musical recordings. 48 kHz stereo PCM24; Amount 50%, Depth 50%, Rate 0.5 Hz, Mix 100%, OS off. Identical-settings share one headroom trim. Level-matched adds K-weighted power matching to REF8, not loudness or width equivalence. Manifest records every gain. No acceptance or ranking is implied.\n')
 (blind/'README.txt').write_text('Actual hosted Linux VST3 outputs, randomized level-matched A/B trials. The separate answer key is not in this archive. Match is K-weighted power only; no width match. All sources synthetic. No winner is selected.\n')
 (widthdir/'README.txt').write_text('Actual hosted VST3 re-renders. Amount was solved on a 0–1 range to match the reference K-weighted Side/Mid ratio, then rendered through the plugin and level matched. UNMATCHED files are retained when no exact root was found or actual residual exceeded 0.25 dB. Width metric is not perceived width, especially for bass. See width-results.csv.\n')
 for tree,name in ((labeled,'Actual-VST3-Labeled.zip'),(blind,'Actual-VST3-Blind.zip'),(widthdir,'Actual-VST3-Width.zip')):archive(tree,name)
 print('created',len(manifest),'labelled files;',len(widthrows),'width comparisons;',trial,'blind pairs',flush=True)
if __name__=='__main__':main()
