#!/usr/bin/env python3
"""Rec_D validation when the original archive is available; no per-file fits."""
import argparse
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy.signal import welch
from analyze_captures import (ROOT,INPUTS,D_SETTINGS,V_SETTINGS,read_archive,read_input,
                              first_nonzero,compare_case,write_csv,rms,db)
from chorus_reference_v12 import Config,capture_origin


def spectra(out,actual,fs,name):
    rows=[]
    for ch in (0,1):
        f,p=welch(actual[:,ch],fs=fs,nperseg=16384)
        _,e=welch(out[:,ch]-actual[:,ch],fs=fs,nperseg=16384)
        total=float(np.sum(p))
        for lo,hi in ((20,100),(100,500),(500,2000),(2000,10000),(10000,20000)):
            sel=(f>=lo)&(f<min(hi,fs/2));ref=float(np.sum(p[sel]));err=float(np.sum(e[sel]))
            fraction=10*math.log10(ref/total) if ref and total else None
            rows.append(dict(file=name,channel=ch,low_hz=lo,high_hz=hi,
                relative_power_db=10*math.log10(err/ref) if err and ref else None,
                reference_band_fraction_db=fraction,
                meaningful_reference=bool(fraction is not None and fraction>=-100)))
    return rows


def cycle_errors(out,actual,dry,fs,rate,origin,name):
    nonzero=np.flatnonzero(np.any(dry!=0,axis=1));first=int(nonzero[0]);last=int(nonzero[-1])+1
    if not rate:return []
    period=fs/rate;k=math.ceil((first-origin)/period);rows=[]
    while True:
        a=round(origin+k*period);b=round(origin+(k+1)*period)
        if b>last:break
        rows.append(dict(file=name,cycle=k,start=a,end_exclusive=b,relative_rms_db=db(out[a:b]-actual[a:b],actual[a:b]),
           peak_abs_residual=float(np.max(abs(out[a:b]-actual[a:b])))))
        k+=1
    return rows


def bass(dry,wet):
    path=INPUTS/'continuous'/'44100Hz'/'bass-tone-manifest.csv'
    rows=[]
    for rec in csv.DictReader(path.open()):
        start=int(rec['start_sample_including_silence'])+22050
        end=int(rec['end_sample_exclusive'])-22050
        a=dry[start:end];b=wet[start:end]
        def ratio(x,y):return 20*math.log10(rms(x)/rms(y))
        rows.append(dict(frequency_hz=int(rec['frequency_hz']),start=start,end_exclusive=end,
          stereo_rms_db=ratio(b,a),mono_rms_db=ratio(b.mean(axis=1),a.mean(axis=1)),
          left_rms_db=ratio(b[:,0],a[:,0]),right_rms_db=ratio(b[:,1],a[:,1])))
    return rows


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--archive',required=True,type=Path);args=ap.parse_args()
    data,manifest=read_archive(args.archive)
    (ROOT/'rec-d-fingerprints.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=set(D_SETTINGS)|set(V_SETTINGS)
    if set(data)!=expected:raise ValueError('unexpected files: '+repr((sorted(expected-set(data)),sorted(set(data)-expected))))
    checks={};rows=[];event_rows=[];control_rows=[];spectral=[];cycles=[]
    for fs,dry_name in ((48000,'S01'),(96000,'S05')):
        rate,x=data[dry_name];source_fs,source=read_input(INPUTS/'impulses'/f'{fs}Hz'/'dual-mono.wav')
        assert rate==fs==source_fs and np.array_equal(x,source)
        events=np.flatnonzero(np.any(x!=0,axis=1));assert len(events)==199
        checks[dry_name]=dict(dry_source_equal=True,first=int(events[0]),origin=capture_origin(events[0]),impulses=len(events))
        for name,(want,rate,intensity,mix) in D_SETTINGS.items():
            if want!=fs:continue
            sr,actual=data[name];assert sr==fs and len(actual)==len(x)
            row,ev,_=compare_case(name,x,actual,rate,intensity,mix,checks[dry_name]['origin'],Config(sample_rate=fs),'Rec_D',events)
            rows.append(row);event_rows.extend(ev);print(name,row['relative_rms_db'],flush=True)
            if rate and mix:
                variants={'fixed_time':Config(sample_rate=fs,control='fixed_time'),
                  'fixed_sample_range':Config(sample_rate=fs,range_rule='fixed_samples'),
                  'unrounded_base':Config(sample_rate=fs,base_rule='physical_time'),
                  'unsmoothed':Config(sample_rate=fs,control='none'),
                  'sine':Config(sample_rate=fs,control='sine'),
                  'linear':Config(sample_rate=fs,interpolation='linear'),
                  'pre_filter':Config(sample_rate=fs,smoothing_placement='pre')}
                for label,cfg in variants.items():
                    c,e,_=compare_case(name,x,actual,rate,intensity,mix,checks[dry_name]['origin'],cfg,'Rec_D',events)
                    valid=[float(z['error']) for z in e if z['complete']]
                    c['variant']=label;c['centroid_rms_samples']=float(np.sqrt(np.mean(np.square(valid))))
                    control_rows.append(c);print(name,label,c['relative_rms_db'],c['centroid_rms_samples'],flush=True)
    sources={}
    for name in ('V01','V04','V07','V09'):
        src,_,_,_=V_SETTINGS[name];sr,x=data[name];source_fs,source=read_input(INPUTS/'continuous'/'44100Hz'/src)
        assert sr==source_fs==44100 and np.array_equal(x,source)
        sources[src]=x;checks[name]=dict(dry_source_equal=True,first=first_nonzero(x),origin=capture_origin(first_nonzero(x)))
    for name,(src,rate,intensity,mix) in V_SETTINGS.items():
        sr,actual=data[name];dry=sources[src];assert sr==44100 and len(actual)==len(dry)
        origin=capture_origin(first_nonzero(dry))
        row,_,out=compare_case(name,dry,actual,rate,intensity,mix,origin,Config(),'Rec_D')
        rows.append(row);print(name,row['relative_rms_db'],flush=True)
        if mix:
            spectral.extend(spectra(out,actual,sr,name));cycles.extend(cycle_errors(out,actual,dry,sr,rate,origin,name))
    write_csv(ROOT/'rec-d-waveform.csv',rows);write_csv(ROOT/'rec-d-centroids.csv',event_rows)
    write_csv(ROOT/'rec-d-negative-controls.csv',control_rows);write_csv(ROOT/'rec-d-spectral-residual.csv',spectral)
    write_csv(ROOT/'rec-d-cycle-residual.csv',cycles);write_csv(ROOT/'rec-d-bass.csv',bass(data['V07'][1],data['V08'][1]))
    (ROOT/'rec-d-verification.json').write_text(json.dumps(checks,indent=2)+'\n')


if __name__=='__main__':main()
