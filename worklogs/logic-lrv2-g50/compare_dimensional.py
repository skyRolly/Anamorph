#!/usr/bin/env python3
"""Same-compiler bitwise leaf controls for REF8 vs LRV2 Dimensional modes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np

R=Path(__file__).resolve().parent;root=R.parents[1]
p=argparse.ArgumentParser();p.add_argument('--ref8',type=Path,required=True);a=p.parse_args()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.ref8,text=True).strip()
assert head=='4f1b15cd683561e8a76e58191abe8a46c080441e',head
compiler=subprocess.check_output(['c++','--version'],text=True).splitlines()[0]
with tempfile.TemporaryDirectory(prefix='lrv2-dim-') as td:
 d=Path(td); binaries=[]
 for label,source,macro in [('REF8',a.ref8,['-DLRV2_REF8_BASELINE']),('LRV2',root,[])]:
  binary=d/label
  subprocess.run(['c++','-std=c++17','-O2','-ffp-contract=off',*macro,'-I',str(source/'src/dsp'),str(R/'stream_render.cpp'),str(source/'src/dsp/ChorusEngine.cpp'),'-o',str(binary)],check=True)
  binaries.append(binary)
 x=np.random.default_rng(37079).uniform(-.2,.2,(20000,2)).astype('<f4');inp=d/'in.raw';x.tofile(inp);rows=[]
 for sr in (44100,48000,96000,192000):
  for factor in (1,2,4,8):
   for mode in (1,2,3,4):
    hashes=[]
    for exe in binaries:
     out=d/'out.raw';subprocess.run([str(exe),str(inp),str(out),str(sr),str(factor),'0.5','0.5','0.75','128','-1',str(mode)],check=True)
     hashes.append(hashlib.sha256(out.read_bytes()).hexdigest())
    rows.append(dict(sample_rate=sr,oversampling=factor,dim_mode=mode,sha256=hashes[0],equal=hashes[0]==hashes[1]))
 assert all(r['equal'] for r in rows)
 result={'compiler':compiler,'flags':'-std=c++17 -O2 -ffp-contract=off','ref8_commit':head,
   'input_sha256':hashlib.sha256(inp.read_bytes()).hexdigest(),'input':'seed 37079; stereo uniform −0.2..0.2; 20000 frames; block 128; Amount .75',
   'scope':'leaf ChorusEngine Dimensional only; not full plugin or hosted transitions', 'cases':rows}
 (R/'dimensional-leaf-bitwise.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS:',len(rows),'same-toolchain Dimensional leaf comparisons')
