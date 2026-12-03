#!/usr/bin/env python3
"""Double-precision offline models and reproducible, synthetic audition material."""
import argparse
import csv
from dataclasses import dataclass, replace
import json
from pathlib import Path
import wave
import zipfile

import numpy as np
from scipy import signal

from measure import AMOUNTS, DEPTHS, RATES, RANDOM_SEED, SR, db, sound_stats

SLOPE_CAP = .035
MIN_DELAY_MS = 1.0
DEFAULT = "baseline-14"
K_WEIGHTING = np.array([
    [1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585],
    [1, -2, 1, 1, -1.99004745483398, .99007225036621],
])


@dataclass(frozen=True)
class Design:
    name: str
    centre: float = 14
    phase: float = 90
    mapping: str = "fixed"
    gain: str = "linear"
    hp: int = 0
    lp: int = 0
    route: str = "lr"
    interp: str = "linear"
    trajectory: str = "sine"
    dynamic: bool = False


def designs():
    b = Design(DEFAULT)
    return [b] + [replace(b, name=f"centre-{d}", centre=d) for d in (5, 6, 7, 8, 9, 10, 12)] + [
        replace(b, name="dynamic-centre", dynamic=True),
        replace(b, name="centre-amount", mapping="centre-amount"),
        replace(b, name="nonlinear-depth", mapping="nonlinear"),
        replace(b, name="rate-cap", mapping="rate-cap"),
        replace(b, name="fixed-delay", mapping="unmodulated"),
        replace(b, name="equal-power", gain="equal-power"),
        replace(b, name="wet-curve", gain="wet-curve"),
        replace(b, name="amount-depth", mapping="amount-depth"),
        replace(b, name="amount-joint", mapping="joint", gain="balanced"),
        replace(b, name="balanced", gain="balanced"),
        replace(b, name="cubic", interp="cubic"),
        replace(b, name="lagrange", interp="lagrange"),
        replace(b, name="phase-drift", trajectory="drift"),
        replace(b, name="phase-warp", trajectory="warp"),
        replace(b, name="soft-triangle", trajectory="triangle"),
        replace(b, name="mid-polarity", route="polar"),
        replace(b, name="mid-difference", route="mid"),
        replace(b, name="mid-band", route="mid", hp=150, lp=7000),
        replace(b, name="two-voice", centre=8.5, route="two"),
        replace(b, name="three-voice", centre=8.5, route="three"),
        replace(b, name="white", centre=9, route="white", interp="allpass"),
        replace(b, name="white-offset-zero", centre=9, route="white", interp="allpass",
                mapping="unmodulated"),
        replace(b, name="centre-9-no-feedback", centre=9, interp="allpass"),
        replace(b, name="white-linear", centre=9, route="white"),
        replace(b, name="relative-alignment", route="relative"),
        replace(b, name="band-150-7000", hp=150, lp=7000),
        replace(b, name="complement-150-7000", hp=150, lp=7000, route="complement"),
    ] + [
        replace(b, name=f"phase-{phi}", phase=phi) for phi in (0, 45, 120, 180)
    ] + [
        replace(b, name=f"hp-{f}", hp=f) for f in (80, 150, 250, 400)
    ] + [
        replace(b, name=f"lp-{f}", lp=f) for f in (3000, 5000, 7000, 10000, 15000)
    ]


def excursion(d, depth, rate, amount):
    amplitude = 1 + 5*np.asarray(depth)
    if d.mapping == "nonlinear":
        amplitude = 1 + 5*np.asarray(depth)**1.6
    if d.mapping == "unmodulated":
        amplitude = np.asarray(depth)*0
    if d.mapping in ("amount-depth", "joint"):
        amplitude *= amount if d.mapping == "amount-depth" else .4 + .6*amount
    if d.mapping == "rate-cap":
        demand = 2*np.pi*rate*amplitude/1000
        amplitude = amplitude / (1 + (demand/SLOPE_CAP)**4)**.25
    centre = 4 + 1.25*amplitude if d.dynamic or d.mapping == "joint" else d.centre
    if d.mapping == "centre-amount":
        centre = 7 + 3*amount
    return centre, np.minimum(amplitude, centre - MIN_DELAY_MS)


