#!/usr/bin/env python3
"""Retain signed measured and predicted coefficients for dense impulse probes."""
import csv
import gzip
import io
import math
import numpy as np
from analyze_captures import ROOT,C_SETTINGS,read_archive
from chorus_reference_v12 import Config,capture_origin,render


def main():
    data,_=read_archive(ROOT/'Rec_C.zip');dry=data['M01'][1]
    events=np.flatnonzero(np.any(dry!=0,axis=1));origin=capture_origin(events[0]);rows=[]
    for tag in ('M02','M03','M04','M05','M06','M07','M08','M09','M10','M11'):
        rate,intensity,mix=C_SETTINGS[tag];actual=data[tag][1]
        predicted=render(dry,rate,intensity,mix,origin,Config(model='V1'))
        wet_ref=(actual-(1-mix)*dry)/mix;wet_pred=(predicted-(1-mix)*dry)/mix
        # Include a second main-delay length to retain the tiny static echo;
        # never extend into the next known input impulse.
        span=2*int(math.ceil(102+1000*intensity))+12
        for i,start in enumerate(events):
            end=min(int(start)+span,int(events[i+1]) if i+1<len(events) else len(dry))
            for ch in (0,1):
                ref=wet_ref[start:end,ch]/dry[start,ch];pred=wet_pred[start:end,ch]/dry[start,ch]
                support=np.flatnonzero((np.abs(ref)>1e-13)|(np.abs(pred)>1e-13))
                for off in support:
                    rows.append(dict(file=tag,event=i,channel=ch,offset=int(off),
                      reference=float(ref[off]),model=float(pred[off]),residual=float(pred[off]-ref[off])))
        print(tag,'coefficients',len(rows),flush=True)
    with (ROOT/'rec-c-signed-kernels.csv.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as zipped:
            with io.TextIOWrapper(zipped,newline='') as text:
                writer=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader();writer.writerows(rows)


if __name__=='__main__':main()
