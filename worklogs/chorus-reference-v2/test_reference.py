#!/usr/bin/env python3
"""Focused model identities and mutation controls; not plugin validation."""
import numpy as np
from chorus_reference_v12 import Config,capture_origin,render,trajectories


def main():
    for fs,base in ((44100,102),(48000,110),(96000,219)):
        cfg=Config(sample_rate=fs)
        x=np.zeros((2000,2));x[500]=.25
        dry=render(x,.5,.5,0,0,cfg);assert np.array_equal(x,dry)
        wet=render(x,0,0,1,0,cfg)
        assert np.allclose(wet[500+base-1:500+base+2,0],[.03125,.1875,.03125],atol=1e-13,rtol=0)
        full=render(x,.5,.5,1,0,cfg);half=render(x,.5,.5,.5,0,cfg)
        assert np.allclose(half,.5*(x+full),atol=1e-15,rtol=0)
        assert np.array_equal(render(x,0,.5,1,0,cfg),wet)
        assert np.array_equal(render(x,.5,0,1,0,cfg),wet)
    assert capture_origin(91575)==90112
    assert capture_origin(100188)==98304 and capture_origin(200047)==198656
    # Negative controls must distinguish the alternate models at 96 kHz.
    cfg=Config(sample_rate=96000);base=trajectories(10000,.5,.5,0,cfg)
    for changed in (Config(sample_rate=96000,control='fixed_time'),
                    Config(sample_rate=96000,range_rule='fixed_samples'),
                    Config(sample_rate=96000,base_rule='physical_time'),
                    Config(sample_rate=96000,control='none'),
                    Config(sample_rate=96000,control='sine')):
        assert np.max(np.abs(base-trajectories(10000,.5,.5,0,changed)))>.01
    assert np.min(1-np.diff(base,axis=0))<0 # exposes rather than hides startup reversal
    try:trajectories(10,.5,.5,0,Config(sample_rate=48000,model='V1'))
    except ValueError:pass
    else:raise AssertionError('V1 must reject unverified sample rates')
    print('PASS: static kernels, identity, blend, zero endpoints, origin rule, five negative controls and unsafe-startup detector')


if __name__=='__main__':main()
