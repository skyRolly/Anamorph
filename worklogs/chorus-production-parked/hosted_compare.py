#!/usr/bin/env python3
"""Same-toolchain Linux VST3 comparison; not native DAW or PDC acceptance."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent/'chorus-lrv2-g50'
sys.path.insert(0,str(ROOT))
from hosted_validation import plugin
from hosted_safety import with_os
from hosted_os_transitions import current

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--reference',type=Path,required=True,help='approved unoptimized Linux VST3 bundle')
parser.add_argument('--candidate',type=Path,required=True,help='optimized Linux VST3 bundle')
parser.add_argument('--output',type=Path,required=True,help='new JSON output path')
parser.add_argument('--reference-source',required=True,help='reference source fingerprint')
parser.add_argument('--candidate-source',required=True,help='candidate source fingerprint')
args=parser.parse_args()
if args.output.exists(): raise SystemExit('refusing to overwrite existing evidence')
old,new=args.reference,args.candidate
settings=[(44100,1),(48000,2),(96000,4),(192000,8)]
blocks=(7,32,64,127,128,256,512,1024)

def render(bundle,fs,k):
    p=plugin(bundle,.5,.5,0.)
    combo={1:1,2:2,4:3,8:4}[k]
    p.raw_state=with_os(p.raw_state,combo)
    time.sleep(.5)
    if current(p)!=combo: raise RuntimeError(('OS requested did not settle',str(bundle),fs,k,current(p)))
    rng=np.random.default_rng(73123+fs+k)
    plans=[('parked',.08,0.,1.,5.,1.,'Chorus',True),
           ('active',.08,.7,.75,.5,1.,'Chorus',False),
           ('settle_zero',1.2,0.,.25,.05,1.,'Chorus',False),
           ('parked_automated',.08,0.,1.,5.,1.,'Chorus',False),
           ('reengage',.08,.75,0.,.5,1.,'Chorus',False),
           ('mix_zero',.04,.75,.5,1.,0.,'Chorus',False),
           ('mix_restore',.04,.75,.5,1.,1.,'Chorus',False),
           ('dimensional',.04,.75,.5,1.,1.,'Dimensional',False),
           ('chorus_return',.04,.75,.5,1.,1.,'Chorus',False),
           ('host_reset',.04,.75,.5,1.,1.,'Chorus',True)]
    out={}; lat={}
    for label,duration,amount,depth,rate,mix,alg,reset in plans:
        p.widen_algorithm=alg
        p.parameters['amount'].raw_value=amount
        p.parameters['chorus_depth'].raw_value=depth
        p.parameters['chorus_rate'].raw_value=((rate-.05)/4.95)**.4
        p.parameters['mix'].raw_value=mix
        n=round(duration*fs)
        source=np.ascontiguousarray(rng.uniform(-.2,.2,(2,n)),dtype=np.float32)
        parts=[]; pos=0; i=0
        while pos<n:
            count=min(blocks[i%len(blocks)],n-pos)
            if 0 < n-pos-count < 7: count = n-pos
            x=np.ascontiguousarray(source[:,pos:pos+count])
            y=p.process(x,sample_rate=fs,buffer_size=1024,reset=reset and i==0)
            if not np.isfinite(y).all():raise RuntimeError(('nonfinite',label,fs,k,i))
            parts.append(y.copy()); pos+=count; i+=1
        out[label]=np.concatenate(parts,axis=1)
        lat[label]=int(p.reported_latency_samples)
    return out,lat

rows=[]
for fs,k in settings:
    a,la=render(old,fs,k); b,lb=render(new,fs,k)
    for label in a:
        x,y=a[label],b[label]
        equal=np.array_equal(x.view(np.uint32),y.view(np.uint32))
        row=dict(sample_rate=fs,oversampling=k,stage=label,bit_identical=bool(equal),
                 changed_samples=int(np.count_nonzero(x.view(np.uint32)!=y.view(np.uint32))),
                 max_abs_difference=float(np.max(np.abs(x-y))),
                 baseline_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                 candidate_sha256=hashlib.sha256(y.tobytes()).hexdigest(),
                 latency_before=la[label],latency_after=lb[label])
        rows.append(row); print(json.dumps(row),flush=True)
        if not equal or la[label]!=lb[label]:raise RuntimeError(('difference',row))
result={'scope':'Same-toolchain Linux VST3 Pedalboard offline process calls, fixed OS per case; not a native-host PDC, realtime deadline, concurrent-transition, or complete platform proof.',
        'baseline_source':args.reference_source,
        'candidate_source':args.candidate_source,
        'baseline_binary_sha256':hashlib.sha256((old/'Contents/x86_64-linux/Anamorph.so').read_bytes()).hexdigest(),
        'candidate_binary_sha256':hashlib.sha256((new/'Contents/x86_64-linux/Anamorph.so').read_bytes()).hexdigest(),
        'rows':rows}
payload = json.dumps(result,indent=2)+'\n'
try:
    with args.output.open('x', encoding='utf-8') as evidence:
        evidence.write(payload)
except FileExistsError:
    raise SystemExit('refusing to overwrite existing evidence') from None
print('HOSTED COMPARISON PASS',flush=True)
