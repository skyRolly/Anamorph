#!/usr/bin/env python3
"""Hosted VST3 vs guarded leaf model and owner captures; no arbitrary alignment."""
import argparse
import csv
import sys
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import numpy as np
from scipy import signal
import pedalboard

R=Path(__file__).resolve().parent
sys.path[:0]=[str(R.parent/'chorus-reference-v2'),str(R.parent/'chorus-reference-v0')]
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

def resolved_rate(bundle,rate,depth,mix):
    # Read the serialized physical host value; do not infer or fit timing.
    p=plugin(bundle,rate,depth,mix)
    outer=ET.fromstring(p.raw_state[8:].rstrip(b'\x00'))
    text=outer.find('IComponent').text
    count,data=text.split('.',1);out=bytearray(int(count))
    table='.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+'
    for i,char in enumerate(data):
        value=table.index(char);index,shift=divmod(i*6,8)
        if index<len(out):out[index]|=(value<<shift)&255
        if index+1<len(out) and shift>2:out[index+1]|=value>>(8-shift)
    match=re.search(rb'<PARAM id="chorusRate" value="([^"]+)"',bytes(out))
    if not match:raise ValueError('physical Chorus Rate missing from serialized host state')
    return float(match.group(1))

def render(bundle,x,fs,rate,depth,mix):
    p=plugin(bundle,rate,depth,mix)
    y=p.process(np.ascontiguousarray(x.T,dtype=np.float32),sample_rate=fs,buffer_size=128,reset=True).T.astype(float)
    return y,int(p.reported_latency_samples)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True);ap.add_argument('--rec-d',type=Path,required=True);a=ap.parse_args()
    rows=[]; spectral=[]; bass=[]
    with zipfile.ZipFile(a.rec_d) as z:
        for name,(dryname,fs,rate,depth,mix) in CASES.items():
            dry=get(z,dryname);ref=get(z,name);origin=capture_origin(first_nonzero(dry))
            actual_rate=resolved_rate(a.bundle,rate,depth,mix)
            model,_=guarded(dry,rate,depth,mix,origin,.5,'separate_read_slew',fs)
            resolved_model,_=guarded(dry,actual_rate,depth,mix,origin,.5,'separate_read_slew',fs)
            raw,lat=render(a.bundle,dry,fs,rate,depth,mix)
            controlled,lat2=render(a.bundle,dry[origin:],fs,rate,depth,mix)
            controlled=np.vstack((np.zeros((origin,2)),controlled))
            assert lat==lat2==0 and len(controlled)==len(ref)
            rows.append(dict(capture=name,sample_rate=fs,origin=origin,latency=lat,host_resolved_rate=actual_rate,
                hosted_vs_resolved_guarded_db=db(controlled[:-1]-resolved_model[:-1],resolved_model[:-1]),
                hosted_vs_guarded_db=db(controlled[:-1]-model[:-1],model[:-1]),
                hosted_vs_reference_controlled_db=db(controlled[:-1]-ref[:-1],ref[:-1]),
                hosted_vs_reference_unaligned_db=db(raw[:-1]-ref[:-1],ref[:-1]),
                left_vs_resolved_model_db=db(controlled[:-1,0]-resolved_model[:-1,0],resolved_model[:-1,0]),
                right_vs_resolved_model_db=db(controlled[:-1,1]-resolved_model[:-1,1],resolved_model[:-1,1]),
                mono_vs_reference_db=db(np.mean(controlled[:-1]-ref[:-1],axis=1),np.mean(ref[:-1],axis=1)),
                max_model_residual_requested=float(np.max(np.abs(controlled[:-1]-model[:-1]))),
                max_model_residual_resolved=float(np.max(np.abs(controlled[:-1]-resolved_model[:-1]))),
                max_reference_residual=float(np.max(np.abs(controlled[:-1]-ref[:-1])))))
            if name.startswith('V'):
                for ch in (0,1):
                    f,ps=signal.welch(ref[:,ch],fs=fs,nperseg=4096)
                    _,pe=signal.welch(controlled[:,ch]-ref[:,ch],fs=fs,nperseg=4096)
                    for lo,hi in ((20,200),(200,2000),(2000,10000),(10000,fs/2)):
                        band=(f>=lo)&(f<hi);den=float(np.sum(ps[band]));num=float(np.sum(pe[band]))
                        spectral.append(dict(capture=name,channel=ch,lo_hz=lo,hi_hz=hi,
                          relative_residual_db=10*np.log10(num/den) if den>0 and num>0 else float('nan')))
            if name=='V08':
                with (R.parent/'chorus-reference-v2'/'rec-d-bass.csv').open() as input_file:
                    for row in csv.DictReader(input_file):
                        start=int(row['start']);end=int(row['end_exclusive'])
                        x=dry[start:end];yy=controlled[start:end];zz=ref[start:end]
                        bass.append(dict(frequency_hz=row['frequency_hz'],start=start,end=end,
                          plugin_stereo_db=db(yy,x),reference_stereo_db=db(zz,x),
                          plugin_mono_db=db(np.mean(yy,axis=1),np.mean(x,axis=1)),
                          reference_mono_db=db(np.mean(zz,axis=1),np.mean(x,axis=1))))
            print(rows[-1],flush=True)
    for filename,data in [('hosted-reference.csv',rows),('hosted-residual-spectra.csv',spectral),('hosted-bass.csv',bass)]:
        with (R/filename).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
if __name__=='__main__':main()
