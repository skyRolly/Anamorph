#!/usr/bin/env python3
"""Decode owner-provided 24-bit RIFF PCM and analyze sparse black-box responses.
No Apple code is accessed. The input ZIP and PCM fingerprints are retained.
"""
from pathlib import Path
import csv, hashlib, json, struct, zipfile
import numpy as np
from scipy.optimize import brentq, least_squares

ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT/'Rec_B.zip'
SR=44100
SETTINGS={'L02':(0,0,1),'L03':(0,.5,1),'L04':(.5,0,1),'L05':(.5,.25,1),'L06':(.5,.5,1),'L07':(.5,1,1),'L08':(1,.5,1),'L09':(5,.5,1),'L10':(.5,.5,.5)}
def sha(b): return hashlib.sha256(b).hexdigest()
def pcm24(b):
    if b[:4]!=b'RIFF' or b[8:12]!=b'WAVE': raise ValueError('not RIFF/WAVE')
    p=12; chunks={}
    while p+8<=len(b):
        name=b[p:p+4]; n=struct.unpack_from('<I',b,p+4)[0]; p+=8
        if p+n>len(b): raise ValueError('truncated chunk')
        chunks[name]=b[p:p+n]; p+=n+(n&1)
    tag,ch,rate,byterate,align,bits=struct.unpack_from('<HHIIHH',chunks[b'fmt '])
    if (tag,ch,rate,align,bits)!=(1,2,SR,6,24): raise ValueError('unexpected PCM format')
    p=np.frombuffer(chunks[b'data'],dtype=np.uint8).reshape(-1,3).astype(np.int32)
    v=p[:,0]|(p[:,1]<<8)|(p[:,2]<<16)
    a=((v^0x800000)-0x800000).reshape(-1,2)
    return a,dict(rate=rate,channels=ch,bits=bits,frames=len(a),pcm_sha256=sha(chunks[b'data']))
def tri01(phase): return 1-np.abs(2*(phase%1)-1)
def predict(inp,rate,intensity,channel,origin=1000,scale=1000):
    if not rate or not intensity:return inp+102.
    def g(t):
        p=tri01((t-origin)*rate/SR); p=p if channel==0 else 1-p
        return t-(102+scale*intensity*p)-inp
    return brentq(g,inp,inp+2000,xtol=1e-9)
def write_csv(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def run():
    records={};meta={}
    with zipfile.ZipFile(ARCHIVE) as z:
        for n in sorted(z.namelist()):
            data=z.read(n); a,fmt=pcm24(data); fmt['wav_sha256']=sha(data);records[n[:3]]=a.astype(np.float64)/2**23;meta[n]=fmt
    dry=records['L01'];events=np.flatnonzero(np.max(abs(dry),axis=1)>1e-5)
    assert len(events)==21 and np.all(np.diff(events[1:])==SR)
    assert np.array_equal(records['L02'],records['L03']) and np.array_equal(records['L02'],records['L04'])
    residual=records['L10']-.5*(dry+records['L06'])
    print('archive sha256',sha(ARCHIVE.read_bytes()),'events',len(events),'dry indices',events[:3],events[-1])
    print('L02=L03=L04 PCM:',True,'L10 half mix max residual:',np.max(np.abs(residual)))
    rows=[]; kernels=[]
    for tag,(rate,intensity,mix) in SETTINGS.items():
        for e,inp in enumerate(events):
            for ch in range(2):
                wet=records[tag][:,ch] if tag!='L10' else 2*records[tag][:,ch]-dry[:,ch]
                horizon=int(np.ceil(102 + (1000*intensity if rate else 0)))+12
                end=min(len(wet),int(inp)+horizon); seg=wet[int(inp):end]; base=dry[inp,ch]
                support=np.flatnonzero(np.abs(seg)>1e-7)
                # the last L07 late pulse is wholly beyond the recording; no invented arrival.
                valid=(end==int(inp)+horizon)
                if not len(support):
                    rows.append(dict(file=tag,event=e,input_sample=int(inp),channel=ch,complete=valid,centroid_samples='',centroid_ms='',area='',model_sample='',residual_samples=''));continue
                area=float(np.sum(seg)/base)
                centroid=float(np.dot(np.arange(len(seg)),seg)/np.sum(seg))
                pred=predict(inp,rate,intensity,ch)-inp
                rows.append(dict(file=tag,event=e,input_sample=int(inp),channel=ch,complete=valid,centroid_samples=centroid,centroid_ms=centroid*1000/SR,area=area,model_sample=pred,residual_samples=centroid-pred))
                for s in support:
                    kernels.append(dict(file=tag,event=e,channel=ch,offset_samples=int(s),amplitude_normalized=float(seg[s]/base)))
    write_csv('reference-arrivals.csv',rows); write_csv('reference-kernels.csv',kernels)
    summaries={}
    for tag in SETTINGS:
        sub=[r for r in rows if r['file']==tag and r['event']>0 and r['complete'] and r['centroid_samples']!='']
        err=np.array([r['residual_samples'] for r in sub]); times=np.array([r['centroid_ms'] for r in sub]);areas=np.array([r['area'] for r in sub]);
        summaries[tag]=dict(n=len(sub),arrival_range_ms=[float(times.min()),float(times.max())],unique_arrivals_ms=list(np.unique(np.round(times,5))),model_rms_samples=float(np.sqrt(np.mean(err**2))),model_max_abs_samples=float(np.max(abs(err))),area_range=[float(areas.min()),float(areas.max())])
        print(tag,'n',len(sub),'arrivals(ms)',np.round(np.unique(np.round(times,5)),5),'rms',round(np.sqrt(np.mean(err**2)),6),'area',np.round([areas.min(),areas.max()],6))
    # Fit a phase origin and rate near expected values, plus excursion scale, to L09.
    # The impulse cadence aliases rate, so a tiny fitted offset is not unique identification.
    sub=[r for r in rows if r['file']=='L09' and r['event']>0 and r['complete']]
    def error(p):
        origin,rate,scale=p
        return np.array([predict(r['input_sample'],rate,.5,r['channel'],origin,scale)-r['input_sample']-r['centroid_samples'] for r in sub])
    fit=least_squares(error,[1000,5,1000],bounds=([-15000,4.95,900],[15000,5.05,1100]),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=500)
    fit_info=dict(origin_sample=float(fit.x[0]),rate_hz=float(fit.x[1]),excursion_scale_samples=float(fit.x[2]),rms_samples=float(np.sqrt(np.mean(error(fit.x)**2))),note='Fit is aliased and does not establish a unique oscillator or rate.')
    print('L09 aliased fitted model',fit_info)
    manifest=dict(archive_sha256=sha(ARCHIVE.read_bytes()),files=meta,events=events.tolist(),static_equal_pcm=True,mix_max_abs_residual=float(np.max(np.abs(residual))),summaries=summaries,L09_aliased_fit=fit_info)
    (ROOT/'reference-summary.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with (ROOT/'reference-SHA256SUMS.txt').open('w') as f:
        f.write(sha(ARCHIVE.read_bytes())+'  Rec_B.zip\n')
        for name,v in meta.items():f.write(v['wav_sha256']+'  '+name+'\n')
if __name__=='__main__':run()
