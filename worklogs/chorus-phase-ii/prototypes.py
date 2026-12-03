#!/usr/bin/env python3
"""Isolated, double-precision offline hypotheses; no shipping/plugin source changed.
Tone simulations are ideal delayed sines; impulses/audio use linear fractional reads.
"""
from pathlib import Path
import csv,json,math,sys,time,zipfile
import numpy as np
from scipy import signal

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'chorus-temporal-fusion'))
from models import read_at,stimuli,k_power,write_csv
from measure import SR
from host_bass import measure, db

# mapping is either the existing residual excursion, or a true-zero endpoint.
def design(name,centre=8,max_d=6,phase=90,wave='sin',mapping='existing',minimum=3,hp=0,order=1,route='blend'):
    return dict(name=name,centre=centre,max_d=max_d,phase=phase,wave=wave,mapping=mapping,minimum=minimum,hp=hp,order=order,route=route)
D=[]
for p in (45,90,135,180):D.append(design(f'phase-{p}',phase=p))
D += [design('triangle-phase180',phase=180,wave='tri'),design('smoothed-triangle-phase180',phase=180,wave='smooth'),design('triangle-range',phase=90,wave='tri'),design('triangle-rms-matched',phase=90,wave='tri',max_d=6.774, mapping='rms-tri'),design('triangle-slope-matched',phase=90,wave='tri',max_d=0,mapping='slope-tri'),design('smoothed-triangle',phase=90,wave='smooth')]
for ex in (1,2,3,4,6,8,11.338):D.append(design(f'dynamic-min3-max{ex:g}',mapping='dynamic',max_d=ex))
D += [design('dynamic-min2-max6',mapping='dynamic',minimum=2,max_d=6),design('dynamic-min4-max6',mapping='dynamic',minimum=4,max_d=6),design('reference-inspired',mapping='dynamic',minimum=102000/44100,max_d=500000/44100,phase=180,wave='tri')]
for c,e in ((6,3),(5,2.5),(4,2),(3,1.5),(2.313,1)):
    D.append(design(f'fixed-{c:g}-exc{e:g}',centre=c,max_d=e,mapping='linear'))
for f in (60,80,100,120,150,200):D.append(design(f'difference-hp{f}',hp=f,route='difference'))
D += [design('bounded-sine',mapping='bounded'),design('bounded-dynamic',mapping='bounded-dynamic',max_d=6),design('difference-hp100-order2',hp=100,order=2,route='difference'),design('wet-hp100',hp=100,route='wet'),design('combined-dyn3-6-p180-hp100',mapping='dynamic',max_d=6,phase=180,hp=100,route='difference')]

def trajectory(d,n,depth,rate):
    if d['mapping']=='existing': exc=1+5*depth;c=d['centre']
    elif d['mapping']=='dynamic': exc=d['max_d']*depth;c=d['minimum']+exc
    elif d['mapping'] in ('bounded','bounded-dynamic'):
        raw=(1+5*depth) if d['mapping']=='bounded' else d['max_d']*depth
        demand=2*np.pi*rate*raw/1000
        exc=raw/(1+(demand/.035)**4)**.25
        c=d['centre'] if d['mapping']=='bounded' else d['minimum']+exc
    elif d['mapping']=='linear':exc=d['max_d']*depth;c=d['centre']
    elif d['mapping']=='rms-tri':exc=(1+5*depth)*np.pi/(2*np.sqrt(2));c=d['centre']
    elif d['mapping']=='slope-tri':c=d['centre'];exc=min((1+5*depth)*np.pi/2,c-2)
    else:raise ValueError(d['mapping'])
    p=2*np.pi*rate*n/SR
    def wave(p):
        if d['wave']=='sin':return np.sin(p)
        if d['wave']=='tri':return 2/np.pi*np.arcsin(np.sin(p))
        return np.arcsin(.97*np.sin(p))/np.arcsin(.97)
    return c+exc*wave(p),c+exc*wave(p+np.deg2rad(d['phase'])),c,exc

def combine(d,x,wet,amount):
    if d['route']=='blend':return (1-amount)*x+amount*wet
    sos=signal.butter(d['order'],d['hp'],btype='highpass',fs=SR,output='sos')
    if d['route']=='difference':return x+amount*signal.sosfilt(sos,wet-x,axis=0)
    return (1-amount)*x+amount*signal.sosfilt(sos,wet,axis=0)

def render(d,x,amount=.5,depth=.5,rate=.5):
    n=np.arange(len(x));dl,dr,_,_=trajectory(d,n,depth,rate)
    wet=np.column_stack([read_at(x[:,0],n-dl*SR/1000),read_at(x[:,1],n-dr*SR/1000)])
    return combine(d,x,wet,amount)

