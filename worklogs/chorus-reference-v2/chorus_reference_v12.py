#!/usr/bin/env python3
"""Offline external reference reference hypotheses; no Apple code or real-time plugin.

V1 is the 44.1 kHz-only dense-capture model. V2 adds the *hypothesized* three-
rate base/range scaling, whose truth must be verified with new recordings.
The caller supplies a capture origin. 2048-frame origin estimation is an
external alignment hypothesis, not a plugin block size or reset rule.
"""
from dataclasses import dataclass
from pathlib import Path
import math
import sys
import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'chorus-reference-v0'))
from chorus_reference_v0 import _sample, _smooth3


@dataclass(frozen=True)
class Config:
    sample_rate: int = 44100
    model: str = 'V2'
    alpha: float = .001
    # Negative controls: 'fixed', 'fixed_time', 'none', and 'sine'.
    control: str = 'fixed'
    base_rule: str = 'rounded'
    range_rule: str = 'physical_time'
    interpolation: str = 'lagrange3'
    smoothing_placement: str = 'post'


def trajectories(n, rate_hz, intensity, origin, cfg=Config()):
    fs=cfg.sample_rate
    if fs <= 0 or n < 0 or not 0 <= origin <= n or rate_hz < 0 or not 0 <= intensity <= 1:
        raise ValueError('invalid rate, origin, length or intensity')
    if cfg.model == 'V1' and fs != 44100:
        raise ValueError('V1 is a 44.1 kHz model only')
    if cfg.model not in ('V1','V2'):
        raise ValueError('unknown model')
    if cfg.base_rule == 'rounded':
        base=float(math.floor(100*fs/44100)+2)
    elif cfg.base_rule == 'physical_time':
        base=102*fs/44100
    elif cfg.base_rule == 'fixed_samples':
        base=102.
    else:
        raise ValueError('unknown base rule')
    delays=np.full((n,2),base,dtype=np.float64)
    if rate_hz == 0 or intensity == 0 or n == origin:
        return delays
    if cfg.range_rule == 'physical_time':
        extent=1000.*fs/44100.*intensity
    elif cfg.range_rule == 'fixed_samples':
        extent=1000.*intensity
    else:
        raise ValueError('unknown range rule')
    t=np.arange(n-origin,dtype=np.float64)
    phase=(rate_hz*t/fs)%1.
    tri=.5*(1-np.cos(2*np.pi*phase)) if cfg.control=='sine' else 1-np.abs(2*phase-1)
    targets=np.column_stack((extent*tri,extent*(1-tri)))
    if cfg.control == 'none':
        # An unsmoothed target is still read at n, rather than a smoothed state.
        state_previous=targets
    else:
        alpha=(1-.999**(44100/fs)) if cfg.control=='fixed_time' else cfg.alpha
        if cfg.control not in ('fixed','fixed_time','sine') or not 0 < alpha <= 1:
            raise ValueError('invalid control filter')
        state=lfilter([alpha],[1,-(1-alpha)],targets,axis=0)
        state_previous=np.vstack((np.zeros((1,2)),state[:-1]))
    delays[origin:]+=state_previous
    return delays


def render(x, rate_hz, intensity, mix, origin=0, cfg=Config()):
    x=np.asarray(x,dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 2 or not 0 <= mix <= 1:
        raise ValueError('stereo input and normalized mix required')
    delay=trajectories(len(x),rate_hz,intensity,origin,cfg)
    times=np.arange(len(x),dtype=np.float64)
    out=np.empty_like(x)
    for ch in (0,1):
        source=_smooth3(x[:,ch]) if cfg.smoothing_placement=='pre' else x[:,ch]
        wet=_sample(source,times-delay[:,ch],cfg.interpolation)
        if cfg.smoothing_placement=='post':wet=_smooth3(wet)
        elif cfg.smoothing_placement not in ('pre','none'):raise ValueError('unknown smoothing placement')
        out[:,ch]=(1-mix)*x[:,ch]+mix*wet
    return out


def capture_origin(first_nonzero, policy='nearest_2048_prior'):
    """Dataset-specific, testable alignment hypothesis, never a DSP reset rule."""
    if policy=='nearest_2048_prior':return 2048*(int(first_nonzero)//2048)
    if policy=='zero':return 0
    raise ValueError('unknown origin policy')
