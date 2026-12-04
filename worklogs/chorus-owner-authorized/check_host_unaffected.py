#!/usr/bin/env python3
"""Check that retained host hashes agree and are not a passthrough witness."""
import csv, hashlib
from pathlib import Path
import numpy as np
p=Path(__file__).with_name('host-unaffected-os.csv')
rows=list(csv.DictReader(p.open()))
x=np.random.default_rng(6101).normal(0,.1,(2,16384)).astype(np.float32)
input_hash=hashlib.sha256(np.asarray(x,dtype='<f4').tobytes()).hexdigest()
assert len(rows)==96
for r in rows: assert r['sha256']!=input_hash
for combo in ('1','2','3','4'):
 group=[r for r in rows if r['os_combo']==combo]
 assert len({r['sha256'] for r in group if r['candidate']=='ref8'})==6
 for algorithm,style in {(r['algorithm'],r['style']) for r in group}:
  hashes={r['sha256'] for r in group if r['algorithm']==algorithm and r['style']==style}
  assert len(hashes)==1,(combo,algorithm,style)
print('96 hashes match within case; all differ from input; six algorithms/styles differ per OS')
