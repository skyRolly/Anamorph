#!/usr/bin/env python3
"""Validate generated sample-accurate WAVs and retained SHA-256 manifest."""
import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile


def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--zip',type=Path,required=True);a=p.parse_args()
    root=a.root
    checks=0
    for line in (root/'SHA256SUMS.txt').read_text().splitlines():
        expected,name=line.split('  ',1)
        actual=hashlib.sha256((root/name).read_bytes()).hexdigest()
        assert expected==actual, name
        checks+=1
    config=json.loads((root/'stimulus-config.json').read_text())
    for row in config['trains']:
        d=root/row['path'];fs=row['sample_rate'];m=list(csv.DictReader((d/'impulse-manifest.csv').open()))
        events=np.array([int(x['sample_index_0_based']) for x in m])
        sr,mono=wavfile.read(d/'mono.wav');assert sr==fs and mono.dtype==np.float32
        assert len(mono)==row['total_seconds']*fs and len(m)==row['impulses']
        assert np.all(np.flatnonzero(mono)==events) and np.all(mono[events]==np.float32(row['amplitude']))
        assert events[0]>=2*fs and len(mono)-1-events[-1]>=2*fs
        spacing=np.diff(events);assert np.min(spacing)>=int(np.ceil(.07*fs)) and np.max(spacing)<=int(np.floor(.13*fs))
        if row['active_seconds']==82:
            assert (events[-1]-events[0])/fs>=80
        sr,dual=wavfile.read(d/'dual-mono.wav');assert sr==fs and np.array_equal(dual[:,0],mono) and np.array_equal(dual[:,1],mono)
        if row['active_seconds']==20:
            for f,l,r in [('left-only.wav',mono,None),('right-only.wav',None,mono),('anti-phase.wav',mono,-mono)]:
                sr,x=wavfile.read(d/f);assert sr==fs and len(x)==len(mono)
                assert np.array_equal(x[:,0],np.zeros_like(mono) if l is None else l)
                assert np.array_equal(x[:,1],np.zeros_like(mono) if r is None else r)
                checks+=4
        checks+=9
    for p in (root/'continuous'/'44100Hz').glob('*.wav'):
        sr,x=wavfile.read(p);assert sr==44100 and x.dtype==np.float32 and x.shape[1]==2
        assert np.isfinite(x).all() and np.max(np.abs(x))<1
        assert np.all(x[:2*sr]==0) and np.all(x[-2*sr:]==0)
        checks+=4
    with zipfile.ZipFile(a.zip) as z:
        assert z.testzip() is None
        files={x.relative_to(root).as_posix() for x in root.rglob('*') if x.is_file()}
        names=z.namelist()
        assert set(names)==files and len(names)==len(files)
        for name in names:
            if z.read(name)!=(root/name).read_bytes():
                raise ValueError(f'ZIP member differs from validated file: {name}')
        checks+=2+len(names)
    print(json.dumps(dict(result='pass',checks=checks,zip_sha256=hashlib.sha256(a.zip.read_bytes()).hexdigest()),indent=2))


if __name__=='__main__':main()
