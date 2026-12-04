#!/usr/bin/env python3
"""Verify owner recordings and compare V1/V2 with no per-file fitting."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import struct
import warnings
import zipfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from chorus_reference_v12 import Config, capture_origin, render, trajectories

ROOT=Path(__file__).resolve().parent
V0=ROOT.parent/'chorus-reference-v0'
INPUTS=Path(os.environ.get('CHORUS_REFERENCE_INPUTS',
    '/workspace/scratch/chorus-reference-deliverables/measurement-inputs'))
C_SETTINGS={
 'M01':(0,0,0),'M02':(0,0,1),'M03':(.5,.1,1),'M04':(.5,.25,1),
 'M05':(.5,.5,1),'M06':(.5,.75,1),'M07':(.5,1,1),'M08':(1,.5,1),
 'M09':(5,.5,1),'M10':(5,1,1),'M11':(.5,.5,.5),'M12':(.5,.5,1)}
B_SETTINGS={'L01':(0,0,0),'L02':(0,0,1),'L03':(0,.5,1),'L04':(.5,0,1),
 'L05':(.5,.25,1),'L06':(.5,.5,1),'L07':(.5,1,1),'L08':(1,.5,1),
 'L09':(5,.5,1),'L10':(.5,.5,.5)}
D_SETTINGS={'S01':(48000,0,0,0),'S02':(48000,0,0,1),'S03':(48000,.5,.5,1),
 'S04':(48000,5,.5,1),'S05':(96000,0,0,0),'S06':(96000,0,0,1),
 'S07':(96000,.5,.5,1),'S08':(96000,5,.5,1)}
V_SETTINGS={'V01':('sine-997Hz.wav',.5,.5,0),'V02':('sine-997Hz.wav',.5,.5,1),
 'V03':('sine-997Hz.wav',5,.5,1),'V04':('noise-dual-mono.wav',.5,.5,0),
 'V05':('noise-dual-mono.wav',.5,.5,1),'V06':('noise-dual-mono.wav',5,.5,1),
 'V07':('bass-20-to-500Hz.wav',.5,.5,0),'V08':('bass-20-to-500Hz.wav',.5,.5,.5),
 'V09':('synthetic-stereo-musical.wav',.5,.5,0),'V10':('synthetic-stereo-musical.wav',.5,.5,.5)}


def sha(b):return hashlib.sha256(b).hexdigest()


def riff_data(b):
    assert b[:4]==b'RIFF' and b[8:12]==b'WAVE'
    pos=12
    while pos+8<=len(b):
        name=b[pos:pos+4];size=struct.unpack_from('<I',b,pos+4)[0];pos+=8
        if pos+size>len(b):raise ValueError('truncated RIFF')
        if name==b'data':return b[pos:pos+size]
        pos+=size+(size&1)
    raise ValueError('missing data chunk')


def wavread(b):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',wavfile.WavFileWarning)
        fs,x=wavfile.read(io.BytesIO(b))
    if x.ndim!=2 or x.shape[1]!=2:raise ValueError('expected stereo')
    if x.dtype==np.int32:decoded=x.astype(np.float64)/2**31 # 24-bit PCM left-justified
    elif x.dtype==np.float32:decoded=x.astype(np.float64)
    else:raise ValueError('unsupported encoding '+str(x.dtype))
    return fs,x,decoded


def read_archive(path):
    result={}; fingerprints={}
    with zipfile.ZipFile(path) as z:
        for entry in z.infolist():
            if entry.is_dir() or not entry.filename.lower().endswith('.wav'):continue
            name=Path(entry.filename).stem
            if name in result:raise ValueError('duplicate WAV name '+name)
            content=z.read(entry);fs,raw,x=wavread(content)
            result[name]=(fs,x)
            fingerprints[name]=dict(archive_member=entry.filename,wav_sha256=sha(content),
              raw_data_sha256=sha(riff_data(content)),decoded_array_sha256=sha(raw.astype(raw.dtype.newbyteorder('<'),copy=False).tobytes()),
              array_dtype=str(raw.dtype),sample_rate=fs,frames=len(raw),channels=2)
    return result,dict(archive_sha256=sha(path.read_bytes()),files=fingerprints)


def read_input(p):
    fs,raw,x=wavread(p.read_bytes());return fs,x


def rms(x):return float(np.sqrt(np.mean(np.square(x,dtype=np.float64))))
def db(e,x):
    a,b=rms(e),rms(x)
    return -math.inf if a==0 and b else 20*math.log10(a/b) if a and b else math.nan


def first_nonzero(x):
    q=np.flatnonzero(np.any(x!=0,axis=1))
    return int(q[0]) if len(q) else None


def write_csv(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)


def compare_case(name,dry,actual,rate,intensity,mix,origin,cfg,dataset,events=None):
    out=render(dry,rate,intensity,mix,origin,cfg)
    delta=out-actual
    row=dict(dataset=dataset,file=name,rate_hz=rate,intensity=intensity,mix=mix,fs=cfg.sample_rate,
      origin=origin,model=cfg.model,control=cfg.control,base_rule=cfg.base_rule,range_rule=cfg.range_rule,
      interpolation=cfg.interpolation,smoothing=cfg.smoothing_placement,
      relative_rms_db=db(delta,actual),left_relative_rms_db=db(delta[:,0],actual[:,0]),
      right_relative_rms_db=db(delta[:,1],actual[:,1]),peak_abs_residual=float(np.max(abs(delta))),
      rms_reference=rms(actual),rms_model=rms(out))
    erows=[]
    if events is not None and mix>0:
        aw=(actual-(1-mix)*dry)/mix;pw=(out-(1-mix)*dry)/mix
        span=int(math.ceil(math.floor(100*cfg.sample_rate/44100)+2+1000*cfg.sample_rate/44100*intensity))+12
        for i,event in enumerate(events):
            end=min(event+span,len(dry),events[i+1] if i+1<len(events) else len(dry))
            complete=end==event+span
            for ch in range(2):
                denom=dry[event,ch]
                if not denom:continue
                ref=aw[event:end,ch]/denom;pred=pw[event:end,ch]/denom;t=np.arange(len(ref))
                if abs(ref.sum())<1e-12 or abs(pred.sum())<1e-12:continue
                cr=float(t@ref/ref.sum());cp=float(t@pred/pred.sum())
                erows.append(dict(dataset=dataset,file=name,event=i,channel=ch,input_sample=event,
                  complete=complete,reference_centroid=cr,model_centroid=cp,error=cp-cr,
                  ref_signed_area=float(ref.sum()),model_signed_area=float(pred.sum()),
                  normalized_kernel_error=float(np.linalg.norm(pred-ref)/np.linalg.norm(ref))))
    return row,erows,out


def analyze_c():
    data,fingerprints=read_archive(ROOT/'Rec_C.zip')
    (ROOT/'rec-c-fingerprints.json').write_text(json.dumps(fingerprints,indent=2)+'\n')
    expected=set(C_SETTINGS)|{'T-left-dry','T-left-wet','T-right-dry','T-right-wet'}
    assert set(data)==expected
    assert all(fs==44100 and x.shape==(1058400,2) for fs,x in data.values())
    fs,dry=data['M01'];_,original=read_input(INPUTS/'impulses'/'44100Hz'/'dual-mono.wav')
    events=np.flatnonzero(np.max(abs(dry),axis=1)>1e-12)
    checks=dict(dry_source_bit_identical=bool(np.array_equal(dry,original)),
        input_count_left=int(np.count_nonzero(dry[:,0])),input_count_right=int(np.count_nonzero(dry[:,1])),
        first_event=int(events[0]),origin=capture_origin(events[0]),
        m05_m12_identical=bool(np.array_equal(data['M05'][1],data['M12'][1])),
        m11_half_mix_max=float(np.max(abs(data['M11'][1]-.5*(dry+data['M05'][1])))),
        left_wet_crosstalk_peak=float(np.max(abs(data['T-left-wet'][1][:,1]))),
        right_wet_crosstalk_peak=float(np.max(abs(data['T-right-wet'][1][:,0]))),
        left_wet_equals_m05_left=bool(np.array_equal(data['T-left-wet'][1][:,0],data['M05'][1][:,0])),
        right_wet_equals_m05_right=bool(np.array_equal(data['T-right-wet'][1][:,1],data['M05'][1][:,1])),
        left_dry_is_expected=bool(np.array_equal(data['T-left-dry'][1],np.column_stack((dry[:,0],np.zeros(len(dry)))))),
        right_dry_is_expected=bool(np.array_equal(data['T-right-dry'][1],np.column_stack((np.zeros(len(dry)),dry[:,1])))))
    (ROOT/'rec-c-verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    assert checks['dry_source_bit_identical'] and checks['input_count_left']==checks['input_count_right']==199
    assert checks['m05_m12_identical'] and checks['m11_half_mix_max']<1e-7
    assert checks['left_wet_crosstalk_peak']==checks['right_wet_crosstalk_peak']==0
    assert checks['left_wet_equals_m05_left'] and checks['right_wet_equals_m05_right']
    assert checks['left_dry_is_expected'] and checks['right_dry_is_expected']
    rows=[];ev=[]
    for name,(rate,intensity,mix) in C_SETTINGS.items():
        row,er,_=compare_case(name,dry,data[name][1],rate,intensity,mix,checks['origin'],Config(model='V1'), 'Rec_C',events)
        rows.append(row);ev.extend(er);print(name,'dB',row['relative_rms_db'],flush=True)
    write_csv(ROOT/'rec-c-v1-waveform.csv',rows);write_csv(ROOT/'rec-c-v1-centroids.csv',ev)
    # A small, controlled set of negative controls; no phase/gain fit per capture.
    variants={'zero_origin':(0,Config(model='V1')),
      'unsmoothed':(checks['origin'],Config(model='V1',control='none')),
      'sine':(checks['origin'],Config(model='V1',control='sine')),
      'linear':(checks['origin'],Config(model='V1',interpolation='linear')),
      'catmull':(checks['origin'],Config(model='V1',interpolation='catmull')),
      'lagrange5':(checks['origin'],Config(model='V1',interpolation='lagrange5')),
      'prefilter':(checks['origin'],Config(model='V1',smoothing_placement='pre'))}
    negatives=[]
    for tag in ('M05','M09'):
        rate,intensity,mix=C_SETTINGS[tag]
        for label,(origin,cfg) in variants.items():
            row,_,_=compare_case(tag,dry,data[tag][1],rate,intensity,mix,origin,cfg,'Rec_C')
            row['variant']=label;negatives.append(row)
            print(tag,label,'dB',row['relative_rms_db'],flush=True)
    write_csv(ROOT/'rec-c-negative-controls.csv',negatives)
    return checks


def analyze_b():
    data,_=read_archive(V0/'previous-evidence'/'Rec_B.zip');dry=data['L01'][1]
    rows=[];ev=[];events=np.flatnonzero(np.max(abs(dry),axis=1)>1e-5)
    for name,(rate,intensity,mix) in B_SETTINGS.items():
        row,er,_=compare_case(name,dry,data[name][1],rate,intensity,mix,0,Config(model='V1'),'Rec_B',events)
        rows.append(row);ev.extend(er);print(name,'V1 dB',row['relative_rms_db'],flush=True)
    write_csv(ROOT/'rec-b-v1-waveform.csv',rows);write_csv(ROOT/'rec-b-v1-centroids.csv',ev)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dataset',choices=('B','C','all'),default='all');args=ap.parse_args()
    if args.dataset in ('B','all'):analyze_b()
    if args.dataset in ('C','all'):print(json.dumps(analyze_c(),indent=2))


if __name__=='__main__':main()