def lengthen(x, samples):
    return np.pad(x, ((samples, 0), (0, 0)))[:len(x)]


def read_at(x, position, kind="linear"):
    x = np.pad(x, (4, 4))
    q = np.floor(position).astype(int) + 4
    u = position - np.floor(position)

    def sample(delta):
        k = q + delta
        return x[np.clip(k, 0, len(x) - 1)]

    if kind == "linear":
        a = sample(0)
        return a + u*(sample(1)-a)
    if kind == "lagrange":
        return sum(sample(j)*np.prod([(u - k)/(j-k) for k in (-1, 0, 1, 2) if k != j], axis=0)
                   for j in (-1, 0, 1, 2))
    if kind == "allpass":
        # Keep residual delay within [0.5, 1.5) and a fixed pole bound of 1/3.
        # This provisional state-carrying example exposes handoff/phase costs.
        q = np.floor(position + 1.5).astype(int) + 4
        a = (1 - (q - 4 - position)) / (1 + (q - 4 - position))
        z, zm = sample(0), sample(-1)
        y = np.empty_like(z)
        previous = 0.
        for i in range(len(z)):
            previous = a[i] * (z[i] - previous) + zm[i]
            y[i] = previous
        return y
    # Catmull-Rom cubic Hermite, distinct from four-point cubic Lagrange.
    z0, z1, z2, z3 = (sample(j) for j in (-1, 0, 1, 2))
    return z1 + .5*u*(z2-z0 + u*(2*z0-5*z1+4*z2-z3 + u*(3*(z1-z2)+z3-z0)))


def clock(d, phase, t, rate, right):
    if d.trajectory == "drift" and right:
        phase = phase + 2*np.pi*.035*rate*t + .18*np.sin(2*np.pi*.13*rate*t)
    if d.trajectory == "warp":
        phase = phase + .50*np.sin(2*np.pi*.16*rate*t + (1.7 if right else .3))
        phase += .20*np.sin(2*np.pi*.29*rate*t + (2.5 if right else .9))
    if d.trajectory == "triangle":
        return (np.sin(phase) + .08*np.sin(3*phase)) / .92
    return np.sin(phase)


def filters(d):
    sections = [signal.butter(1, f, kind, fs=SR, output="sos")
                for f, kind in ((d.hp, "highpass"), (d.lp, "lowpass")) if f]
    return np.vstack(sections) if sections else None


def filtered(d, audio):
    sos = filters(d)
    return signal.sosfilt(sos, audio, axis=0) if sos is not None else audio


def gains(d, amount):
    if d.gain == "equal-power":
        return np.cos(np.pi*amount/2), np.sin(np.pi*amount/2)
    wet = amount**1.6 if d.gain == "wet-curve" else .4*amount if d.gain == "balanced" else amount
    return 1-wet, wet


def white_input(x, n, g):
    # Every residue class modulo the fixed feedback delay is an independent
    # one-pole recursion. This is equivalent to u[n] = x[n]-g*u[n-N].
    rows = np.pad(x, ((0, (-len(x)) % n), (0, 0))).reshape(-1, n, 2)
    return signal.lfilter([1], [1, g], rows, axis=0).reshape(-1, 2)[:len(x)]


