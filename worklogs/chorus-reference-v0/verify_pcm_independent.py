#!/usr/bin/env python3
"""Cross-check SciPy WAV decoding against the retained independent PCM parser."""
import io
import importlib.util
import json
import zipfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile


def main():
    root=Path(__file__).resolve().parent/'previous-evidence'
    spec=importlib.util.spec_from_file_location('previous',root/'analyze_reference.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    a={};results={}
    with zipfile.ZipFile(root/'Rec_B.zip') as z:
        for name in sorted(z.namelist()):
            data=z.read(name);custom,meta=old.pcm24(data)
            sr,scipy=wavfile.read(io.BytesIO(data))
            assert sr==44100 and scipy.dtype==np.int32
            assert np.array_equal(scipy >> 8,custom)
            a[name[:3]]=custom
            results[name]=dict(frames=int(len(custom)),decoders_equal=True,pcm_sha256=meta['pcm_sha256'])
    assert np.array_equal(a['L02'],a['L03']) and np.array_equal(a['L02'],a['L04'])
    events=np.flatnonzero(np.max(np.abs(a['L01']),axis=1)>10)
    assert len(events)==21 and np.all(np.diff(events[1:])==44100)
    errors=[]
    for i in events[1:]:
        for c in range(2):
            measured=a['L02'][i+101:i+104,c]/float(a['L01'][i,c])
            errors.extend(measured-np.array([.125,.75,.125]))
    residual=(a['L10'].astype(np.float64)-.5*(a['L01'].astype(np.float64)+a['L06'].astype(np.float64)))/2**23
    out=dict(files=results,events=events.tolist(),static_normalized_kernel_max_abs_error=float(np.max(np.abs(errors))),
        static_pcm_equal=True,mix_max_abs_residual=float(np.max(np.abs(residual))))
    (root.parent/'independent-pcm-verification.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS: 10 full PCM comparisons; 21 impulses; static response; half-step linear mix residual',out['mix_max_abs_residual'])


if __name__=='__main__':main()