def pulses(d,depth=.5,amount=.5):
    N=int(2.4*SR);x=np.zeros((N,2));positions=(np.array([.27+i*.125 for i in range(16)])*SR).round().astype(int);x[positions]=.25;y=render(d,x,amount,depth)
    out=[];idx=np.arange(-48,round(.035*SR));tt=idx*1000/SR
    for j,k in enumerate(positions):
        w=y[k+idx];p=np.sum(w*w,axis=1);mean=np.sum(p*tt)/sum(p);q={'design':d['name'],'depth':depth,'amount':amount,'phase':j,'spread_ms':float(np.sqrt(np.sum(p*(tt-mean)**2)/sum(p)))}
        for threshold in (2,4,6,8,12):q[f'energy_after_{threshold}ms_pct']=float(100*p[tt>=threshold].sum()/sum(p))
        q['peak_db']=db(float(np.max(abs(w))/.25));out.append(q)
    return out

def low_frequency(d,depth=.5,amount=.5):
    n=np.arange(5*SR);dl,dr,_,_=trajectory(d,n,depth,.5);rows=[]
    for f in (20,25,30,35,40,45,50,55,60,70,80,100,125,150,200,250,300):
        x=.2*np.sin(2*np.pi*f*n/SR);a=np.column_stack([x,x]);wet=.2*np.column_stack([np.sin(2*np.pi*f*(n-dl*SR/1000)/SR),np.sin(2*np.pi*f*(n-dr*SR/1000)/SR)])
        y=combine(d,a,wet,amount)[SR:].T;rows.append(dict(design=d['name'],amount=amount,depth=depth,frequency_hz=f,**measure(y,f)))
    return rows

def mod_stats(d,depth=.5,rate=.5):
    n=np.arange(round(2/rate*SR));a,b,c,e=trajectory(d,n,depth,rate)
    # avoid wrap/edge and report per-sample nominal time derivatives.
    da=np.diff(a)*SR/1000;dbb=np.diff(b)*SR/1000
    ca=1200*np.log2(np.maximum(1-da,1e-12));cb=1200*np.log2(np.maximum(1-dbb,1e-12))
    return dict(design=d['name'],depth=depth,rate_hz=rate,centre_ms=c,excursion_ms=e,min_delay_ms=float(min(a.min(),b.min())),max_delay_ms=float(max(a.max(),b.max())),max_lr_delay_ms=float(np.max(abs(a-b))),max_delay_slope=float(np.max(abs(np.r_[da,dbb]))),min_cents=float(min(ca.min(),cb.min())),max_cents=float(max(ca.max(),cb.max())),rms_cents=float(np.sqrt(np.mean(np.r_[ca,cb]**2))),max_lr_cents=float(np.max(abs(ca-cb))))

def main():
    start=time.perf_counter();bass=[];imp=[];mod=[];audio=[];sources=stimuli();t=np.arange(4*SR)/SR
    sources['bass-transients']=np.repeat((.16*np.sin(2*np.pi*55*t)*(.3+.7*(np.sin(2*np.pi*1*t)>0))*np.minimum(t*10,1))[:,None],2,axis=1)
    for d in D:
        bass+=low_frequency(d);imp+=pulses(d)
        for depth,rate in ((0,.5),(.5,.5),(1,.5),(1,5)):
            mod.append(mod_stats(d,depth,rate))
        for name,x in sources.items():
            if name=='noise':continue
            y=render(d,x);ps=k_power(y); m=(y[:,0]+y[:,1])/2
            audio.append(dict(design=d['name'],source=name,k_side_mid_db=10*np.log10(max(ps[1],1e-30)/max(ps[0],1e-30)),k_total_db=10*np.log10(max(ps.sum(),1e-30)),mono_rms=float(np.sqrt(np.mean(m*m))),peak=float(np.max(abs(y)))))
        print('done',d['name'],flush=True)
    for d in D:
        if d['name'] in ('phase-90','dynamic-min3-max6','difference-hp100','combined-dyn3-6-p180-hp100'):
            for amount in (.25,.75,1.):bass+=low_frequency(d,amount=amount)
            for depth in (0,1):bass+=low_frequency(d,depth=depth)
    for name,data in [('prototype-bass.csv',bass),('prototype-impulses.csv',imp),('prototype-modulation.csv',mod),('prototype-audio.csv',audio)]:write_csv(ROOT/name,data)
    (ROOT/'prototype-designs.json').write_text(json.dumps(dict(sample_rate=SR,designs=D,seconds=time.perf_counter()-start),indent=2)+'\n')
if __name__=='__main__':main()
