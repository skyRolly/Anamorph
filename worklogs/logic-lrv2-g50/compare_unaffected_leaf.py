#!/usr/bin/env python3
"""Compare unchanged Haas and Velvet module outputs under the same compiler."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;root=R.parents[1]
p=argparse.ArgumentParser();p.add_argument('--ref8',type=Path,required=True);ref=p.parse_args().ref8
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ref,text=True).strip()=='4f1b15cd683561e8a76e58191abe8a46c080441e'
rows=[]
with tempfile.TemporaryDirectory(prefix='lrv2-unaffected-') as tmp:
 binaries=[]
 for name,tree in [('ref8',ref),('lrv2',root)]:
  exe=Path(tmp)/name
  subprocess.run(['c++','-std=c++17','-O2','-ffp-contract=off','-I',str(tree/'src/dsp'),str(R/'unaffected_leaf.cpp'),str(tree/'src/dsp/HaasProcessor.cpp'),str(tree/'src/dsp/VelvetNoise.cpp'),'-o',str(exe)],check=True)
  binaries.append(exe)
 for sr in (44100,48000,96000,192000):
  for mode,label in [(0,'Haas'),(1,'Velvet Noise')]:
   blobs=[subprocess.check_output([str(exe),str(sr),str(mode)]) for exe in binaries]
   assert blobs[0]==blobs[1],(sr,label)
   rows.append({'sample_rate':sr,'algorithm':label,'equal':True,'sha256':hashlib.sha256(blobs[0]).hexdigest()})
result={'compiler':subprocess.check_output(['c++','--version'],text=True).splitlines()[0],'flags':'-std=c++17 -O2 -ffp-contract=off','scope':'leaf processors only; not a full-engine host comparison','cases':rows}
(R/'unaffected-leaf-bitwise.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(rows),'same-toolchain Haas/Velvet leaf comparisons')
