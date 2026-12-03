#!/usr/bin/env python3
"""Independent, offline black-box hypothesis; NOT Apple code or a plugin.

The reference dataset only measures 44.1 kHz and sparse phases. Physical-time
scaling, independent channels, exact triangular shape, LFO startup, fractional
kernel and dry/wet behavior outside the captures are configurable assumptions.
No parameter is fit per file. The starting phase is measured in output time.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Settings:
    sample_rate: float = 44100.0
    minimum_ms: float = 102000.0 / 44100.0
    full_range_ms: float = 1000000.0 / 44100.0
    phase_origin_seconds: float = 1000.0 / 44100.0
    interpolation: str = "lagrange3"
    smoothing: str = "post"  # pre, post or none; pre/post are distinct hypotheses


def _sample(x, positions, kind):
    """Interpolate a finite mono signal with zero outside the recording."""
    base = np.floor(positions).astype(np.int64)
    u = positions - base
    result = np.zeros(positions.shape, dtype=np.float64)
    if kind == "linear":
        nodes = (0, 1)
    elif kind in ("lagrange3", "catmull"):
        nodes = (-1, 0, 1, 2)
    elif kind == "lagrange5":
        nodes = (-2, -1, 0, 1, 2, 3)
    elif kind == "bspline2":
        nodes = (-1, 0, 1, 2)
    else:
        raise ValueError(f"unknown interpolation: {kind}")
    for j in nodes:
        if kind == "catmull":
            # Keys cubic convolution, a = -0.5.
            z = np.abs(u - j)
            w = np.where(z < 1, 1.5*z**3 - 2.5*z**2 + 1,
                         np.where(z < 2, -0.5*z**3 + 2.5*z**2 - 4*z + 2, 0))
        elif kind == "bspline2":
            z = np.abs(u - j)
            w = np.where(z <= .5, .75-z*z,
                         np.where(z < 1.5, .5*(1.5-z)**2, 0))
        else:
            w = np.ones_like(u)
            for k in nodes:
                if k != j:
                    w *= (u-k)/(j-k)
        indices = base+j
        valid = (indices >= 0) & (indices < len(x))
        result[valid] += x[indices[valid]]*w[valid]
    return result


def _smooth3(x):
    """Symmetric equivalent three-tap response, not a proprietary kernel claim."""
    y = .75*x.copy()
    y[1:] += .125*x[:-1]
    y[:-1] += .125*x[1:]
    return y


def render(dry, rate_hz, intensity, mix, cfg=Settings()):
    """Return stereo output for input array [frames, 2]; no state/automation.

    Static intensity-zero OR rate-zero follows the observed L02/L03/L04 cases;
    transition semantics and static LFO phase are NOT inferred. The delays are
    evaluated at the output sample, not at the input pulse time.
    """
    x = np.asarray(dry, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("expected frames x 2 input")
    if not (0 <= intensity <= 1 and 0 <= mix <= 1 and rate_hz >= 0):
        raise ValueError("rate/intensity/mix outside model domain")
    n = np.arange(len(x), dtype=np.float64)
    base = cfg.minimum_ms * cfg.sample_rate / 1000
    max_excursion = cfg.full_range_ms * cfg.sample_rate / 1000 * intensity
    if rate_hz == 0 or intensity == 0:
        delays = (np.full(len(x), base), np.full(len(x), base))
    else:
        phase = (n / cfg.sample_rate - cfg.phase_origin_seconds) * rate_hz
        triangle01 = 1 - np.abs(2*(phase % 1) - 1)
        delays = (base + max_excursion*triangle01,
                  base + max_excursion*(1-triangle01))
    y = np.empty_like(x)
    for ch in range(2):
        source = _smooth3(x[:, ch]) if cfg.smoothing == "pre" else x[:, ch]
        wet = _sample(source, n-delays[ch], cfg.interpolation)
        if cfg.smoothing == "post":
            wet = _smooth3(wet)
        elif cfg.smoothing not in ("pre", "none"):
            raise ValueError(f"unknown smoothing placement: {cfg.smoothing}")
        y[:, ch] = (1-mix)*x[:, ch] + mix*wet
    return y
