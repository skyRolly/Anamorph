#!/usr/bin/env python3
"""Generate diagnostic WAVs from actual hosted VST3s, not offline models.

No result authorizes installation or production use.  All generated source
signals are synthetic; external reference output comes from the owner's retained Rec_D.
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import wave
import zipfile
from pathlib import Path
import numpy as np
import pedalboard

R=Path(__file__).resolve().parent
sys.path[:0]=[str(R),str(R.parent/'chorus-temporal-fusion'),str(R.parent/'chorus-reference-v2')]
from hosted_validation import plugin, render
from models import stimuli,k_power,SR
from analyze_captures import wavread,first_nonzero,capture_origin


def wav(path,x,fs):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 1: raise ValueError('nonfinite or clipped render')
    q=np.rint(np.asarray(x)*8388607).astype(np.int32).reshape(-1)
    b=((q[:,None]>>[0,8,16])&255).astype(np.uint8)
    with wave.open(str(path),'wb') as f:
        f.setparams((2,3,fs,len(x),'NONE','not compressed'));f.writeframes(b.tobytes())

def power(x):return float(sum(k_power(x)))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True)
    ap.add_argument('--ref8',type=Path,required=True);ap.add_argument('--original',type=Path,required=True)
    ap.add_argument('--rec-d',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    variants={'original14':a.original,'ref8':a.ref8,'lrv2':a.candidate}
    source=stimuli();source.pop('noise',None)
    source['stereo-ensemble']=.55*source['stereo-pad']+source['keys-pluck']*[.8,.33]+source['percussion']*[.35,.78]
    t=np.arange(4*SR)/SR
    source['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
    source['sustained-subbass']=np.column_stack((.12*np.sin(2*np.pi*35*t)+.03*np.sin(2*np.pi*55*t),.10*np.sin(2*np.pi*35*t+.6)+.025*np.sin(2*np.pi*55*t+.2)))*np.minimum(t[:,None]*8,1)
    source['kick-and-bass']=source['sustained-subbass']*.7
    for h in (.18,.66,1.17,1.64,2.13,2.61,3.1,3.6):
        d=np.maximum(t-h,0);s=.17*np.sin(2*np.pi*(51*d+1.2*(1-np.exp(-45*d))))*(t>=h)*np.exp(-25*d)
        source['kick-and-bass']+=np.column_stack((s,.8*np.roll(s,7)))
    rows=[]
    for name,x in source.items():
        x=np.vstack((np.zeros((SR,2)),x)).astype(np.float32)
        out={key:render(path,x,SR,.5,.5,.5)[0][SR:] for key,path in variants.items()}
        gains={key:np.sqrt(power(out['ref8'])/max(power(y),1e-30)) for key,y in out.items()}
        trim=min(1.,.90/max(np.max(np.abs(y))*max(1.,gains[key]) for key,y in out.items()))
        for key,y in out.items():
            for mode,gain in [('identical-settings',1.),('k-power-matched',gains[key])]:
                path=Path(mode)/name/(key+'.wav');wav(a.output/path,y*gain*trim,SR)
                rows.append(dict(file=str(path),source=name,candidate=key,amount=.5,depth=.5,rate=.5,
                                 level_gain_db=20*np.log10(gain),common_headroom_db=20*np.log10(trim)))
        print('rendered',name,flush=True)
    with zipfile.ZipFile(a.rec_d) as z:
        dry=wavread(z.read('V09.wav'))[2];reference=wavread(z.read('V10.wav'))[2]
        origin=capture_origin(first_nonzero(dry));out,_=render(a.candidate,dry[origin:],44100,.5,.5,.5)
        out=np.vstack((np.zeros((origin,2)),out));trim=min(1.,.9/max(np.max(abs(out)),np.max(abs(reference))))
        wav(a.output/'chorus-reference'/'Reference-V10.wav',reference*trim,44100)
        wav(a.output/'chorus-reference'/'LRV2-controlled-origin-V10.wav',out*trim,44100)
        rows.append(dict(file='chorus-reference/LRV2-controlled-origin-V10.wav',source='owner V09',candidate='lrv2',amount=.5,depth=.5,rate=.5,level_gain_db=0,common_headroom_db=20*np.log10(trim)))
    with (a.output/'manifest.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    (a.output/'README.txt').write_text('UNSUPPORTED NONSHIPPING diagnostic renders only; not Level 5 acceptance.\n'
      'Actual Linux VST3 host, OS Off, Amount/Depth .5, Rate .5 Hz, global Mix 100%.\n'
      'Synthetic patches are roles rather than recorded instruments. Identical-setting\n'
      'files have a common trim; matched files use K-weighted power, not perceived\n'
      'loudness or width. external reference V10 is the owner recording at a controlled capture\n'
      'origin; no per-file gain or phase fit. See manifest and source provenance.\n')
    metadata={}
    for key,bundle in variants.items():
        binary=bundle/'Contents/x86_64-linux/Anamorph.so'
        metadata[key]={'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
          'toolchain_section':subprocess.check_output(['readelf','-p','.comment',str(binary)],text=True)}
    metadata['note']='LRV2 uses local GCC 14; the retained original14 and REF8 binaries include Clang 22. These are hosted comparisons, not same-toolchain bit-identity controls.'
    metadata['candidate_source_commit']=None
    metadata['checkout_revision']=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    metadata['reference_rec_d_sha256']=hashlib.sha256(a.rec_d.read_bytes()).hexdigest()
    (a.output/'provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
    archive=a.output.parent/'LRV2-G50-Hosted-Diagnostic-WAVs.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(a.output.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(a.output))
    print('archive',archive,'sha256',hashlib.sha256(archive.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
