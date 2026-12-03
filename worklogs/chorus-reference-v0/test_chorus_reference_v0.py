#!/usr/bin/env python3
"""Sanity checks with sensitive negative controls for the offline model."""
import numpy as np
from chorus_reference_v0 import Settings, render


def main():
    fs=44100; x=np.zeros((10000,2)); x[3000,:]=.25
    dry=render(x,.5,.5,0)
    assert np.array_equal(dry,x)
    a=render(x,0,.5,1);b=render(x,.5,0,1)
    assert np.array_equal(a,b)
    assert np.allclose(a[3101:3104,0],[.03125,.1875,.03125],rtol=0,atol=1e-12)
    assert np.max(np.abs(a[:3101]))<1e-12 and np.max(np.abs(a[3104:]))<1e-12
    wet=render(x,.5,.5,1); mixed=render(x,.5,.5,.5)
    assert np.allclose(mixed,.5*(x+wet),rtol=0,atol=1e-15)
    assert not np.array_equal(wet[:,0],wet[:,1])
    wrong_delay=render(x,.5,.5,1,Settings(minimum_ms=3.0))
    assert np.linalg.norm(wrong_delay-wet)>.1  # detects a wrong delay
    old_interp=render(x,.5,.5,1,Settings(interpolation='linear'))
    assert np.linalg.norm(old_interp-wet)>1e-4  # detects a different kernel
    pre=render(x,.5,.5,1,Settings(smoothing='pre'))
    assert np.linalg.norm(pre-wet)>1e-5  # pre/post are distinct for time variation
    assert np.isfinite(wet).all()
    # 102-sample delay and full range scale physically in this *assumed* model.
    fs2=48000;z=np.zeros((5000,2));z[1000]=.25
    y=render(z,0,0,1,Settings(sample_rate=fs2))
    assert 110 < np.dot(np.arange(len(y)),y[:,0])/y[:,0].sum()-1000 < 112
    print('PASS: identity, static kernel, endpoint, blend, channel movement, '
          'bounds, finite output and three nonvacuous mutation controls')


if __name__=='__main__':main()
