#!/usr/bin/env python3
"""Local VST3+host timing proxy; no real-time or cross-platform performance claim."""
from pathlib import Path
import csv,json,os,random,resource,time
import numpy as np
from host_bass import open_plugin,FS,BLOCK
R=Path(__file__).resolve().parent;B=Path(os.environ.get('ANAMORPH_PHASE2_PHASE_BUILDS','/workspace/scratch/anamorph-chorus-phase2-build/builds'));variants=('control-90','phase-45','phase-180');p={v:open_plugin(B/v/'Anamorph.vst3',.5,.5) for v in variants};n=np.arange(4*FS);x=np.ascontiguousarray(np.stack([.12*np.sin(2*np.pi*137*n/FS)+.03*np.sin(2*np.pi*673*n/FS)]*2),dtype=np.float32)
for plug in p.values():plug.process(x,sample_rate=FS,buffer_size=BLOCK,reset=True)
rng=random.Random(20261202);order=list(variants)*20;rng.shuffle(order);rows=[]
for k,v in enumerate(order):
 c=time.process_time_ns();w=time.perf_counter_ns();y=p[v].process(x,sample_rate=FS,buffer_size=BLOCK,reset=True);wall=(time.perf_counter_ns()-w)/1e6;cpu=(time.process_time_ns()-c)/1e6
 if not np.isfinite(y).all():raise ValueError('nonfinite')
 rows.append(dict(run=k,variant=v,cpu_ms=cpu,wall_ms=wall))
with (R/'phase-plugin-cost.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary={}
for v in variants:
 a=np.array([r['cpu_ms'] for r in rows if r['variant']==v]);summary[v]=dict(median_cpu_ms=float(np.median(a)),p90_cpu_ms=float(np.percentile(a,90)))
summary['process_maxrss_kib_all_plugins']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
summary['limitations']='One Linux shared host, includes Python/Pedalboard buffers and three loaded plugin instances; maxrss is process-wide, not plugin memory. Not real-time safety or platform performance acceptance.'
(R/'phase-plugin-cost.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
