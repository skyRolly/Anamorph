#!/usr/bin/env python3
"""Hosted VST3 vs guarded leaf model and owner captures; no arbitrary alignment."""
import argparse
import csv
import sys
import zipfile
from pathlib import Path
import numpy as np
import pedalboard

R=Path(__file__).resolve().parent
sys.path[:0]=[str(R.parent/'logic-reference-v2'),str(R.parent/'logic-reference-v0')]
from analyze_captures import wavread, capture_origin, first_nonzero, db
from guarded_control import guarded

CASES={'S03':('S01',48000,.5,.5,1.),'S07':('S05',96000,.5,.5,1.),
       'V02':('V01',44100,.5,.5,1.),'V03':('V01',44100,5.,.5,1.),
       'V05':('V04',44100,.5,.5,1.),'V06':('V04',44100,5.,.5,1.),
       'V08':('V07',44100,.5,.5,.5),'V10':('V09',44100,.5,.5,.5)}


def get(z,name):return wavread(z.read(name+'.wav'))[2]

def plugin(bundle,rate,depth,mix):
    p=pedalboard.load_plugin(str(bundle));p.widen_algorithm='Chorus'
    raw_rate=((rate-.05)/4.95)**.4
    params={'advanced_mode':1.,'amount':mix,'chorus_depth':depth,'chorus_rate':raw_rate,
            'mix':1.,'width':.5,'m_s_mode':0.,'multiband_enable':0.}
    for name,val in params.items():
        p.parameters[name].raw_value=val
        if abs(p.parameters[name].raw_value-val)>1e-4:raise ValueError((name,val,p.parameters[name].raw_value))
    return p

def render(bundle,x,fs,rate,depth,mix):
    p=plugin(bundle,rate,depth,mix)
    y=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=fs,buffer_size=128,reset=True).T.astype(float)
    return y,int(p.reported_latency_samples)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True);ap.add_argument('--rec-d',type=Path,required=True);a=ap.parse_args()
    rows=[]
    with zipfile.ZipFile(a.rec_d) as z:
        for name,(dryname,fs,rate,depth,mix) in CASES.items():
            dry=get(z,dryname);ref=get(z,name);origin=capture_origin(first_nonzero(dry))
            model,_=guarded(dry,rate,depth,mix,origin,.5,'separate_read_slew',fs)
            raw,lat=render(a.bundle,dry,fs,rate,depth,mix)
            controlled,lat2=render(a.bundle,dry[origin:],fs,rate,depth,mix)
            controlled=np.vstack((np.zeros((origin,2)),controlled))
            assert lat==lat2==0 and len(controlled)==len(ref)
            rows.append(dict(capture=name,sample_rate=fs,origin=origin,latency=lat,
                hosted_vs_guarded_db=db(controlled[:-1]-model[:-1],model[:-1]),
                hosted_vs_logic_controlled_db=db(controlled[:-1]-ref[:-1],ref[:-1]),
                hosted_vs_logic_unaligned_db=db(raw[:-1]-ref[:-1],ref[:-1]),
                max_model_residual=float(np.max(np.abs(controlled[:-1]-model[:-1])))))
            print(rows[-1],flush=True)
    with (R/'hosted-reference.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