def render(d, x, amount=.5, depth=.5, rate=.5, start_phase=0, freeze=False):
    if amount == 0:
        return x.copy()
    n = np.arange(len(x))
    t = n/SR
    p = (0 if freeze else 2*np.pi*rate*t) + start_phase
    c, amplitude = excursion(d, depth, rate, amount)
    dry = lengthen(x, round(.014*SR)) if d.route == "relative" else x
    g0, g1 = gains(d, amount)

    def tap(source, offset, phase, right):
        delay = c + offset + amplitude*clock(d, p + np.radians(phase), t, rate, right)
        return read_at(source, n - delay*.001*SR, d.interp)

    wet_source = white_input(x, round(c*.001*SR), np.sqrt(.5)) if d.route == "white" else x
    wet = np.column_stack((tap(wet_source[:, 0], 0, 0, False),
                           tap(wet_source[:, 1], 0, d.phase, True)))
    if d.route == "white":
        # Use fixed integer tap at centre for feedback, allpass for modulated read.
        # With zero excursion the read is exactly integer in the rational model.
        if d.mapping == "unmodulated":
            wet = lengthen(wet_source, round(c*.001*SR))
        wet += np.sqrt(.5)*wet_source
    if d.route in ("two", "three"):
        # Crossed stereo-weighted taps with staggered bases and reduced
        # excursion to keep this separated from Dimensional's coincident pairs.
        wet *= .64 if d.route == "two" else .53
        scale = .36 if d.route == "two" else .30
        two = replace(d, centre=6)
        _, amplitude = excursion(two, .32, rate, amount)
        c = 6
        wet += scale*np.column_stack((tap(x[:, 1], 0, 120, True), tap(x[:, 0], 0, 210, False)))
        if d.route == "three":
            wet += .17*np.column_stack((tap(x[:, 0], 1, 240, False), tap(x[:, 1], 1, 330, True)))
    elif d.route in ("mid", "polar"):
        mid = x.mean(axis=1)
        l = tap(mid, 0, 0, False)
        r = tap(mid, 0, d.phase, True)
        side = l if d.route == "polar" else (l-r)/2
        side = filtered(d, side)
        return x + g1*np.column_stack((side, -side))
    wet = filtered(d, wet)
    if d.route == "complement":
        return x + g1*(wet-filtered(d, x))
    return g0*dry + g1*wet


def stimuli():
    """New deterministic synth patches. Labels indicate stimulus roles."""
    t = np.arange(4*SR)/SR
    count = len(t)
    rng = np.random.default_rng(RANDOM_SEED)
    white = rng.standard_normal(count)
    source = {"percussion": np.zeros_like(t), "keys-pluck": np.zeros_like(t)}
    for offset in (.16, .39, .71, 1.16, 1.43, 1.71, 2.07, 2.45, 2.77, 3.10, 3.45):
        hit = t >= offset
        a = t[hit] - offset
        source["percussion"][hit] += (.16*np.exp(-95*a)*white[hit]
                                      + .20*np.exp(-45*a)*np.sin(2*np.pi*(103*a + .15*(1-np.exp(-90*a)))))
    for offset, key in zip((.13, .59, .94, 1.50, 2.08, 2.35, 2.68, 3.19), (130, 196, 262, 294, 220, 165, 247, 130)):
        hit = t >= offset
        a = t[hit]-offset
        source["keys-pluck"][hit] += sum((.23/h**1.3) * np.sin(2*np.pi*h*key*np.sqrt(1+.001*h*h)*a)
                                        * (1-np.exp(-650*a))*np.exp(-a*(3+.7*h)) for h in range(1, 13))
    env = np.minimum(1, t/.22)*np.minimum(1, t[::-1]/.3)
    frequency = 137 + 3*np.sin(3*t) + 4*np.sin(2*np.pi*4.3*t)
    phase = 2*np.pi*np.cumsum(frequency)/SR
    source["voice-like"] = env*(.75+.25*np.sin(2*np.pi*1.4*t)) * sum(
        (.25/h) * (.18 + np.exp(-((137*h-820-180*np.sin(4*t))/440)**2)) * np.sin(h*phase)
        for h in range(1, 25))
    left = sum(.021/h * np.sin(2*np.pi*t*key*h + .15*np.sin(2*np.pi*t*.32*h))
               for key in (130.81, 164.81, 196, 261.63) for h in range(1, 7))
    right = sum(.019/h * np.sin(2*np.pi*t*key*h*1.0007 + .1*h)
                for key in (130.81, 164.81, 196, 261.63) for h in range(1, 7))
    source["stereo-pad"] = env[:, None] * np.column_stack((left, right))
    pink = np.fft.irfft(np.fft.rfft(white)/np.sqrt(np.maximum(np.fft.rfftfreq(count, 1/SR), 25)), count)
    source["noise"] = .06 * pink / np.std(pink)
    source = {name: np.column_stack((a, a)) if a.ndim == 1 else a for name, a in source.items()}
    return source


def ms(y):
    return np.column_stack((y.mean(axis=1), (y[:, 0]-y[:, 1])/2))


def lr(y):
    return np.column_stack((y[:, 0]+y[:, 1], y[:, 0]-y[:, 1]))


def k_power(y):
    return np.mean(signal.sosfilt(K_WEIGHTING, ms(y), axis=0)**2, axis=0)


