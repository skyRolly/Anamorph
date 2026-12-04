#!/usr/bin/env python3
"""Replay just continuous spectral residual tables from the owner archive."""
import argparse
from pathlib import Path
from analyze_captures import ROOT,V_SETTINGS,read_archive,first_nonzero,compare_case,write_csv
from analyze_d import spectra
from chorus_reference_v12 import Config,capture_origin

ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);args=ap.parse_args()
data,_=read_archive(args.archive);rows=[]
dry_name={'sine-997Hz.wav':'V01','noise-dual-mono.wav':'V04',
          'bass-20-to-500Hz.wav':'V07','synthetic-stereo-musical.wav':'V09'}
for name in ('V02','V03','V05','V06','V08','V10'):
    src,rate,intensity,mix=V_SETTINGS[name];fs,actual=data[name];dry=data[dry_name[src]][1]
    origin=capture_origin(first_nonzero(dry))
    _,_,out=compare_case(name,dry,actual,rate,intensity,mix,origin,Config(),'Rec_D')
    rows.extend(spectra(out,actual,fs,name));print(name,flush=True)
write_csv(ROOT/'rec-d-spectral-residual.csv',rows)
