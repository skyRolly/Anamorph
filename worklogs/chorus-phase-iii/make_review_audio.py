#!/usr/bin/env python3
"""Review-only WAVs: unmodified hosted references and visibly labeled offline models.
No dynamic/filter candidate is built into or claimed to be an actual plugin.
"""
from pathlib import Path
import csv,os,random,sys,zipfile
import numpy as np
from scipy import signal,optimize
R=Path(__file__).resolve().parent
sys.path[:0]=[str(R.parent/'chorus-temporal-fusion'),str(R.parent/'chorus-phase-ii')]
from models import stimuli,read_at,k_power,K_WEIGHTING
from host_bass import BUNDLES,open_plugin,FS,BLOCK
from make_audition import wav
from clock_reference import clock
from split_review_audio import split_labelled_tree

DURATION=4;pre=FS
src=stimuli();src.pop('noise',None)
src['stereo-ensemble']=src['stereo-pad']*.55+src['keys-pluck']*[.8,.33]+src['percussion']*[.35,.78]
t=np.arange(DURATION*FS)/FS
src['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
src['sustained-subbass']=np.column_stack((.12*np.sin(2*np.pi*35*t)+.03*np.sin(2*np.pi*55*t),.10*np.sin(2*np.pi*35*t+.6)+.025*np.sin(2*np.pi*55*t+.2)))*np.minimum(t[:,None]*8,1)
src['kick-and-bass']=src['sustained-subbass']*.7
for h in (.18,.66,1.17,1.64,2.13,2.61,3.1,3.6):
 d=np.maximum(t-h,0);e=(t>=h)*np.exp(-25*d);s=.17*np.sin(2*np.pi*(51*d+1.2*(1-np.exp(-45*d))))*e;src['kick-and-bass']+=np.column_stack((s,.8*np.roll(s,7)))
piano=np.zeros((len(t),2))
for at,base in ((.16,130.81),(.62,196),(.98,246.94),(1.48,261.63),(2.04,164.81),(2.45,220),(2.91,293.66),(3.37,196)):
 d=np.maximum(t-at,0);env=(t>=at)*(1-np.exp(-600*d));
 for h in range(1,10):
  w=.11/(h**1.2)*env*np.exp(-d*(1.5+.45*h));p=2*np.pi*h*base*np.sqrt(1+.0006*h*h)*d;piano[:,0]+=w*np.sin(p);piano[:,1]+=.92*w*np.sin(p+.04*h)
src['piano-like']=piano

def wet_model(x,sine,cosine,dynamic=False,phase180=False):
 # Match the existing plugin's float phase clock, including its known precision
 # behavior; no clock fix is folded into one side of this comparison.
 n=np.arange(len(x));excursion=3. if dynamic else 3.5;centre=6. if dynamic else 8.
 delays=np.column_stack((centre+excursion*sine,centre+excursion*(-sine if phase180 else cosine)))
 if dynamic and np.max(abs(np.diff(delays,axis=0)))*FS/1000>.04:raise AssertionError('steady default would activate the research slope cap')
 return np.column_stack([read_at(x[:,c],n-delays[:,c]*FS/1000) for c in (0,1)])
def k(y):return float(sum(k_power(y)))
def ms(y):return np.column_stack(((y[:,0]+y[:,1])/2,(y[:,0]-y[:,1])/2))
def coeff(x,e):
 a=signal.sosfilt(K_WEIGHTING,ms(x),axis=0);b=signal.sosfilt(K_WEIGHTING,ms(e),axis=0)
 return np.mean(a*a,axis=0),2*np.mean(a*b,axis=0),np.mean(b*b,axis=0)
def powers(c,a):return c[0]+a*c[1]+a*a*c[2]
def width_ratio(y):
 p=k_power(y);return float(p[1]/max(p[0],1e-30))
def solve_width(x,e,target):
 c=coeff(x,e);p=[c[2][1]-target*c[2][0],c[1][1]-target*c[1][0],c[0][1]-target*c[0][0]];poly=np.trim_zeros(p,'f');roots=np.roots(poly) if len(poly)>1 else []
 valid=[float(z.real) for z in roots if abs(z.imag)<1e-8 and 0<=z.real<=1]
 if valid:a=min(valid,key=lambda q:abs(q-.5));matched=True
 else:
  def err(a):
   v=powers(c,a);return abs(10*np.log10(max(v[1],1e-30)/max(v[0],1e-30)/max(target,1e-30)))
  q=optimize.minimize_scalar(err,bounds=(0,1),method='bounded');candidates=[0.,1.,float(q.x)];a=min(candidates,key=err);matched=False
 v=powers(c,a);residual=float(10*np.log10(max(v[1],1e-30)/max(v[0],1e-30)/max(target,1e-30)))
 return a,matched,residual

def archive(tree,name):
 with zipfile.ZipFile(R/name,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for p in sorted(tree.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(tree))

def main():
 labelled=R/'review-labelled';width=R/'review-width';blind=R/'review-blind';rows=[];widthrows=[];key=[];trialrows=[];rng=random.Random(20261203);trial=0
 for name,clip in src.items():
  x=np.vstack([np.zeros((pre,2)),clip]).astype(np.float32).astype(float);r={}
  for c,b in BUNDLES.items():
   p=open_plugin(b,.5,.5);r['host-'+c+'ms']=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float)[pre:]
  p=open_plugin(BUNDLES['8'],1.,.5);wetHost=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=FS,buffer_size=BLOCK,reset=True).T.astype(float)
  sine,cosine=clock(len(x),FS,.5,BLOCK)
  wet8=wet_model(x,sine,cosine);wetDyn=wet_model(x,sine,cosine,True);wet180=wet_model(x,sine,cosine,True,True);sos=signal.butter(1,100,'highpass',fs=FS,output='sos')
  e={'model8':wet8-x,'DYN90':wetDyn-x,'host-plus-offline-LF90':signal.sosfilt(sos,wetHost-x,axis=0),'COMB90':signal.sosfilt(sos,wetDyn-x,axis=0),'COMB180':signal.sosfilt(sos,wet180-x,axis=0)}
  dry=x[pre:];e={name:v[pre:] for name,v in e.items()}
  for v in ('model8','DYN90','COMB90','COMB180'):r['offline-'+v]=dry+.5*e[v]
  r['hybrid-host-plus-offline-LF90']=dry+.5*e['host-plus-offline-LF90']
  gains={v:np.sqrt(k(r['host-8ms' if v.startswith(('host-','hybrid-')) else 'offline-model8'])/max(k(y),1e-30)) for v,y in r.items()}
  peak=max(float(np.max(abs(y)))*max(1.,gains[v]) for v,y in r.items());head=min(1.,.95/peak)
  for v,y in r.items():
   for style,g in (('identical-settings',1.),('k-level-matched',gains[v])):
    path=Path(style)/name/(v+'.wav');wav(labelled/path,y*g*head)
    rows.append(dict(file=str(path),source=name,variant=v,amount=.5,depth=.5,rate_hz=.5,match=style,matching_gain_db=20*np.log10(g),common_headroom_db=20*np.log10(head),scope='actual unchanged VST3' if v.startswith('host-') else 'VST3 plus external offline filter' if v.startswith('hybrid-') else 'offline mathematical model'))
  # Always include both controls, and explicitly retain best-effort unmatched variants.
  wr={'baseline-model8':r['offline-model8'],'baseline-host8':r['host-8ms']};provisional=[]
  for variant in ('DYN90','host-plus-offline-LF90','COMB90','COMB180'):
   ref=r['host-8ms' if variant=='host-plus-offline-LF90' else 'offline-model8'];a,matched,res=solve_width(dry,e[variant],width_ratio(ref));y=dry+a*e[variant];g=np.sqrt(k(ref)/max(k(y),1e-30));y*=g
   wr[('matched-' if matched else 'UNMATCHED-')+variant]=y;provisional.append(dict(source=name,variant=variant,baseline='host-8ms' if variant=='host-plus-offline-LF90' else 'offline-model8',amount=a,matched=matched,side_mid_residual_db=res,k_gain_db=20*np.log10(g)))
  peak=max(float(np.max(abs(y))) for y in wr.values());whead=min(1.,.95/peak)
  for variant,y in wr.items():wav(width/name/(variant+'.wav'),y*whead)
  for row in provisional:row['common_headroom_db']=20*np.log10(whead);widthrows.append(row)
  if name in ('percussion','piano-like','voice-like','kick-and-bass'):
   comparisons=[('host-8ms','hybrid-host-plus-offline-LF90'),('offline-model8','offline-DYN90'),('offline-COMB90','offline-COMB180')]
   for a,b in comparisons:
    trial+=1;order=[a,b];rng.shuffle(order)
    for letter,v in zip(('A','B'),order):
     path=Path(f'trial-{trial:02}')/(letter+'.wav');wav(blind/path,r[v]*gains[v]*head);key.append(dict(file=str(path),source=name,variant=v,comparison=f'{a} vs {b}'))
    trialrows.append(dict(trial=trial,source=name,scope='actual reference + external filter' if a.startswith('host-') else 'offline models only'))
  print('rendered',name,flush=True)
 for path,items in ((labelled/'manifest.csv',rows),(R/'review-width-match.csv',widthrows),(R/'review-blind-key.csv',key),(blind/'trials.csv',trialrows)):
  path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
 (labelled/'README.txt').write_text('REVIEW PROXIES, NOT NEW PLUGIN CANDIDATES. host-14ms/9ms/8ms are unmodified actual hosted VST3s. hybrid-host-plus-offline-LF90 is the unmodified 8 ms full-wet VST3 followed by an external offline 100 Hz filter on (wet-dry), mixed after filtering. All offline-* files are standalone mathematical delay/filter models using a reproduction of the current plugin float clock, not hosted implementations. Do not treat comparisons across these paths as proof of an internal plugin behavior. Inputs are synthetic, including piano-like and voice-like sounds. 48 kHz stereo 24-bit; Amount .5, Depth .5, Rate .5, Mix 1, OS Off. identical-settings uses common headroom only; k-level-matched matches K-weighted total level within host/model groups, not perceived loudness or width. See manifest for gains.\n')
 (width/'README.txt').write_text('OFFLINE WIDTH-MATCH PROXIES. Baselines are always present, including bass. Each candidate Amount was solved within 0..1 to match the corresponding baseline K-weighted Side/Mid and then total K-weighted level; the model candidates use baseline-model8, and the host-plus-filter proxy uses baseline-host8. Files prefixed UNMATCHED are best-effort cases where no exact width solution exists; they are deliberately retained. K-weighted Side/Mid is not perceived width, especially in sub-bass. See separate review-width-match.csv. No production plugin candidate or acceptance is implied.\n')
 (blind/'README.txt').write_text('REVIEW PROXIES ONLY. Twelve level-matched pairs: four unmodified hosted 8 ms vs that host plus an external offline filter; four offline fixed-8 vs offline dynamic90; four offline combined90 vs offline combined180. These are not actual modified-plugin builds. The answer key is a separate file. Listen for bass/width tradeoffs as well as fusion; no winner is preselected.\n')
 split_labelled_tree(labelled);archive(width,'PhaseIII-Width-Matched-Review-Proxies.zip');archive(blind,'PhaseIII-Blind-Review-Proxies.zip')
 print('created',len(rows),'labeled files,',len(widthrows),'width cases,',trial,'blind trials')
if __name__=='__main__':main()