def match(y, target, side=True):
    power, goal = k_power(y), k_power(target)
    if side and power[1] > 1e-14:
        gain_side = np.sqrt((goal[1]/max(goal[0], 1e-20))/(power[1]/max(power[0], 1e-20)))
    else:
        gain_side = 1.
    scale = np.sqrt(goal.sum() / (power[0]+gain_side**2*power[1]))
    return scale*lr(ms(y)*np.array([1, gain_side])), gain_side, scale


def range_db(h):
    mag = 20*np.log10(np.maximum(np.abs(h), 1e-12))
    p10, p90 = np.percentile(mag, [10, 90])
    return float(p90-p10), float(mag.min())


def pulse_sweep(d, amount=.5):
    # Freeze at 16 equally spaced phases. Exact impulse samples are retained.
    rng = np.arange(16)*2*np.pi/16
    n0 = SR//50
    taps = []
    result = []
    x = np.zeros((SR//6, 2))
    x[n0] = 1
    # Retain a 90 ms window so the white feedback tail is visible.
    t = np.arange(round(.09*SR))/SR*1000
    f = np.fft.rfftfreq(16384, 1/SR)
    in_band = (f > 125) & (f < 10000)
    for p in rng:
        y = render(d, x, amount=amount, start_phase=p, freeze=True)[n0:n0+len(t)]
        power = (y*y).sum(axis=1)
        normalized = power / max(power.sum(), 1e-20)
        mu = float(t @ normalized)
        e_after = [float(normalized[t >= cut].sum()) for cut in (5, 8, 12, 20)]
        h = np.fft.rfft(y, axis=0, n=16384)[in_band]
        ripple_l, min_l = range_db(h[:, 0])
        ripple_m, min_m = range_db(h.mean(axis=1))
        result.append([mu, np.sqrt((t-mu)**2 @ normalized), *e_after,
                       ripple_l, ripple_m, min_l, min_m, float(np.max(abs(y)))])
        taps.append(y)
    return result, np.array(taps)


def automation():
    t = np.arange(0, 1, 1/SR)
    data, raw = {}, {}
    for name, duration, depth0, depth1, f0, f1, mode in (
        ("fixed-depth-one-pole", .010, 0, 1, .5, .5, "fixed"),
        ("dynamic-depth-one-pole", .010, 0, 1, .5, .5, "dynamic"),
        ("dynamic-depth-slow", .050, 0, 1, .5, .5, "dynamic"),
        ("dynamic-rate-cap-step", .010, 1, 1, .5, 5, "capped-dynamic"),
        ("rate-cap-block-ramp", .010, 1, 1, .5, 5, "rate-cap"),
        ("rate-cap-independent-slew", .010, 1, 1, .5, 5, "limited"),
    ):
        f = np.where(t < .5, f0, f1)
        if f0 != f1 and name == "rate-cap-block-ramp":
            block_time = np.floor(np.arange(len(t))/128)*128/SR
            f = f0 + (f1-f0)*np.clip((block_time-.5)/.15, 0, 1)
        phase = 2*np.pi*np.cumsum(f)/SR
        cmd = np.where(t < .5, depth0, depth1)
        b = 1/(duration*SR)
        target = replace(Design(name), mapping="rate-cap" if mode in ("rate-cap", "capped-dynamic", "limited") else "fixed",
                         dynamic=mode in ("dynamic", "capped-dynamic"))
        centre_target, depth_target = excursion(target, cmd, f, .5)

        def smooth(x):
            x = np.broadcast_to(x, t.shape)
            return signal.lfilter([b], [1, b-1], x, zi=[(1-b)*x[0]])[0]

        centre = smooth(centre_target)
        depth = smooth(depth_target)
        trig = np.column_stack((np.sin(phase), np.cos(phase)))
        delay = centre[:, None] + depth[:, None]*trig
        if mode == "limited":
            # Smoothly bounded update of the FINAL requested trajectory. A
            # soft knee gives headroom during simultaneous target modulation.
            max_step = .055 * 1000 / SR
            desired = delay.copy()
            for i in range(1, len(delay)):
                delay[i] = delay[i-1] + max_step*np.tanh((desired[i]-delay[i-1])/max_step)
        slope = np.diff(delay, axis=0) * SR/1000
        ratio = 1-slope
        cents = np.full_like(slope, np.nan)
        np.log2(ratio, out=cents, where=ratio > 0)
        cents *= 1200
        intentional_slope = depth[1:, None]*(2*np.pi*f[1:, None]/1000) * np.column_stack(
            (np.cos(phase[1:]), -np.sin(phase[1:])))
        transition = (t[1:] >= .5) & (t[1:] < .56)
        data[name] = {
            "delay_ms_range": [float(delay.min()), float(delay.max())],
            "transition_max_abs_slope": float(np.max(abs(slope[transition]))),
            "transition_min_source_time_step_ratio": float(ratio[transition].min()),
            "nonforward_channel_samples": int(np.count_nonzero(ratio[transition] <= 0)),
            "transition_cents_range_forward_samples": [float(np.nanmin(cents[transition])),
                                                       float(np.nanmax(cents[transition]))],
            "transition_max_cents_over_sinusoidal_derivative_model": float(np.nanmax(abs(
                cents[transition] - 1200*np.log2(1-intentional_slope[transition])))),
            "centre_max_abs_slope": float(np.max(np.abs(np.diff(centre))) * SR/1000),
        }
        raw[name] = np.column_stack((t[1::16], delay[1::16], cents[::16]))
    return data, raw


def interpolation():
    rows = []
    phase = np.array([.2, .5, .8])
    for fs in (48000, 96000, 192000, 384000):
        for frequency in (1000, 8000, 15000, 20000):
            omega = 2*np.pi*frequency/fs
            nodes = np.arange(48)
            base = 24
            tone = np.exp(1j*omega*nodes)
            for kind in ("linear", "cubic", "lagrange", "allpass"):
                for eta in phase:
                    if kind != "allpass":
                        exact = np.exp(1j*omega*(base + eta))
                        h = read_at(tone, np.array([base + eta]), kind)[0]/exact
                    else:
                        # Causal first-order allpass with integer part chosen for
                        # fractional residual [0.5,1.5). Relative phase is measured
                        # against the ideal requested delay, with integer part removed.
                        residual = 1-eta if eta < .5 else 2-eta
                        z1 = np.exp(-1j*omega)
                        a = (1-residual)/(1+residual)
                        h = (a+z1)/(1+a*z1)*np.exp(1j*omega*residual)
                    rows.append(dict(sr=fs, f_hz=frequency, type=kind, fraction=eta,
                                     gain_db=20*np.log10(abs(h)), phase_error_deg=np.angle(h, deg=True)))
            # Analytic time-varying sine reference across integer boundaries.
            t = np.arange(round(fs*.54))/fs
            pos = (t - (.009+.0035*np.sin(2*np.pi*.5*t))) * fs
            dry = np.sin(2*np.pi*frequency*t)
            keep = t >= .035
            ref = np.sin(omega*pos[keep])
            for kind in ("linear", "cubic", "lagrange", "allpass"):
                y = read_at(dry, pos, kind)[keep]
                rows.append(dict(sr=fs, f_hz=frequency, type=kind, fraction="sweep",
                                 gain_db=db(np.mean(y*y)/np.mean(ref*ref)),
                                 phase_error_deg=None, error_db=db(np.mean((y-ref)**2)/np.mean(ref*ref))))
    return rows


def pitch_grid():
    result = []
    for depth in DEPTHS:
        for rate in RATES:
            for name in ("fixed", "nonlinear", "rate-cap"):
                d = Design(name, mapping=name)
                c, D = excursion(d, depth, rate, .5)
                phase = np.linspace(0, 2*np.pi, 16384, endpoint=False)
                q = 2*np.pi*rate*D/1000
                left = 1200*np.log2(1-q*np.sin(phase))
                right = 1200*np.log2(1-q*np.cos(phase))
                result.append(dict(mapping=name, depth=depth, rate=rate, centre_ms=float(c),
                                   excursion_ms=float(D), max_slope=float(q), min_cents=float(left.min()),
                                   max_cents=float(left.max()), rms_cents=float(np.sqrt(np.mean(left**2))),
                                   max_lr_cents=float(np.max(np.abs(left-right))),
                                   rms_lr_cents=float(np.sqrt(np.mean((left-right)**2)))))
    return result


def trajectory_grid():
    result = []
    t = np.arange(4*SR)/SR
    for d in designs():
        if d.trajectory == "sine" and d.phase not in (0,45,90,120,180):
            continue
        if d.name not in (DEFAULT,"phase-0","phase-45","phase-120","phase-180",
                          "phase-drift","phase-warp","soft-triangle","fixed-delay"):
            continue
        c, excursion_ms = excursion(d, .5, .5, .5)
        p = 2*np.pi*.5*t
        delay = c + excursion_ms*np.column_stack((clock(d,p,t,.5,False),
                                                clock(d,p + np.radians(d.phase),t,.5,True)))
        slope = np.diff(delay,axis=0)*SR/1000
        cents = 1200*np.log2(1-slope)
        result.append(dict(design=d.name, max_itd_ms=float(np.max(abs(delay[:,0]-delay[:,1]))),
                           max_abs_slope=float(np.max(np.abs(slope))),
                           rms_cents=float(np.sqrt(np.mean(cents*cents))),
                           lr_rms_cents=float(np.sqrt(np.mean((cents[:,0]-cents[:,1])**2)))))
    return result


def analyze_audio(dry, baseline, y):
    optimized, side_gain, level_gain = match(y, baseline)
    power = k_power(y)
    side = ms(y)[:, 1]
    bands = {"side_" + name + "_dbfs": db(np.mean(signal.sosfilt(signal.butter(
        2, limits, "bandpass", fs=SR, output="sos"), side)**2))
        for name, limits in (("low", (80,400)), ("mid", (400,3000)), ("high", (3000,10000)))}
    return dict(**sound_stats(y, dry), **bands,
                k_rms_dbfs=db(power.sum()), k_side_over_mid_db=db(power[1]/power[0]),
                match_side_gain_db=db(side_gain**2), match_level_gain_db=db(level_gain**2),
                matched_correlation=sound_stats(optimized, dry)["correlation"],
                matched_peak_dbfs=db(np.max(optimized**2)))


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w") as f:
        csv_writer = csv.DictWriter(f, fields)
        csv_writer.writeheader()
        csv_writer.writerows(rows)


def audition(dest, variants, sources):
    # Store generated PCM in the ignored lab directory. Common 6 dB headroom
    # is applied after normalization. These are labelled, human-blindable files.
    names = [DEFAULT, "centre-7", "centre-8", "centre-9", "dynamic-centre", "rate-cap",
             "centre-9-plus-band", "band-150-7000", "complement-150-7000",
             "mid-difference", "two-voice", "white", "relative-alignment", "equal-power"]
    by_name = {d.name: d for d in variants}
    by_name["centre-9-plus-band"] = replace(by_name["centre-9"], hp=150, lp=7000)
    clips = dest / "audition"
    clips.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, x in sources.items():
        if name == "noise":
            continue
        for amt, depth, rate in ((.5,.5,.5), (.25,.5,.5), (.75,1,2), (.5,1,5)):
            baseline = render(by_name[DEFAULT], x, amt, depth, rate)
            settings = f"A{round(100*amt)}_D{round(100*depth)}_R{rate:g}"
            subset = names if (amt, depth, rate) == (.5, .5, .5) else [
                DEFAULT, "centre-8", "centre-9", "dynamic-centre", "rate-cap", "band-150-7000"]
            for key in ["dry"] + subset:
                y = x if key == "dry" else render(by_name[key], x, amt, depth, rate)
                for mode in ("level", "level-and-side"):
                    if mode == "level-and-side" and (key in ("dry",DEFAULT) or amt != .5):
                        continue
                    matched, gside, scale = match(y, baseline, side=(mode=="level-and-side"))
                    audio = .5*matched
                    stem = f"{name}_{settings}_{key}_{mode}.wav"
                    if np.max(abs(audio)) >= 1:
                        raise ValueError(f"Insufficient cohort headroom {stem}")
                    with wave.open(str(clips / stem), "wb") as f:
                        f.setparams((2, 2, SR, len(audio), "NONE", "not compressed"))
                        f.writeframes(np.rint(32767*audio).astype("<i2").tobytes())
                    manifest.append(dict(file=stem, stimulus=name, amount=amt, depth=depth, rate=rate,
                                         design=key, match=mode, side_scale_db=db(gside*gside),
                                         level_scale_db=db(scale*scale)-6.02059991328))
    write_csv(clips / "manifest.csv", manifest)
    with zipfile.ZipFile(dest / "audition.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for f in sorted(clips.iterdir()):
            z.write(f, f.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--audition", type=Path)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    variants, sources = designs(), stimuli()
    keys = ("centroid_ms", "std_ms", "fraction_after_5ms", "fraction_after_8ms",
            "fraction_after_12ms", "fraction_after_20ms", "l_ripple_p90p10_db",
            "mid_ripple_p90p10_db", "l_min_db", "mid_min_db", "peak")
    pulse_rows, sound_rows, ir = [], [], {}
    baseline_at_default = {name: render(variants[0], x) for name, x in sources.items()}
    for d in variants:
        pulse, ir[d.name] = pulse_sweep(d)
        for i, m in enumerate(pulse):
            pulse_rows.append(dict(design=d.name, phase_deg=i*360/16, **dict(zip(keys,m))))
        for name, x in sources.items():
            baseline = baseline_at_default[name]
            y = render(d, x)
            sound_rows.append(dict(design=d.name, stimulus=name, amount=.5, depth=.5, rate=.5,
                                   **analyze_audio(x, baseline, y)))
    for d in (variants[0], *(v for v in variants if v.name in (
        "balanced", "equal-power", "wet-curve", "amount-depth", "amount-joint", "centre-amount", "centre-9"))):
        for a in AMOUNTS:
            if a == .5:
                continue
            for name in ("keys-pluck", "stereo-pad", "noise"):
                x = sources[name]
                sound_rows.append(dict(design=d.name, stimulus=name, amount=a, depth=.5, rate=.5,
                                       **analyze_audio(x, render(variants[0], x,a), render(d,x,a))))
    for a, dep, freq in ((.5,1,2), (.5,1,5)):
        for d in [v for v in variants if v.name in (DEFAULT, "centre-8", "centre-9", "dynamic-centre", "rate-cap")]:
            for name, x in sources.items():
                baseline = render(variants[0], x, a, dep, freq)
                sound_rows.append(dict(design=d.name, stimulus=name, amount=a, depth=dep, rate=freq,
                                       **analyze_audio(x, baseline, render(d,x,a,dep,freq))))
    sos_rows = []
    for d in [v for v in variants if v.hp or v.lp]:
        f = np.array([60., 100., 200., 500., 1000., 3000., 8000., 15000.])
        _, h = signal.sosfreqz(filters(d), f, fs=SR)
        group_delay_samps = sum(signal.group_delay((section[:3], section[3:]), w=f, fs=SR)[1]
                                    for section in filters(d))
        for freq, mag, phase, delay in zip(f,abs(h),np.angle(h,deg=True),group_delay_samps/SR*1000):
            sos_rows.append(dict(design=d.name, f_hz=freq, gain_db=20*np.log10(mag),
                                 phase_deg=phase, group_delay_ms=delay))
    for d in [v for v in variants if v.name in (DEFAULT, "white", "white-offset-zero",
                                                "white-linear", "centre-9-no-feedback")]:
        pulse, ir[d.name + "-full"] = pulse_sweep(d, amount=1)
        for i, m in enumerate(pulse):
            pulse_rows.append(dict(design=d.name + "-full", phase_deg=i*360/16, **dict(zip(keys,m))))
    write_csv(args.evidence / "candidate-trajectories.csv", trajectory_grid())
    write_csv(args.evidence / "candidate-pulses.csv", pulse_rows)
    write_csv(args.evidence / "candidate-audio.csv", sound_rows)
    write_csv(args.evidence / "pitch-grid.csv", pitch_grid())
    write_csv(args.evidence / "interpolation.csv", interpolation())
    write_csv(args.evidence / "filters.csv", sos_rows)
    stats, trace = automation()
    (args.evidence / "automation.json").write_text(json.dumps(stats, indent=2, allow_nan=False) + "\n")
    np.savez_compressed(args.evidence / "candidate-witnesses.npz", **ir, **trace)
    if args.audition:
        audition(args.audition, variants, sources)


if __name__ == "__main__":
    main()
